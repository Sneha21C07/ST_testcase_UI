#!/usr/bin/env python3
"""
OrchestraAgent - Master Coordinator
Connects:
  1. Siebel Test Automation Runner (Playwright capture -> siebel_output/<page>.json)
  2. Figma REST Extraction (Figma API -> figma_output/<page>_figma.json)
  3. Visual Parity Comparator (Figma vs Siebel JSON -> reports/comparison-TIMESTAMP/)
"""

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from dotenv import dotenv_values

WORKSPACE_ROOT = Path(__file__).resolve().parent
SIEBEL_OUTPUT_DIR = WORKSPACE_ROOT / "siebel_output"
FIGMA_OUTPUT_DIR = WORKSPACE_ROOT / "figma_output"
REPORTS_DIR = WORKSPACE_ROOT / "reports"
SCREENSHOTS_DIR = WORKSPACE_ROOT / "Screenshots"
TESTCASES_PATH = WORKSPACE_ROOT / "testcases.xlsx"
DATA_PATH = WORKSPACE_ROOT / "data.xlsx"

SIEBEL_RUNNER_SCRIPT = WORKSPACE_ROOT / "siebel agent" / "scripts" / "run_siebel_testcases.py"
FIGMA_EXTRACT_SCRIPT = WORKSPACE_ROOT / "figma-extraction-standalone" / "scripts" / "figma_extraction" / "extract_visual_properties.py"


def safe_name(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", str(value or "").strip()).strip("._-")
    return cleaned[:80] or "page"


def markdown_cell(value: Any) -> str:
    """Normalize text for safe Markdown table rendering."""
    text = str(value or "")
    # Replace embedded line breaks that can split markdown table rows.
    text = re.sub(r"\s*\r?\n\s*", " ", text)
    # Escape pipe separators so they remain inside a single table cell.
    text = text.replace("|", "\\|")
    return text.strip()


def load_combined_env() -> Dict[str, str]:
    combined: Dict[str, str] = dict(os.environ)
    for env_file in [
        WORKSPACE_ROOT / ".env",
        WORKSPACE_ROOT / "siebel agent" / ".env",
        WORKSPACE_ROOT / "figma-extraction-standalone" / ".env",
    ]:
        if env_file.exists():
            combined.update(dotenv_values(env_file))
    return combined


def load_orchestrator_config(data_path: Path = DATA_PATH) -> Dict[str, Any]:
    """Load configuration settings from data.xlsx Config sheet merged with environment overrides."""
    env = load_combined_env()
    config: Dict[str, Any] = {}
    if data_path.exists():
        wb = openpyxl.load_workbook(data_path, data_only=True, read_only=True)
        if "Config" in wb.sheetnames:
            ws = wb["Config"]
            for row in ws.iter_rows(min_row=2, values_only=True):
                if row and row[0] is not None:
                    config[str(row[0]).strip().lower()] = row[1]
        wb.close()

    # Apply env overrides and token resolution
    for key, val in list(config.items()):
        if isinstance(val, str) and "{{" in val:
            token_match = re.search(r"\{\{\s*([A-Za-z0-9_]+)\s*\}\}", val)
            if token_match:
                token_key = token_match.group(1)
                replacement = env.get(token_key, env.get(token_key.upper()))
                if replacement is not None:
                    config[key] = replacement
        upper_key = key.upper()
        if upper_key in env and env[upper_key]:
            config[key] = env[upper_key]
        elif f"SIEBEL_{upper_key}" in env and env[f"SIEBEL_{upper_key}"]:
            config[key] = env[f"SIEBEL_{upper_key}"]
        elif f"FIGMA_{upper_key}" in env and env[f"FIGMA_{upper_key}"]:
            config[key] = env[f"FIGMA_{upper_key}"]

    for ek in ("FIGMA_FILE_KEY", "SIEBEL_NAV_SELECTORS"):
        if ek in env and env[ek]:
            config[ek.lower()] = env[ek]

    return config


# ---------------------------------------------------------------------------
# Excel Workbook Helpers
# ---------------------------------------------------------------------------

def load_discovered_pages(workbook_path: Path = TESTCASES_PATH) -> List[str]:
    """Extract page names discovered from Target Page or Pages Contained."""
    if not workbook_path.exists():
        return []
    wb = openpyxl.load_workbook(workbook_path, data_only=True, read_only=True)
    sheet = wb.active
    pages = []
    headers = {str(cell or "").strip().lower(): idx for idx, cell in enumerate(next(sheet.iter_rows(max_row=1, values_only=True)))}
    col_idx = headers.get("target page") if headers.get("target page") is not None else headers.get("pages contained")

    if col_idx is not None:
        for row in sheet.iter_rows(min_row=2, values_only=True):
            if len(row) > col_idx and row[col_idx]:
                for part in str(row[col_idx]).split(","):
                    name = part.strip()
                    if name and name not in pages:
                        pages.append(name)
    wb.close()
    return pages


def load_figma_mappings(
    testcases_path: Path = TESTCASES_PATH,
    data_path: Path = DATA_PATH,
) -> Dict[str, Dict[str, str]]:
    """Load Figma URL / Node ID mappings from the Figma_Mapping sheet in data.xlsx and testcases.xlsx."""
    mappings: Dict[str, Dict[str, str]] = {}
    for p in (data_path, testcases_path):
        if not p.exists():
            continue
        wb = openpyxl.load_workbook(p, data_only=True, read_only=True)
        if "Figma_Mapping" not in wb.sheetnames:
            wb.close()
            continue

        ws = wb["Figma_Mapping"]
        rows = list(ws.iter_rows(values_only=True))
        if rows:
            header_row = [str(c or "").strip().lower() for c in rows[0]]
            page_idx = 0
            url_idx = 1
            node_idx = 2
            for idx, h in enumerate(header_row):
                if "page" in h:
                    page_idx = idx
                elif "url" in h or "figma" in h:
                    url_idx = idx
                elif "node" in h:
                    node_idx = idx

            for r in rows[1:]:
                if r and len(r) > page_idx and r[page_idx]:
                    pname = str(r[page_idx]).strip()
                    furl = str(r[url_idx]).strip() if len(r) > url_idx and r[url_idx] else ""
                    nid = str(r[node_idx]).strip() if len(r) > node_idx and r[node_idx] else ""
                    mappings[pname] = {"url": furl, "node_id": nid}
                    mappings[safe_name(pname)] = {"url": furl, "node_id": nid}
        wb.close()
    return mappings


def save_figma_mapping(
    page_name: str,
    figma_url: str,
    node_id: str = "",
    notes: str = "",
    workbook_path: Path = TESTCASES_PATH,
) -> None:
    """Save or update a page mapping in Figma_Mapping sheet."""
    wb = openpyxl.load_workbook(workbook_path)
    if "Figma_Mapping" not in wb.sheetnames:
        ws = wb.create_sheet("Figma_Mapping")
        ws.append(["Page_Name", "Figma_URL", "Node_ID", "Notes"])
    else:
        ws = wb["Figma_Mapping"]

    found = False
    for row in range(2, ws.max_row + 1):
        existing_page = str(ws.cell(row, 1).value or "").strip()
        if existing_page.lower() == page_name.lower():
            ws.cell(row, 2, figma_url)
            if node_id:
                ws.cell(row, 3, node_id)
            if notes:
                ws.cell(row, 4, notes)
            found = True
            break

    if not found:
        ws.append([page_name, figma_url, node_id, notes or f"Added {datetime.now(timezone.utc).date()}"])

    wb.save(workbook_path)
    wb.close()


# ---------------------------------------------------------------------------
# Stage 1: Siebel Playwright Runner
# ---------------------------------------------------------------------------

def run_stage1_siebel(
    testcases_path: Path = TESTCASES_PATH,
    data_path: Path = DATA_PATH,
    json_dir: Path = SIEBEL_OUTPUT_DIR,
    screenshots_dir: Path = SCREENSHOTS_DIR,
) -> int:
    """Execute Siebel testcases via siebel agent/scripts/run_siebel_testcases.py."""
    print("=" * 70)
    print("STAGE 1: Running Siebel Test Automation via Playwright")
    print("=" * 70)
    json_dir.mkdir(parents=True, exist_ok=True)
    screenshots_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        sys.executable,
        str(SIEBEL_RUNNER_SCRIPT),
        "--testcases", str(testcases_path),
        "--data", str(data_path),
        "--workspace-root", str(WORKSPACE_ROOT),
        "--json-dir", str(json_dir),
        "--screenshots-dir", str(screenshots_dir),
    ]

    print(f"Command: {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=str(WORKSPACE_ROOT))
    if result.returncode == 0:
        print("[SUCCESS] Stage 1 completed successfully.")
    else:
        print(f"[WARNING] Stage 1 exited with code {result.returncode}.")
    return result.returncode


# ---------------------------------------------------------------------------
# Stage 2: Figma Extraction
# ---------------------------------------------------------------------------

def resolve_figma_url(
    page_name: str,
    mappings: Dict[str, Dict[str, str]],
    env: Dict[str, str],
    config: Optional[Dict[str, Any]] = None,
    allow_prompt: bool = True,
) -> Optional[str]:
    """Find Figma URL for page, checking mappings, env vars, and user prompt."""
    # 1. Check in Figma_Mapping sheet
    if page_name in mappings and mappings[page_name].get("url"):
        return mappings[page_name]["url"]
    s_name = safe_name(page_name)
    if s_name in mappings and mappings[s_name].get("url"):
        return mappings[s_name]["url"]

    # 2. Check in environment variables
    env_key = f"FIGMA_URL_{s_name.upper()}"
    if env.get(env_key):
        return env[env_key]

    # 3. Prompt user if enabled
    if allow_prompt:
        print(f"\n[USER INPUT NEEDED] Figma URL or Node ID not found for page: '{page_name}'")
        try:
            user_input = input(f"Please enter Figma URL (or node-id) for '{page_name}': ").strip()
            if user_input:
                url = user_input
                node_id = ""
                # If only node-id was entered, format into full URL if file key exists
                if re.fullmatch(r"^\d+[-:]\d+$", user_input):
                    node_id = user_input.replace("-", ":")
                    default_key = (config or {}).get("figma_file_key") or env.get("FIGMA_FILE_KEY") or ""
                    if default_key:
                        url = f"https://www.figma.com/design/{default_key}/?node-id={node_id.replace(':', '-')}"
                    else:
                        print("Figma file key is not configured in .env or data.xlsx. Please enter the full Figma URL.")
                        return None
                save_figma_mapping(page_name, url, node_id, "User provided via chat/CLI")
                return url
        except (EOFError, KeyboardInterrupt):
            pass

    return None


def run_stage2_figma(
    page_names: Optional[List[str]] = None,
    output_dir: Path = FIGMA_OUTPUT_DIR,
    allow_prompt: bool = True,
) -> int:
    """Extract Figma properties for each page into figma_output/<page>_figma.json."""
    print("=" * 70)
    print("STAGE 2: Extracting Figma Page Properties")
    print("=" * 70)
    output_dir.mkdir(parents=True, exist_ok=True)
    env = load_combined_env()
    config = load_orchestrator_config()
    mappings = load_figma_mappings()

    if not page_names:
        page_names = load_discovered_pages()
        # Also check files present in siebel_output
        for s_file in SIEBEL_OUTPUT_DIR.glob("*.json"):
            stem = s_file.stem
            # Clean step prefix if present: TOM_01_step_05_01_Enter_new_customer_details -> Enter_new_customer_details
            cleaned = re.sub(r"^[A-Za-z0-9_]+step_\d+_\d+_", "", stem)
            if cleaned not in page_names and stem not in page_names:
                page_names.append(cleaned)

    # Deduplicate by normalized name
    unique_pages = []
    seen_safe = set()
    for p in page_names:
        s = safe_name(p).lower()
        if s not in seen_safe:
            seen_safe.add(s)
            unique_pages.append(p)
    page_names = unique_pages

    if not page_names:
        print("[INFO] No pages found to extract. Stage 1 should be run first.")
        return 0

    print(f"Discovered {len(page_names)} target pages: {', '.join(page_names)}")
    success_count = 0

    for page_name in page_names:
        s_name = safe_name(page_name)
        out_file = output_dir / f"{s_name}_figma.json"
        figma_url = resolve_figma_url(page_name, mappings, env, config=config, allow_prompt=allow_prompt)

        if not figma_url:
            print(f"[SKIP] No Figma URL available for page '{page_name}'. Skipping.")
            continue

        print(f"\nExtracting Figma properties for: '{page_name}'")
        print(f"Figma URL: {figma_url}")
        print(f"Destination: {out_file.relative_to(WORKSPACE_ROOT)}")

        cmd = [
            sys.executable,
            str(FIGMA_EXTRACT_SCRIPT),
            "--figma-url", figma_url,
            "--output", str(out_file),
        ]
        result = subprocess.run(cmd, cwd=str(WORKSPACE_ROOT))
        if result.returncode == 0:
            print(f"[SUCCESS] Saved Figma properties: {out_file.name}")
            success_count += 1
        else:
            print(f"[ERROR] Figma extraction failed for '{page_name}' with code {result.returncode}")

    print(f"\n[STAGE 2 FINISHED] Extracted {success_count}/{len(page_names)} pages.")
    return 0 if success_count > 0 else 1


# ---------------------------------------------------------------------------
# Stage 3: Visual Parity Comparison & Report Generation
# ---------------------------------------------------------------------------

def normalize_color(value: Any) -> str:
    if not value or str(value).lower() in {"transparent", "rgba(0, 0, 0, 0)", "rgba(0,0,0,0)"}:
        return "#00000000"
    val = str(value).strip()
    if val.startswith("rgb"):
        nums = re.findall(r"\d+\.?\d*", val)
        if len(nums) >= 3:
            r, g, b = [int(float(x)) for x in nums[:3]]
            return f"#{r:02X}{g:02X}{b:02X}"
    if val.startswith("#"):
        return val.upper()
    return val


def find_matching_pairs() -> List[Tuple[str, Path, Path]]:
    """Match corresponding (Page, Figma JSON, Siebel JSON) pairs."""
    pairs = []
    figma_files = list(FIGMA_OUTPUT_DIR.glob("*_figma.json"))
    siebel_files = list(SIEBEL_OUTPUT_DIR.glob("*.json"))

    for f_path in figma_files:
        base_name = f_path.stem.replace("_figma", "")
        matching_siebel = None
        exact_match = SIEBEL_OUTPUT_DIR / f"{base_name}.json"
        if exact_match.exists():
            matching_siebel = exact_match
        else:
            for s_path in siebel_files:
                if s_path.stem.lower().endswith(f"_{base_name.lower()}") or base_name.lower() in s_path.stem.lower():
                    matching_siebel = s_path
                    break
        if matching_siebel:
            pairs.append((base_name, f_path, matching_siebel))

    return pairs


def generate_comparison_artifacts(
    figma_json_path: Path,
    siebel_json_path: Path,
    report_dir: Path,
    config: Optional[Dict[str, Any]] = None,
) -> Tuple[Path, Path, Dict[str, Any]]:
    """Compare Figma and Siebel visual JSONs, generating report.md and comparison.xlsx dynamically."""
    report_dir.mkdir(parents=True, exist_ok=True)
    report_md_path = report_dir / "report.md"
    comparison_xlsx_path = report_dir / "comparison.xlsx"

    if config is None:
        config = load_orchestrator_config()

    with open(figma_json_path, "r", encoding="utf-8") as f:
        figma_data = json.load(f)
    with open(siebel_json_path, "r", encoding="utf-8") as f:
        siebel_data = json.load(f)

    page_title = siebel_data.get("heading") or siebel_data.get("page") or figma_data.get("page") or "Page"

    # Load comparison rules & tolerances dynamically from configuration
    raw_containers = config.get("comparison_ignore_containers") or config.get("excluded_container_keywords") or "wrapper; container; column form; placeholder; / basic; item / label; left-button; right-button; search fields; outlines; overlay; chevron; spacer; button; buttons; checkbox; checkboxes; label"
    ignored_containers = [w.strip().lower() for w in str(raw_containers).split(";") if w.strip()]

    raw_presence_wl = config.get("comparison_presence_whitelist") or config.get("missing_element_keywords") or "heading; label; button; input; check; select; lookup; first; last; name; next; exit; title; details; plan"
    presence_whitelist = [w.strip().lower() for w in str(raw_presence_wl).split(";") if w.strip()]

    raw_extra_wl = config.get("comparison_extra_element_whitelist") or config.get("extra_element_keywords") or "manual; option; button; check; input; help"
    extra_whitelist = [w.strip().lower() for w in str(raw_extra_wl).split(";") if w.strip()]

    raw_dim_excl = config.get("comparison_exclude_dimension_keywords") or config.get("dimension_exclusion_keywords") or "label; first name; last name; heading; details; title; asterisk; *; lookup; text"
    exclude_dim_keywords = [w.strip().lower() for w in str(raw_dim_excl).split(";") if w.strip()]

    tolerance = float(config.get("comparison_dimension_tolerance_px") or config.get("dimension_tolerance_px") or 4.0)

    # Extract elements from Figma
    figma_elements = []
    def walk_figma(node):
        if isinstance(node, dict):
            if "element" in node or "text" in node:
                figma_elements.append(node)
            for c in node.get("elements", []):
                walk_figma(c)
    walk_figma(figma_data)

    # Extract controls & inputs & textElements from Siebel
    siebel_controls = siebel_data.get("controls", [])
    siebel_inputs = siebel_data.get("formInputs", [])
    siebel_text_elements = siebel_data.get("textElements", [])

    # Evaluate Form Element Presence
    presence_rows: List[Dict[str, str]] = []
    property_rows: List[Dict[str, str]] = []

    # Map presence - semantic elements only, ignore structural layout containers
    known_figma_labels = set()
    for el in figma_elements:
        text = (el.get("text") or "").strip()
        element_name = (el.get("element") or "").strip()
        if text:
            known_figma_labels.add(text)
        elif element_name:
            lower = element_name.lower().strip()
            if not any(w in lower for w in ignored_containers):
                if not element_name.startswith("."):
                    known_figma_labels.add(element_name)

    known_siebel_labels = set()
    for ctrl in siebel_controls:
        for fld in ("text", "label", "name"):
            val = (ctrl.get(fld) or "").strip()
            if val and len(val) < 80:
                known_siebel_labels.add(val)
    for inp in siebel_inputs:
        for fld in ("label", "name", "placeholder"):
            val = (inp.get(fld) or "").strip()
            if val and len(val) < 80:
                known_siebel_labels.add(val)
    for txt_el in siebel_text_elements:
        val = (txt_el.get("text") or "").strip()
        if val and len(val) < 80:
            known_siebel_labels.add(val)
    if siebel_data.get("heading"):
        known_siebel_labels.add(str(siebel_data["heading"]).strip())

    # 1. Matched presence
    def normalize_term(t: str) -> str:
        return re.sub(r"[^a-z0-9]", "", str(t or "").lower())

    matched_figma = set()
    matched_siebel = set()
    for f_label in sorted(known_figma_labels):
        f_norm = normalize_term(f_label)
        if not f_norm:
            continue
        for s_label in sorted(known_siebel_labels):
            s_norm = normalize_term(s_label)
            if not s_norm:
                continue
            if f_norm == s_norm or (len(f_norm) >= 3 and f_norm in s_norm) or (len(s_norm) >= 3 and s_norm in f_norm):
                matched_figma.add(f_label)
                matched_siebel.add(s_label)
                presence_rows.append({
                    "Property": f"{f_label} - presence",
                    "Figma Value": "Present",
                    "Siebel Value": "Present",
                    "Status": "Pass",
                    "Reason": f"Found in both Figma design reference and Siebel live capture ({s_label})."
                })
                break

    # 2. Figma only (Missing in Siebel -> Fail)
    for label in sorted(known_figma_labels - matched_figma):
        lower = label.lower()
        if any(w in lower for w in presence_whitelist):
            presence_rows.append({
                "Property": f"{label} - presence",
                "Figma Value": "Present",
                "Siebel Value": "Not present",
                "Status": "Fail",
                "Reason": "Expected element from Figma is absent in Siebel capture."
            })

    # 3. Siebel only (Extra in Siebel -> Needs Review)
    for label in sorted(known_siebel_labels - matched_siebel):
        lower = label.lower()
        if any(w in lower for w in extra_whitelist):
            presence_rows.append({
                "Property": f"{label} - presence (extra runtime element)",
                "Figma Value": "Not present",
                "Siebel Value": "Present",
                "Status": "Needs Review",
                "Reason": "Additional application option present in Siebel; approval or configuration unknown."
            })

    # Compare Shared Properties
    for el in figma_elements:
        label = (el.get("text") or el.get("element") or "").strip()
        if not label:
            continue
        norm_label = normalize_term(label)
        if not norm_label:
            continue

        # Look for match in textElements first (for rendered text/headings/labels)
        match_txt = next((t for t in siebel_text_elements if normalize_term(t.get("text")) == norm_label), None)
        # Look for match in controls (for buttons, inputs, selects)
        match_ctrl = next((c for c in siebel_controls if normalize_term(c.get("text")) == norm_label or normalize_term(c.get("label")) == norm_label), None)

        # Typography / Font Size
        f_font = el.get("typography", {}).get("fontSize")
        s_font = None
        if match_txt and match_txt.get("style", {}).get("fontSize"):
            s_font = match_txt["style"]["fontSize"]
        elif match_ctrl and match_ctrl.get("fontSize"):
            s_font = match_ctrl["fontSize"]

        if f_font and s_font:
            f_px = f"{round(float(f_font))}px"
            s_px = s_font if "px" in str(s_font) else f"{s_font}px"
            st = "Pass" if f_px == s_px else "Needs Review"
            property_rows.append({
                    "Property": f"{label} - text font size",
                "Figma Value": f_px,
                "Siebel Value": s_px,
                "Status": st,
            })

        # Color
        f_col = el.get("typography", {}).get("color") or el.get("color")
        s_col = None
        if match_txt and match_txt.get("style", {}).get("color"):
            s_col = match_txt["style"]["color"]
        elif match_ctrl and match_ctrl.get("color"):
            s_col = match_ctrl["color"]

        if f_col and s_col:
            f_norm = normalize_color(f_col)
            s_norm = normalize_color(s_col)
            st = "Pass" if f_norm == s_norm else "Needs Review"
            property_rows.append({
                "Property": f"{label} - text color",
                "Figma Value": f_norm,
                "Siebel Value": s_norm,
                "Status": st,
            })

        # Width / Height - EXCLUDE labels, headings and text nodes per scope rules
        is_dim_excluded = any(w in label.lower() for w in exclude_dim_keywords)
        if not is_dim_excluded and match_ctrl:
            f_w = el.get("width")
            s_w = match_ctrl.get("width")
            if f_w and s_w:
                diff = abs(float(f_w) - float(s_w))
                st = "Pass" if diff <= tolerance else "Needs Review"
                property_rows.append({
                    "Property": f"{label} - element box width",
                    "Figma Value": f"{round(float(f_w))}px",
                    "Siebel Value": f"{round(float(s_w))}px",
                    "Status": st,
                })

            f_h = el.get("height")
            s_h = match_ctrl.get("height")
            if f_h and s_h:
                diff = abs(float(f_h) - float(s_h))
                st = "Pass" if diff <= tolerance else "Needs Review"
                property_rows.append({
                    "Property": f"{label} - element box height",
                    "Figma Value": f"{round(float(f_h))}px",
                    "Siebel Value": f"{round(float(s_h))}px",
                    "Status": st,
                })

    # Build Markdown Report
    pass_cnt = sum(1 for r in presence_rows + property_rows if r["Status"] == "Pass")
    fail_cnt = sum(1 for r in presence_rows + property_rows if r["Status"] == "Fail")
    rev_cnt = sum(1 for r in presence_rows + property_rows if r["Status"] in ("Needs Review", "Review"))
    not_testable_cnt = sum(1 for r in presence_rows + property_rows if r["Status"] in ("Not Testable", "NOT TESTABLE"))
    total_cnt = pass_cnt + fail_cnt + rev_cnt + not_testable_cnt

    if fail_cnt > 0:
        overall = "FAIL"
    elif rev_cnt > 0:
        overall = "REVIEW"
    else:
        overall = "PASS"

    md_lines = [
        f"# {page_title}: Visual Parity Report",
        "",
        "## Business Summary",
        f"**Overall result: {overall}.** " + ("Discrepancies detected between Figma design reference and Siebel live capture." if overall == "FAIL" else ("Content matches; full visual parity is not established." if overall == "REVIEW" else "Full visual parity established.")),
        "",
        "| Assessment | Pass | Fail | Needs Review | Not Testable | Total |",
        "| --- | --- | --- | --- | --- | --- |",
        f"| Form element presence | {sum(1 for r in presence_rows if r['Status']=='Pass')} | {sum(1 for r in presence_rows if r['Status']=='Fail')} | {sum(1 for r in presence_rows if r['Status'] in ('Needs Review', 'Review'))} | {sum(1 for r in presence_rows if r['Status'] in ('Not Testable', 'NOT TESTABLE'))} | {len(presence_rows)} |",
        f"| Shared-element properties | {sum(1 for r in property_rows if r['Status']=='Pass')} | {sum(1 for r in property_rows if r['Status']=='Fail')} | {sum(1 for r in property_rows if r['Status'] in ('Needs Review', 'Review'))} | {sum(1 for r in property_rows if r['Status'] in ('Not Testable', 'NOT TESTABLE'))} | {len(property_rows)} |",
        f"| **Total** | **{pass_cnt}** | **{fail_cnt}** | **{rev_cnt}** | **{not_testable_cnt}** | **{total_cnt}** |",
        "",
        f"- **Figma Design Reference**: [{figma_json_path.name}]({figma_json_path.name})",
        f"- **Siebel Runtime Capture**: [{siebel_json_path.name}]({siebel_json_path.name})",
        f"- **Generated At**: {datetime.now(timezone.utc).isoformat()}",
        "",
        "## Form Element Presence",
        "| Property | Figma Value | Siebel Value | Status | Reason |",
        "| --- | --- | --- | --- | --- |",
    ]
    for r in presence_rows:
        md_lines.append(
            f"| {markdown_cell(r['Property'])} | {markdown_cell(r['Figma Value'])} | {markdown_cell(r['Siebel Value'])} | {markdown_cell(r['Status'])} | {markdown_cell(r.get('Reason', ''))} |"
        )

    if property_rows:
        md_lines.extend([
            "",
            "## Shared Element Properties",
            "Property naming guide: text font size = rendered text size; text color = rendered text color; element box width/height = rendered control bounding-box size (in px).",
            "| Property | Figma Value | Siebel Value | Status |",
            "| --- | --- | --- | --- |",
        ])
        for r in property_rows:
            md_lines.append(
                f"| {markdown_cell(r['Property'])} | {markdown_cell(r['Figma Value'])} | {markdown_cell(r['Siebel Value'])} | {markdown_cell(r['Status'])} |"
            )

    report_md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    # Build Excel Report (Exactly 4 columns: Property, Figma Value, Siebel Value, Status)
    wb = openpyxl.Workbook()
    ws_presence = wb.active
    ws_presence.title = "Form Presence"
    ws_props = wb.create_sheet(title="Properties")

    header = ["Property", "Figma Value", "Siebel Value", "Status"]
    header_fill = PatternFill(start_color="1F497D", end_color="1F497D", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")

    for ws, rows in [(ws_presence, presence_rows), (ws_props, property_rows)]:
        ws.append(header)
        for col in range(1, 5):
            cell = ws.cell(1, col)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")

        for item in rows:
            ws.append([item["Property"], item["Figma Value"], item["Siebel Value"], item["Status"]])
            status_cell = ws.cell(ws.max_row, 4)
            st = str(item["Status"]).lower()
            if "pass" in st:
                status_cell.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
                status_cell.font = Font(color="006100", bold=True)
            elif "fail" in st:
                status_cell.fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
                status_cell.font = Font(color="9C0006", bold=True)
            else:
                status_cell.fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
                status_cell.font = Font(color="9C6500", bold=True)

        for col in ws.columns:
            max_len = max(len(str(cell.value or "")) for cell in col)
            col_letter = openpyxl.utils.get_column_letter(col[0].column)
            ws.column_dimensions[col_letter].width = max(max_len + 4, 15)

    wb.save(comparison_xlsx_path)
    wb.close()

    # Formulate concise failure reasons for this page
    missing_elements = [r["Property"].replace(" - presence", "") for r in presence_rows if r["Status"] == "Fail"]
    property_fails = [f"{r['Property']} ({r['Figma Value']} vs {r['Siebel Value']})" for r in property_rows if r["Status"] == "Fail"]

    reasons_list = []
    if missing_elements:
        if len(missing_elements) <= 3:
            reasons_list.append(f"Missing elements: {', '.join(missing_elements)}")
        else:
            reasons_list.append(f"Missing {len(missing_elements)} elements ({', '.join(missing_elements[:3])}...)")
    if property_fails:
        if len(property_fails) <= 2:
            reasons_list.append(f"Property mismatches: {'; '.join(property_fails)}")
        else:
            reasons_list.append(f"{len(property_fails)} property mismatches ({'; '.join(property_fails[:2])}...)")

    concise_reason = "; ".join(reasons_list) if reasons_list else "All checks passed"

    summary_info = {
        "page": page_title,
        "base_name": page_title,
        "overall": overall,
        "fail_count": fail_cnt,
        "pass_count": pass_cnt,
        "review_count": rev_cnt,
        "concise_reason": concise_reason,
    }

    return report_md_path, comparison_xlsx_path, summary_info


def update_testcases_comparison_results(
    workbook_path: Path = TESTCASES_PATH,
    page_summaries: Optional[Dict[str, Dict[str, Any]]] = None,
) -> None:
    """Update testcases.xlsx with per-testcase comparison status and failure reason."""
    if not workbook_path.exists() or not page_summaries:
        return

    wb = openpyxl.load_workbook(workbook_path)
    sheet = wb.active

    headers = {}
    for col in range(1, sheet.max_column + 1):
        val = sheet.cell(1, col).value
        if val:
            headers[str(val).strip().lower()] = col

    col_target = headers.get("target page") or headers.get("pages contained") or 5
    col_status = headers.get("comparison status")
    col_reason = headers.get("failure reason")

    if not col_status:
        col_status = sheet.max_column + 1
        sheet.cell(1, col_status, "Comparison Status")
        headers["comparison status"] = col_status

    if not col_reason:
        col_reason = sheet.max_column + 1
        sheet.cell(1, col_reason, "Failure Reason")
        headers["failure reason"] = col_reason

    # Format header cells
    for col in (col_status, col_reason):
        c = sheet.cell(1, col)
        c.font = Font(name="Arial", size=10, bold=True)
        c.alignment = Alignment(horizontal="center", vertical="center")

    for row in range(2, sheet.max_row + 1):
        target_val = str(sheet.cell(row, col_target).value or "").strip()
        if not target_val:
            continue

        norm_target = safe_name(target_val).lower()

        # Find matching summary for this specific testcase row
        matched_summ = None
        for p_key, summ in page_summaries.items():
            norm_key = safe_name(p_key).lower()
            norm_page = safe_name(summ.get("page", "")).lower()
            norm_base = safe_name(summ.get("base_name", "")).lower()
            if (norm_target in norm_key or norm_key in norm_target or
                norm_target in norm_page or norm_page in norm_target or
                norm_target in norm_base or norm_base in norm_target):
                matched_summ = summ
                break

        if not matched_summ:
            continue

        status_cell = sheet.cell(row, col_status)
        reason_cell = sheet.cell(row, col_reason)

        if matched_summ.get("overall") == "FAIL":
            status_cell.value = "FAIL"
            status_cell.fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
            status_cell.font = Font(name="Calibri", size=11, bold=True, color="9C0006")
            status_cell.alignment = Alignment(horizontal="center", vertical="center")
            reason_cell.value = matched_summ.get("concise_reason", "Discrepancies found")
            reason_cell.alignment = Alignment(vertical="center")
        elif matched_summ.get("overall") in ("REVIEW", "Needs Review"):
            status_cell.value = "REVIEW"
            status_cell.fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
            status_cell.font = Font(name="Calibri", size=11, bold=True, color="9C6500")
            status_cell.alignment = Alignment(horizontal="center", vertical="center")
            reason_cell.value = matched_summ.get("concise_reason", "Content matches; full visual parity is not established (needs review)")
            reason_cell.alignment = Alignment(vertical="center")
        else:
            status_cell.value = "PASS"
            status_cell.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
            status_cell.font = Font(name="Calibri", size=11, bold=True, color="006100")
            status_cell.alignment = Alignment(horizontal="center", vertical="center")
            reason_cell.value = "All compared elements and properties passed"
            reason_cell.alignment = Alignment(vertical="center")

    wb.save(workbook_path)
    wb.close()


def run_stage3_compare(confirm_each: bool = True, target_page: Optional[str] = None) -> int:
    """Compare all available Figma vs Siebel JSON pairs."""
    print("=" * 70)
    print("STAGE 3: Visual Parity Comparison & Report Generation")
    print("=" * 70)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    config = load_orchestrator_config()
    pairs = find_matching_pairs()

    if target_page:
        norm_filter = safe_name(target_page).lower()
        pairs = [p for p in pairs if norm_filter in safe_name(p[0]).lower() or safe_name(p[0]).lower() in norm_filter]

    if not pairs:
        print(f"[INFO] No matching Figma and Siebel JSON pairs found{' for ' + target_page if target_page else ''}.")
        print(f"Siebel files in {SIEBEL_OUTPUT_DIR.name}: {[p.name for p in SIEBEL_OUTPUT_DIR.glob('*.json')]}")
        print(f"Figma files in {FIGMA_OUTPUT_DIR.name}: {[p.name for p in FIGMA_OUTPUT_DIR.glob('*.json')]}")
        return 0

    print(f"Found {len(pairs)} candidate comparison pair(s):")
    for idx, (pname, fpath, spath) in enumerate(pairs, 1):
        print(f"  [{idx}] Page: {pname}")
        print(f"      Figma:  {fpath.relative_to(WORKSPACE_ROOT)}")
        print(f"      Siebel: {spath.relative_to(WORKSPACE_ROOT)}")

    executed_count = 0
    page_summaries: Dict[str, Dict[str, Any]] = {}
    for pname, fpath, spath in pairs:
        if confirm_each:
            try:
                ans = input(f"\nConfirm comparison for page '{pname}'? (Y/n): ").strip().lower()
                if ans in ("n", "no"):
                    print(f"Skipped page: {pname}")
                    continue
            except (EOFError, KeyboardInterrupt):
                pass

        ts = datetime.now().strftime("%Y%m%d-%H%M%S")
        report_sub_dir = REPORTS_DIR / f"comparison-{safe_name(pname)}-{ts}"
        md_file, xlsx_file, summary_info = generate_comparison_artifacts(fpath, spath, report_sub_dir, config=config)
        summary_info["base_name"] = pname
        page_summaries[pname] = summary_info
        print(f"\n[SUCCESS] Generated reports for '{pname}':")
        print(f"  Markdown Report: {md_file.relative_to(WORKSPACE_ROOT)}")
        print(f"  Excel Report:    {xlsx_file.relative_to(WORKSPACE_ROOT)}")
        print(f"  Result:          {summary_info['overall']} (Fails: {summary_info['fail_count']})")
        executed_count += 1

    if executed_count > 0:
        update_testcases_comparison_results(TESTCASES_PATH, page_summaries)
        print(f"\n[SUCCESS] Updated comparison results, failed pages, and reasons in {TESTCASES_PATH.name}")

    return 0


# ---------------------------------------------------------------------------
# CLI Master Entry Point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="OrchestraAgent: Siebel Automation -> Figma Extraction -> Visual Parity Comparison")
    parser.add_argument("--stage", choices=["1", "2", "3", "all", "status"], default="all",
                        help="Pipeline stage to execute: 1 (Siebel), 2 (Figma), 3 (Compare), all, or status.")
    parser.add_argument("--auto-confirm", action="store_true", help="Auto confirm user prompts in Stage 3.")
    parser.add_argument("--no-prompt", action="store_true", help="Do not prompt for missing Figma URLs (skip instead).")
    parser.add_argument("--page", type=str, default=None, help="Filter execution or comparison to a specific page name.")
    args = parser.parse_args()

    if args.stage == "status":
        print("=== OrchestraAgent Pipeline Status ===")
        pages = load_discovered_pages()
        print(f"Discovered Pages in testcases.xlsx: {pages}")
        mappings = load_figma_mappings()
        print(f"Configured Figma Mappings: {list(mappings.keys())}")
        siebel_jsons = list(SIEBEL_OUTPUT_DIR.glob("*.json"))
        print(f"Siebel JSON files: {[f.name for f in siebel_jsons]}")
        figma_jsons = list(FIGMA_OUTPUT_DIR.glob("*.json"))
        print(f"Figma JSON files: {[f.name for f in figma_jsons]}")
        pairs = find_matching_pairs()
        print(f"Available Comparison Pairs: {len(pairs)}")
        return 0

    if args.stage in ("1", "all"):
        code = run_stage1_siebel()
        if code != 0 and args.stage != "all":
            sys.exit(code)

    if args.stage in ("2", "all"):
        target_pages = [args.page] if args.page else None
        code = run_stage2_figma(page_names=target_pages, allow_prompt=not args.no_prompt)
        if code != 0 and args.stage != "all":
            sys.exit(code)

    if args.stage in ("3", "all"):
        code = run_stage3_compare(confirm_each=not args.auto_confirm, target_page=args.page)
        sys.exit(code)


if __name__ == "__main__":
    main()
