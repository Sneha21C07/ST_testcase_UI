"""Run selected UI alignment tests through the OrchestraAgent pipeline.

Place this file in the OrchestraAgent folder (next to orchestrator.py). For each
navigation test (J1-TOM_nn / J2-TOM_nn) it:
  1. writes testcases.xlsx with the selected page rows from the page-split workbook,
  2. writes that TOM's test data into the Data sheet of data.xlsx,
  3. runs `orchestrator.py --stage all --auto-confirm --no-prompt`,
  4. copies each page's report.md and writes summary.json for the QA portal.

Login values come from the OrchestraAgent .env files (or environment variables), never from the workbooks.
The original testcases.xlsx and data.xlsx are restored at the end.
"""
import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parent
TESTCASES = ROOT / "testcases.xlsx"
DATA = ROOT / "data.xlsx"
SHEET = "generated_mobile_plp_test_cases"
HEADERS = ["TOM_NUM", "User_Journey", "TOM Description", "Order_Steps", "Target Page", "Executed",
           "JSON Fetched", "JSON Output Files", "Comparison Status", "Failure Reason", "Execution Details"]
SOURCES = {"J1": ("testcases_all.xlsx", "generated_mobile_plp_TOM_Data.xlsx"),
           "J2": ("j2_testcases_all.xlsx", "j2_mobile_plp_TOM_Data.xlsx")}
TEST_ID = re.compile(r"^(J[12])-(TOM_\d{2})_(\d{2})$")
TOKEN = re.compile(r"\{\{\s*([A-Z0-9_]+)\s*\}\}")


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def sheet_rows(path: Path, name: str | None = None) -> list[dict]:
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb[name] if name else wb.worksheets[0]
    rows = list(ws.iter_rows(values_only=True))
    wb.close()
    head = [str(h).strip() if h is not None else "" for h in rows[0]]
    return [dict(zip(head, r)) for r in rows[1:] if r and r[0]]


def tom_params(path: Path, tom: str) -> dict[str, str]:
    """PARAMETER -> VALUE for one TOM. `.env:KEY` values become {{KEY}} so the runner reads the environment."""
    out: dict[str, str] = {}
    for r in sheet_rows(path, "TOM_Data"):
        if r.get("TOM_NUM") != tom or not r.get("PARAMETER"):
            continue
        value = "" if r.get("VALUE") is None else str(r["VALUE"]).strip()
        if value.startswith(".env:"):
            value = "{{" + value[5:] + "}}"
        if value and str(r.get("STATUS") or "").upper() != "PENDING":
            out[str(r["PARAMETER"]).strip()] = value
    return out


def missing_tokens(steps: str, data: dict[str, str]) -> list[str]:
    missing, seen = [], set()
    pending = TOKEN.findall(steps or "")
    while pending:
        key = pending.pop()
        if key in seen:
            continue
        seen.add(key)
        value = data.get(key) or os.environ.get(key)
        if not value:
            missing.append(key)
        else:
            pending.extend(TOKEN.findall(str(value)))
    return sorted(missing)


def write_testcases(rows: list[dict]) -> None:
    wb = openpyxl.load_workbook(TESTCASES)
    ws = wb[SHEET] if SHEET in wb.sheetnames else wb.worksheets[0]
    ws.delete_rows(1, ws.max_row)
    ws.append(HEADERS)
    for r in rows:
        ws.append([r.get(h) for h in HEADERS[:5]] + [None] * (len(HEADERS) - 5))
    wb.active = wb.worksheets.index(ws)
    wb.save(TESTCASES)


def write_data(params: dict[str, str]) -> None:
    wb = openpyxl.load_workbook(DATA)
    ws = wb["Data"]
    where = {str(ws.cell(i, 1).value).strip(): i for i in range(2, ws.max_row + 1) if ws.cell(i, 1).value}
    for key, value in params.items():
        if key in where:
            ws.cell(where[key], 2, value)
        else:
            ws.append([key, value, "From the TOM test data workbook"])
    wb.save(DATA)


def read_back() -> dict[str, dict]:
    wb = openpyxl.load_workbook(TESTCASES, data_only=True)
    ws = wb[SHEET] if SHEET in wb.sheetnames else wb.worksheets[0]
    head = [str(c.value).strip() if c.value else "" for c in ws[1]]
    out = {}
    for r in ws.iter_rows(min_row=2, values_only=True):
        if r and r[0]:
            out[str(r[0])] = dict(zip(head, r))
    wb.close()
    return out


def report_pages(dirs: list[Path]) -> dict[str, Path]:
    found = {}
    for d in dirs:
        md = d / "report.md"
        if md.exists():
            m = re.search(r"^# (.+?): Visual Parity Report", md.read_text(encoding="utf-8"), re.M)
            if m:
                found[m.group(1).strip().lower()] = md
    return found


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tests", required=True, help="Comma-separated alignment test IDs, e.g. J1-TOM_01_01,J1-TOM_01_02")
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--agent2-dir", type=Path, required=True, help="Folder holding the page-split and TOM data workbooks")
    ap.add_argument("--out", type=Path, required=True, help="Results folder committed to the repo")
    ap.add_argument("--dry-run", action="store_true", help="Prepare the workbooks only; don't start the browser")
    a = ap.parse_args()

    out_dir = a.out / a.run_id
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = {"runId": a.run_id, "started": now(), "finished": None, "status": "running", "tests": [], "notes": []}

    def save() -> None:
        (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        (a.out / "latest.json").write_text(json.dumps({"runId": a.run_id, "summary": f"{a.run_id}/summary.json"}), encoding="utf-8")

    ids = [t.strip() for t in a.tests.split(",") if t.strip()]
    groups: dict[tuple[str, str], list[str]] = {}
    for tid in ids:
        m = TEST_ID.match(tid)
        if not m:
            summary["tests"].append({"id": tid, "status": "BLOCKED", "details": "Not a UI alignment test ID (expected J1-TOM_nn_mm)."})
            continue
        groups.setdefault((m.group(1), m.group(2)), []).append(tid)
    save()

    for f in (TESTCASES, DATA):
        shutil.copy2(f, f.with_suffix(".xlsx.bak"))
    try:
        for (journey, tom), tids in sorted(groups.items()):
            pages_file, data_file = SOURCES[journey]
            by_id = {str(r["TOM_NUM"]): r for r in sheet_rows(a.agent2_dir / pages_file)}
            params = tom_params(a.agent2_dir / data_file, tom)
            base = {k: str(v) for k, v in ((r.get("key"), r.get("value")) for r in sheet_rows(DATA, "Data")) if k and v is not None}
            data = {**base, **params}
            runnable, rows = [], []
            for tid in tids:
                row = by_id.get(tid.split("-", 1)[1])
                if not row:
                    summary["tests"].append({"id": tid, "status": "BLOCKED", "details": "Test not found in the page-split workbook."})
                    continue
                miss = missing_tokens(str(row.get("Order_Steps") or ""), data)
                if miss:
                    summary["tests"].append({"id": tid, "page": row.get("Target Page"), "status": "BLOCKED",
                                             "details": "Test data missing: " + ", ".join(miss)})
                    continue
                runnable.append(tid)
                rows.append(row)
            save()
            if not rows:
                continue

            write_testcases(rows)
            write_data(params)
            for old in (ROOT / "siebel_output").glob("*.json"):
                old.unlink()
            before = set((ROOT / "reports").glob("comparison-*")) if (ROOT / "reports").exists() else set()
            if a.dry_run:
                summary["notes"].append(f"{journey}-{tom}: dry run, {len(rows)} page(s) prepared")
                for tid, row in zip(runnable, rows):
                    summary["tests"].append({"id": tid, "page": row.get("Target Page"), "status": "NOT RUN", "details": "Dry run"})
                save()
                continue

            log = out_dir / f"{journey}-{tom}.log"
            with log.open("w", encoding="utf-8") as fh:
                code = subprocess.run([sys.executable, "orchestrator.py", "--stage", "all", "--auto-confirm", "--no-prompt"],
                                      cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT, timeout=60 * 60).returncode
            summary["notes"].append(f"{journey}-{tom}: pipeline exit code {code}")
            after = set((ROOT / "reports").glob("comparison-*")) if (ROOT / "reports").exists() else set()
            reports = report_pages(sorted(after - before))
            back = read_back()
            for tid, row in zip(runnable, rows):
                rb = back.get(tid.split("-", 1)[1], {})
                page = str(row.get("Target Page") or "")
                md = reports.get(page.lower())
                entry = {"id": tid, "page": page, "executed": rb.get("Executed"), "jsonFetched": rb.get("JSON Fetched"),
                         "details": rb.get("Execution Details"), "failureReason": rb.get("Failure Reason")}
                if md:
                    shutil.copy2(md, out_dir / f"{tid}.md")
                    entry["status"] = str(rb.get("Comparison Status") or "").upper() or "REVIEW"
                    entry["report"] = f"{tid}.md"
                elif str(rb.get("JSON Fetched") or "").lower() != "yes":
                    entry["status"] = "BLOCKED"
                    entry["details"] = entry["details"] or "The runner didn't reach the target page."
                else:
                    entry["status"] = "BLOCKED"
                    entry["details"] = "Page captured but not compared. Check its Figma mapping."
                summary["tests"].append(entry)
            save()
        summary["status"] = "completed"
    except Exception as exc:  # keep a readable summary even when the run breaks
        summary["status"] = "failed"
        summary["notes"].append(f"Run stopped: {type(exc).__name__}: {exc}")
        raise
    finally:
        summary["finished"] = now()
        save()
        for f in (TESTCASES, DATA):
            shutil.move(f.with_suffix(".xlsx.bak"), f)
    return 0


if __name__ == "__main__":
    sys.exit(main())
