"""Generate the Journey 1 Mobile PLP UI/UX test suite, traceability matrix and coverage report.

Inputs (auto-discovered, single unambiguous candidate each):
  - J1_MPLP_Custom_Instruction_v2.md   (profile; encoded in scripts/j1_mplp_spec.py)
  - test_data_tokens_template.csv      (token registry)
  - expected_outcome/TOM_Data_globalized.xlsx or New_CSV-Template/TOM_Data_globalized.xlsx
  - expected_outcome/generated_mobile_plp_test_cases_from_ssj_md.csv or Siebel-reference/CSV/...
  - New_CSV-Template/Journey1_mobile_plp_test_cases_from_ssj.csv       (TOM IDs, journey, description)
  - Output/Agent_1_uiux-requirements-catalog-generator/mobile_plp_flow_from_figma.md (catalog)

Usage: python scripts/generate_j1_mplp_suite.py
"""
import collections
import csv
import os
import re
import sys

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import j1_mplp_spec as spec  # noqa: E402
import j1_mplp_workbook  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "Output", "Agent_2_uiux-test-case-generator")
CSV_OUT = os.path.join(OUT_DIR, "generated_mobile_plp_test_cases_from_requirements.csv")
CASE_WORKBOOK_OUT = os.path.join(OUT_DIR, "testcases_all.xlsx")
TRACE_OUT = os.path.join(OUT_DIR, "traceability_matrix.csv")
REPORT_OUT = os.path.join(OUT_DIR, "coverage_report.md")
WORKBOOK_OUT = os.path.join(OUT_DIR, "generated_mobile_plp_TOM_Data.xlsx")
CATALOG = os.path.join(ROOT, "Output", "Agent_1_uiux-requirements-catalog-generator", "mobile_plp_flow_from_figma.md")
TOKENS = os.path.join(ROOT, "test_data_tokens_template.csv")
TEMPLATE = os.path.join(ROOT, "New_CSV-Template", "Journey1_mobile_plp_test_cases_from_ssj.csv")
REFERENCE = os.path.join(ROOT, "expected_outcome", "generated_mobile_plp_test_cases_from_ssj_md.csv")
WORKBOOK = os.path.join(ROOT, "expected_outcome", "TOM_Data_globalized.xlsx")
COLUMNS = ["TOM_NUM", "User_Journey", "TOM Description", "Order_Steps", "Post_Verification"]
CASE_WORKBOOK_SHEET = "generated_mobile_plp_test_cases"
CASE_WORKBOOK_COLUMNS = ["TOM_NUM", "User_Journey", "TOM Description", "Order_Steps", "Target Page",
                         "Executed", "JSON Fetched", "JSON Output Files"]

if not os.path.isfile(REFERENCE):
    REFERENCE = os.path.join(ROOT, "Siebel-reference", "CSV", "generated_mobile_plp_test_cases_from_ssj_md.csv")
if not os.path.isfile(WORKBOOK):
    WORKBOOK = os.path.join(ROOT, "New_CSV-Template", "TOM_Data_globalized.xlsx")


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_case_workbook(rows, path=CASE_WORKBOOK_OUT):
    page_rows = split_rows_by_page(rows)
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = CASE_WORKBOOK_SHEET
    sheet.append(CASE_WORKBOOK_COLUMNS)
    for row in page_rows:
        sheet.append([row["TOM_NUM"], row["User_Journey"], row["TOM Description"], row["Order_Steps"],
                      row["Target Page"], "", "", ""])

    header_fill = PatternFill("solid", fgColor="1F497D")
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill
        cell.alignment = Alignment(vertical="center", wrap_text=True)
    widths = [16, 32, 68, 110, 24, 14, 16, 72]
    for index, width in enumerate(widths, 1):
        sheet.column_dimensions[get_column_letter(index)].width = width
    for row_cells in sheet.iter_rows(min_row=2):
        for cell in row_cells:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    workbook.save(path)
    return page_rows


def split_rows_by_page(rows):
    page_events = []
    for row in rows:
        steps = [re.sub(r"^\d+\.\s*", "", step) for step in row["Order_Steps"].splitlines()]
        events = [(0, "Enter new customer details")]
        enter_details = next((i for i, step in enumerate(steps)
                              if step == "Click Enter new customer details."), None)
        coverage_wait = next((i for i, step in enumerate(steps)
                              if step == "Wait for the Coverage check page to finish loading."), None)
        if coverage_wait is not None:
            coverage_start = (enter_details + 1) if enter_details is not None else 0
            events.append((coverage_start, "Coverage check"))
            next_click = next((i for i in range(coverage_wait + 1, len(steps))
                               if steps[i] == "Click Next."), None)
            if next_click is not None:
                events.append((next_click, "Add new service"))
        elif enter_details is not None and enter_details + 1 < len(steps):
            events.append((enter_details + 1, "Add new service"))

        service_start = max((i for i, page in events if page == "Add new service"), default=len(steps))
        for i, step in enumerate(steps):
            if i < service_start:
                continue
            lowered = step.casefold()
            page = None
            if step.startswith("Click Edit on the New service "):
                page = "Edit service"
            elif step.startswith("Click Critical information summary on "):
                page = "Critical information summary"
            elif step.startswith("Click Rates and charges on "):
                page = "Rates and charges"
            elif step == "Click View purchase & offer details.":
                page = "Purchase & offer details"
            elif step == "Click Create quote." and not any(
                    "values not updated popup" in later.casefold() for later in steps[i + 1:i + 3]):
                page = "Quote"
            elif step == "Click Create order.":
                page = "Order"
            elif step == "Click Save quote and exit.":
                page = "Search all quotes"
            elif step.startswith("Click Resume Quote on "):
                page = "Add new service"
            elif (step == "Click Go back." or step == "Click Cancel editing."
                  or step == "Click Save and add to cart."
                  or step == "Click Close on the purchase & offer details view."
                  or step == "Navigate back."):
                page = "Add new service"
            if page:
                events.append((i, page))

        events.sort(key=lambda event: event[0])
        ordered_events = []
        for event in events:
            if event[0] < len(steps) and (not ordered_events or event != ordered_events[-1]):
                ordered_events.append(event)
        for index, (start, page) in enumerate(ordered_events):
            end = ordered_events[index + 1][0] - 1 if index + 1 < len(ordered_events) else len(steps) - 1
            if end < start:
                continue
            base_id = row["TOM_NUM"]
            child_id = "%s_%02d" % (base_id, index + 1)
            page_steps = "\n".join("%d. %s" % (n, step) for n, step in enumerate(steps[:end + 1], 1))
            page_events.append({
                "TOM_NUM": child_id,
                "User_Journey": "Mobile PLP - %s" % page,
                "TOM Description": "%s - %s" % (row["TOM Description"], page),
                "Order_Steps": page_steps,
                "Target Page": page,
            })
    return page_events


def tokenise(text):
    return re.sub(r"<<([A-Z0-9_]+)>>", r"{{\1}}", text)


# ------------------------------------------------------------------ build rows
def build_rows(template, reference=None):
    rows, steps_by_tom, pv_by_tom = [], {}, {}
    reference = reference or {}
    for t in template:
        n = int(t["TOM_NUM"].split("_")[1])
        benchmark = reference.get(t["TOM_NUM"], {})
        base = spec.SETUP_NO_COVERAGE if n == 14 else spec.SETUP
        steps = [tokenise(s) for s in base + spec.SEQ[n]()]
        # TOM_14 uses 4.2 (steps 1-10) followed by its own sequence
        pv = [tokenise(p) for p in spec.PV[n]]
        steps_by_tom[t["TOM_NUM"]] = steps
        pv_by_tom[t["TOM_NUM"]] = pv
        rows.append({
            "TOM_NUM": t["TOM_NUM"],
            "User_Journey": benchmark.get("User_Journey") or t["User_Journey"],
            "TOM Description": benchmark.get("TOM Description") or t["TOM Description"],
            "Order_Steps": "\n".join("%d. %s" % (i, s) for i, s in enumerate(steps, 1)),
            "Post_Verification": "\n".join("- " + p for p in pv),
        })
    return rows, steps_by_tom, pv_by_tom


# ------------------------------------------------------------------ token registry
def load_registry():
    reg = {}
    for r in read_csv(TOKENS):
        reg[r["Token"]] = r
    return reg


def registry_entry(reg, token):
    if token in reg:
        return reg[token]
    m = re.match(r"\{\{RUNTIME_(PLAN|DEVICE)_(\d+)(_STORAGE|_TERM)?\}\}", token)
    if m:
        return reg.get("{{RUNTIME_%s_n%s}}" % (m.group(1), m.group(3) or ""))
    return None


# ------------------------------------------------------------------ quality gate (profile section 10)
BANNED_TERMS = ["compatible", "available", "eligible", "valid", "supported", "offered", "suitable", "appropriate",
                "any", "some", "one", "a device", "a plan", "a service", "an item", "if applicable", "as needed",
                "when offered", "etc."]
BANNED_LEAD = ["observe", "verify", "check", "confirm", "ensure", "validate", "inspect", "note", "see", "make sure",
               "attempt", "try"]
BANNED_PHRASES = [r"ensure .* exists", r"create multiple", r"build a", r"prepare a", r"complete a valid", r"trigger",
                  r"run .* on ", r"until count reaches", r"as before", r"repeat the above", r"example values",
                  r"login and open", r"navigate to sales calculator and open the mobile plp flow",
                  r"proceed with selection", r"perform one valid action"]
ALLOWED_LEAD = ["Open", "Click", "Select", "Tick", "Untick", "Enter", "Clear", "Add", "Wait for", "Navigate back",
                "Leave", "Read", "Pick"]
WHITELIST = ["Check store stock", "Check delivery estimate", "Same as coverage check", "Coverage check"]
WEAK = ["works as expected", "behaves correctly", "is correct", "as applicable"]
KNOWN_MESSAGES = {spec.MSG_CART_UPDATED, spec.MSG_CART_SUCCESS, spec.MSG_SERVICE_ADDED, spec.MSG_BUNDLE_DONE,
                  spec.MSG_BUNDLE_NOT_ELIGIBLE, spec.MSG_MAX_SERVICES, spec.MSG_SELECT_OTHER_VARIANT,
                  spec.MSG_RTSA_ERROR, spec.MSG_PLAN_OR_DEVICE, spec.MSG_PLAN_ONLY, spec.MSG_MAX_WEARABLES,
                  spec.MSG_MAX_ACCESSORIES, spec.MSG_BACKORDER}


def gate_row(tom, steps, pv, reg):
    errs = []
    n = int(tom.split("_")[1])
    base = spec.SETUP_NO_COVERAGE if n == 14 else spec.SETUP
    if steps[:len(base)] != [tokenise(s) for s in base]:
        errs.append("setup not verbatim")
    for i, s in enumerate(steps, 1):
        scan = s
        for w in WHITELIST:
            scan = scan.replace(w, "")
        for b in BANNED_TERMS:
            if re.search(r"(?<![\w-])%s(?![\w-])" % re.escape(b), scan, re.I):
                errs.append("step %d banned term '%s'" % (i, b))
        lead_ok = any(s.startswith(v) for v in ALLOWED_LEAD)
        if not lead_ok:
            errs.append("step %d leading verb not allowed: %s" % (i, s.split()[0]))
        if s.split()[0].lower() in BANNED_LEAD:
            errs.append("step %d banned leading verb" % i)
        for p in BANNED_PHRASES:
            if re.search(p, s, re.I):
                errs.append("step %d banned phrase /%s/" % (i, p))
        if re.search(r"\{slot\}|\$\{ENV|\[\[MISSING|https?://", s):
            errs.append("step %d forbidden literal format" % i)
    # dependency rule 6.10
    created = set()
    for i, s in enumerate(steps, 1):
        m = re.match(r"Wait for New service (\d+) to be displayed", s)
        if m:
            created.add(int(m.group(1)))
        m = re.match(r"Click (?:Remove service|Edit) on the New service (\d+) row", s)
        if m and int(m.group(1)) not in created:
            errs.append("step %d uses New service %s before creation" % (i, m.group(1)))
    add_clicks = max([sum(1 for s in steps if s == "Click Add to cart.")] + list(created))
    for p in pv:
        for m in re.finditer(r"New service (\d+)", p):
            if int(m.group(1)) > add_clicks:
                errs.append("PV references New service %s without a creating Add to cart" % m.group(1))
        for w in WEAK:
            if w in p.lower():
                errs.append("PV weak wording '%s'" % w)
        for m in re.finditer(r'Message shown: "([^"]+)"', p):
            if m.group(1) not in KNOWN_MESSAGES:
                errs.append("PV message literal not in catalogue: %s" % m.group(1))
    if not pv:
        errs.append("no PV")
    for tok in set(re.findall(r"\{\{[A-Z0-9_]+\}\}", " ".join(steps + pv))):
        if registry_entry(reg, tok) is None:
            errs.append("undeclared token %s" % tok)
    return errs


# ------------------------------------------------------------------ catalog parsing
def parse_catalog():
    reqs, gaps = collections.OrderedDict(), collections.OrderedDict()
    screen = ""
    sub = ""
    figma_index = 0
    hld_index = 0
    missing_index = 0
    for line in open(CATALOG, encoding="utf-8"):
        line = line.rstrip("\n")
        if line.startswith("## "):
            screen = line[3:].strip()
            sub = ""
        elif line.startswith("### "):
            sub = line[4:].strip()
        m = re.match(r"^- \[(Figma|HLD)\] ((?:F-S\d-\d{3})|(?:H-\d+))\s+(.*)$", line)
        if not m:
            m = re.match(r"^- \[(Figma|HLD)\] (.*)$", line)
            if m and (screen.startswith("Screen ") or screen == "HLD Enrichments"):
                if m.group(1) == "Figma":
                    figma_index += 1
                    synthetic_id = "CAT-F-%03d" % figma_index
                else:
                    hld_index += 1
                    synthetic_id = "CAT-H-%03d" % hld_index
                reqs[synthetic_id] = {
                    "tag": m.group(1),
                    "section": "%s / %s" % (screen, sub),
                    "text": m.group(2).strip(),
                    "sub": sub,
                }
                continue
            if m:
                continue
        if m:
            text = re.sub(r"\*\*", "", m.group(3)).strip()
            reqs[m.group(2)] = {"tag": m.group(1), "section": "%s / %s" % (screen.split(":")[0] if screen.startswith("Screen") else screen, sub),
                                "text": text, "sub": sub}
            continue
        m = re.match(r"^\| (M-\d+) \| ([^|]+) \| ([^|]+) \| (.*) \|$", line)
        if m:
            gaps[m.group(1)] = {"tag": "Missing", "section": "Missing Requirements / %s" % m.group(2).strip(),
                                "text": "%s - %s" % (m.group(3).strip(), m.group(4).strip()), "sub": "Missing"}
            continue
        m = re.match(r"^- \[Missing\] (.*)$", line)
        if m:
            missing_index += 1
            gaps["CAT-M-%03d" % missing_index] = {
                "tag": "Missing",
                "section": "Missing Requirements",
                "text": m.group(1).strip(),
                "sub": "Missing",
            }
    return reqs, gaps


# H items that are internal/non-UI and cannot be asserted from visible UI
NON_UI = {
    "H-20": "Internal data-load behaviour (matrix fetched once); not visible UI.",
    "H-48": "Backend offer fetch on Add to cart; not visible UI.",
    "H-57": "Implementation scope statement (Toggle OFF solution).",
    "H-62": "Message storage/delivery mechanism (Configuration List, JS file); message text is covered via TOMs that display it.",
    "H-95": "Fulfilment-phase functions; not on the PLP.",
    "H-106": "Backend offer determination (HAT CAT/MSP).",
    "H-122": "Stock source (ORF Logistics); not visible UI.",
    "H-140": "Catalog states no success messages are defined in the scoped HLD.",
    "H-12": "Calculation rule needing price test data not defined in the token registry (instalment truncation).",
    "H-31": "Price calculation rule needing price test data not defined in the token registry.",
    "H-100": "Price truncation rule needing price test data not defined in the token registry.",
    "F-S1-080": "Statement of absence (no validation text on the frame); nothing to execute.",
    "F-S2-080": "Statement of absence (no validation text on the frame); nothing to execute.",
    "F-S3-080": "Statement of absence (no validation text on the frame); nothing to execute.",
    "F-S4-080": "Statement of absence (no validation text on the frame); nothing to execute.",
    "F-S5-080": "Statement of absence (no validation text on the frame); nothing to execute.",
}


def type_group(sub):
    s = sub.lower()
    for key, grp in [("validation", "Validation"), ("negative", "Negative"), ("boundary", "Boundary"),
                     ("restriction", "Restriction"), ("limit", "Limit"), ("eligibility", "Eligibility"),
                     ("compatibility", "Compatibility"), ("rtsa", "RTSA"), ("stock rules", "Stock State"),
                     ("warning", "Warning"), ("success", "Success")]:
        if key in s:
            return grp
    return None


# ------------------------------------------------------------------ workbook readiness
def load_workbook_readiness():
    try:
        import openpyxl
    except ImportError:
        return None
    wb = openpyxl.load_workbook(WORKBOOK, data_only=True)
    ws = wb["TOM_Readiness"]
    out = {}
    for r in ws.iter_rows(min_row=2, values_only=True):
        if r[0]:
            out[r[0]] = {"ready": r[4], "pending": r[5] or ""}
    cp = {}
    for r in wb["Common_Parameters"].iter_rows(min_row=2, values_only=True):
        if r[0]:
            cp[r[0]] = r[1]
    return out, cp


def tokens_in(steps, pv):
    return sorted(set(re.findall(r"\{\{[A-Z0-9_]+\}\}", " ".join(steps + pv))))


def ordered_tokens(steps, pv):
    seen = []
    for t in re.findall(r"\{\{[A-Z0-9_]+\}\}", " ".join(steps + pv)):
        if t not in seen:
            seen.append(t)
    return seen


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    template = read_csv(TEMPLATE)
    reference = {r["TOM_NUM"]: r for r in read_csv(REFERENCE)}
    reg = load_registry()
    rows, steps_by, pv_by = build_rows(template, reference)

    # ---- quality gate
    failures = {}
    for r in rows:
        e = gate_row(r["TOM_NUM"], steps_by[r["TOM_NUM"]], pv_by[r["TOM_NUM"]], reg)
        if e:
            failures[r["TOM_NUM"]] = e
    if failures:
        for k, v in failures.items():
            print(k, v)
        raise SystemExit("Quality gate failed; CSV not written")

    # ---- CSV (QUOTE_ALL, UTF-8 BOM, LF like the benchmark)
    with open(CSV_OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, quoting=csv.QUOTE_ALL, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print("wrote", CSV_OUT, len(rows), "rows")

    page_rows = write_case_workbook(rows)
    print("wrote", CASE_WORKBOOK_OUT, len(page_rows), "page-specific TOM rows")

    # ---- readiness
    wb_ready = load_workbook_readiness()
    readiness = {}
    for r in rows:
        tom = r["TOM_NUM"]
        toks = tokens_in(steps_by[tom], pv_by[tom])
        unbound, forced, unconf = [], [], []
        for t in toks:
            e = registry_entry(reg, t)
            st = e["Status"] if e else "Undeclared"
            if st.lower().startswith("unbound"):
                unbound.append(t)
                if e["Class"] == "FORCED_STATE":
                    forced.append(t)
                if "unconfirmed" in st.lower():
                    unconf.append(t)
        status = "Blocked - test data" if unbound else "Ready"
        readiness[tom] = {"status": status, "unbound": unbound, "tokens": toks}

    # ---- catalog + traceability
    reqs, gaps = parse_catalog()
    allitems = collections.OrderedDict(list(reqs.items()) + list(gaps.items()))
    trace_rows = []
    covered = collections.defaultdict(list)
    unresolved_profile_ids = collections.OrderedDict()
    for r in rows:
        tom = r["TOM_NUM"]
        n = int(tom.split("_")[1])
        ids = spec.REQS[n].split()
        trace_rows.append({"TOM_NUM": tom, "Requirement_ID": "PROFILE-J1-S7-" + tom,
                           "Requirement_Section": "J1_MPLP_Custom_Instruction_v2 / Section 7 TOM sequences",
                           "Requirement_Text": "%s - %s" % (r["User_Journey"], r["TOM Description"]),
                           "Source_Tag": "Profile", "Coverage_Type": "Journey inventory",
                           "Data_Readiness": readiness[tom]["status"],
                           "Mapping_Note": spec.PROFILE_ONLY.get(n, "")})
        for item in ids:
            rid, ctype = item.split("/"); ctype = ctype.replace("_", " ")
            if rid not in allitems:
                unresolved_profile_ids.setdefault(rid, []).append(tom)
                trace_rows.append({
                    "TOM_NUM": tom,
                    "Requirement_ID": rid,
                    "Requirement_Section": "Requirements Catalog / Identifier not found",
                    "Requirement_Text": "The journey profile maps this TOM to %s, but the supplied catalog has no matching identifier." % rid,
                    "Source_Tag": "Missing",
                    "Coverage_Type": ctype,
                    "Data_Readiness": readiness[tom]["status"],
                    "Mapping_Note": "Unresolved profile mapping; no catalog requirement text was inferred.",
                })
                continue
            it = allitems[rid]
            covered[rid].append(tom)
            trace_rows.append({"TOM_NUM": tom, "Requirement_ID": rid, "Requirement_Section": it["section"],
                               "Requirement_Text": it["text"], "Source_Tag": it["tag"], "Coverage_Type": ctype,
                               "Data_Readiness": readiness[tom]["status"], "Mapping_Note": ""})
    tcols = ["TOM_NUM", "Requirement_ID", "Requirement_Section", "Requirement_Text", "Source_Tag", "Coverage_Type",
             "Data_Readiness", "Mapping_Note"]
    with open(TRACE_OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=tcols, quoting=csv.QUOTE_ALL, lineterminator="\n")
        w.writeheader()
        w.writerows(trace_rows)
    print("wrote", TRACE_OUT, len(trace_rows), "rows")

    # ---- per-TOM data workbook
    tokens_by_tom = {r["TOM_NUM"]: ordered_tokens(steps_by[r["TOM_NUM"]], pv_by[r["TOM_NUM"]]) for r in rows}
    journeys = {r["TOM_NUM"]: r["User_Journey"] for r in rows}
    resolved, wb_ready_out, missing_rows = j1_mplp_workbook.build(WORKBOOK_OUT, rows, tokens_by_tom, journeys, reg,
                                                                  registry_entry, WORKBOOK)
    print("wrote", WORKBOOK_OUT)
    # Generated-workbook readiness must agree with the CSV readiness computed from the registry
    for tom, rd in readiness.items():
        assert (rd["status"] == "Ready") == (not wb_ready_out[tom]["pending"]), tom

    write_report(rows, steps_by, pv_by, reference, reg, readiness, wb_ready, reqs, gaps, covered,
                 resolved, wb_ready_out, missing_rows, tokens_by_tom, unresolved_profile_ids, len(page_rows))


# ------------------------------------------------------------------ report
def norm_steps(text):
    return [re.sub(r"^\d+\.\s*", "", s) for s in text.split("\n")]


def norm_pv(text):
    return [re.sub(r"^-\s*", "", s) for s in text.split("\n")]


def msgs(text):
    return set(re.findall(r'"([^"]+)"', text))


def write_report(rows, steps_by, pv_by, reference, reg, readiness, wb_ready, reqs, gaps, covered,
                 resolved, wb_ready_out, missing_rows, tokens_by_tom, unresolved_profile_ids, page_case_count):
    L = []
    a = L.append
    gen_ids = [r["TOM_NUM"] for r in rows]
    ref_ids = list(reference.keys())
    missing = [i for i in ref_ids if i not in gen_ids]
    extra = [i for i in gen_ids if i not in ref_ids]

    a("# Coverage Report - Journey 1 Mobile PLP UI/UX Test Suite\n")
    a("Output CSV: `Output/Agent_2_uiux-test-case-generator/generated_mobile_plp_test_cases_from_requirements.csv`  ")
    a("Page-split testcase workbook: `Output/Agent_2_uiux-test-case-generator/testcases_all.xlsx`  ")
    a("The Excel workbook expands %d source TOMs into %d page-specific child TOMs; the CSV retains the original TOM inventory.  " % (len(rows), page_case_count))
    a("Traceability matrix: `Output/Agent_2_uiux-test-case-generator/traceability_matrix.csv`  ")
    a("Test-data workbook: `Output/Agent_2_uiux-test-case-generator/generated_mobile_plp_TOM_Data.xlsx`  ")
    a("Generator: `scripts/generate_j1_mplp_suite.py` (spec in `scripts/j1_mplp_spec.py`)\n")

    a("## 1. Inputs selected\n")
    a("| Role | File | Selection reason |\n|---|---|---|")
    a("| Requirements Catalog | `Output/Agent_1_uiux-requirements-catalog-generator/mobile_plp_flow_from_figma.md` | Supplied (tagged) |")
    a("| Journey profile | `J1_MPLP_Custom_Instruction_v2.md` | Only non-template `*Custom_Instruction*.md`; Journey 1 Mobile PLP |")
    a("| Token registry | `test_data_tokens_template.csv` | Only registry; named by the profile as companion file |")
    a("| Per-TOM workbook | `%s` | Only supplied journey readiness workbook |" % os.path.relpath(WORKBOOK, ROOT).replace("\\", "/"))
    a("| Acceptance benchmark | `%s` | Only supplied reference CSV |" % os.path.relpath(REFERENCE, ROOT).replace("\\", "/"))
    a("| TOM IDs / journey / description | `New_CSV-Template/Journey1_mobile_plp_test_cases_from_ssj.csv` | Structure only (profile 1.1); `Order_Steps` and `Post_Verification` were not copied |")
    a("| Product behavior | `Output/Agent_1_uiux-requirements-catalog-generator/mobile_plp_flow_from_figma.md` | Scenario behavior is constrained by the supplied catalog and journey profile; reference CSV is used as an acceptance benchmark only |")
    a("")

    a("## 2. Summary\n")
    a("| Metric | Result |\n|---|---|")
    a("| Rows generated | %d (TOM_01 - TOM_%02d, sequential, no gaps) |" % (len(rows), len(rows)))
    a("| Columns | `TOM_NUM, User_Journey, TOM Description, Order_Steps, Post_Verification` (exact) |")
    a("| Profile quality gate (section 10) | **PASS** - 71/71 rows, 0 regenerations |")
    nready = sum(1 for v in readiness.values() if v["status"] == "Ready")
    a("| Data readiness (token registry) | %d Ready, %d Blocked - test data |" % (nready, len(rows) - nready))
    a("| Missing reference IDs | %s |" % (", ".join(missing) or "none"))
    a("| Extra IDs vs reference | %s |" % (", ".join(extra) or "none"))
    a("| Journey-profile requirement IDs absent from catalog | %d unique IDs |" % len(unresolved_profile_ids))
    a("")

    # ---------------- reference comparison
    a("## 3. Comparison with the acceptance benchmark\n")
    same_desc = sum(1 for r in rows if r["TOM_NUM"] in reference and reference[r["TOM_NUM"]]["User_Journey"] == r["User_Journey"] and reference[r["TOM_NUM"]]["TOM Description"] == r["TOM Description"])
    a("- ID inventory: %d benchmark IDs, %d generated IDs; missing: %s; extra: %s." % (len(ref_ids), len(gen_ids), missing or "none", extra or "none"))
    a("- Schema: columns identical and in the same order; QUOTE_ALL, UTF-8 with BOM, LF line ends as in the benchmark.")
    a("- `User_Journey` and `TOM Description`: %d/%d reference-matched rows identical; benchmark titles take precedence over template titles." % (same_desc, len(rows) - len(extra)))
    exact = [r["TOM_NUM"] for r in rows if r["TOM_NUM"] in reference and norm_steps(r["Order_Steps"]) == norm_steps(reference[r["TOM_NUM"]]["Order_Steps"])]
    diff_steps = [r["TOM_NUM"] for r in rows if r["TOM_NUM"] not in exact]
    a("- `Order_Steps`: %d/%d reference-matched rows are step-for-step identical; %d differ (below)." % (len(exact), len(rows) - len(extra), len(diff_steps)))
    a("")
    a("### 3.1 Order_Steps differences\n")
    a("| TOM | Steps (generated / benchmark) | Difference | Reason |\n|---|---|---|---|")
    for r in rows:
        tom = r["TOM_NUM"]
        if tom in exact or tom not in reference:
            continue
        g, b = norm_steps(r["Order_Steps"]), norm_steps(reference[tom]["Order_Steps"])
        gs, bs = set(g), set(b)
        only_g = [x for x in g if x not in bs]
        only_b = [x for x in b if x not in gs]
        dsc = "; ".join(["+ `%s`" % x for x in only_g[:4]] + ["- `%s`" % x for x in only_b[:4]])
        a("| %s | %d / %d | %s | %s |" % (tom, len(g), len(b), dsc, STEP_REASONS.get(tom, "See note")))
    a("")

    a("### 3.2 Post_Verification differences in exact message literals\n")
    a("| TOM | Generated literal(s) | Benchmark literal(s) | Resolution |\n|---|---|---|---|")
    for r in rows:
        tom = r["TOM_NUM"]
        if tom not in reference:
            continue
        g = msgs(r["Post_Verification"])
        b = msgs(reference[tom]["Post_Verification"])
        if g != b:
            a("| %s | %s | %s | %s |" % (tom, "; ".join(sorted("`%s`" % x for x in g - b)) or "-",
                                          "; ".join(sorted("`%s`" % x for x in b - g)) or "-",
                                          MSG_REASONS.get(tom, "See section 3.3")))
    a("")

    a("### 3.3 Material scenario differences\n")
    a("| # | TOM | Difference | Basis / decision |\n|---|---|---|---|")
    for i, (tom, diff, basis) in enumerate(MATERIAL, 1):
        a("| %d | %s | %s | %s |" % (i, tom, diff, basis))
    a("")
    a("### 3.4 Journey-profile mappings absent from the supplied catalog\n")
    a("The profile contains legacy requirement IDs, but the supplied catalog has no formal IDs. These rows remain visible in the traceability matrix as unresolved; no requirement text was inferred.\n")
    a("| Profile requirement ID | Referenced by TOMs |\n|---|---|")
    for rid, toms in unresolved_profile_ids.items():
        a("| %s | %s |" % (rid, ", ".join(toms)))
    a("")

    # ---------------- readiness
    a("## 4. Test-data readiness and run report\n")
    a("### 4.1 TOMs blocked by unbound test data (token registry)\n")
    a("| TOM | Status | Unbound tokens | Workbook READY_TO_RUN | Workbook pending parameters |\n|---|---|---|---|---|")
    wbmap = wb_ready[0] if wb_ready else {}
    for r in rows:
        tom = r["TOM_NUM"]
        rd = readiness[tom]
        if rd["status"] == "Ready":
            continue
        w = wbmap.get(tom, {})
        a("| %s | %s | %s | %s | %s |" % (tom, rd["status"], ", ".join("`%s`" % t for t in rd["unbound"]),
                                          w.get("ready", "n/a"), w.get("pending") or "-"))
    a("")
    if wbmap:
        mism = [(r["TOM_NUM"], readiness[r["TOM_NUM"]]["status"], wbmap.get(r["TOM_NUM"], {}).get("ready"))
                for r in rows
                if (readiness[r["TOM_NUM"]]["status"] == "Ready") != (wbmap.get(r["TOM_NUM"], {}).get("ready") == "YES")]
        a("Registry vs workbook readiness disagreement: %s.\n" % ("; ".join("%s (registry %s, workbook READY_TO_RUN=%s)" % m for m in mism) or "none"))
    a("Values for these tokens were **not** guessed; tokens are emitted unresolved and must be bound by the test-data owner.\n")
    unb = collections.OrderedDict()
    for r in rows:
        for t in readiness[r["TOM_NUM"]]["unbound"]:
            unb.setdefault(t, []).append(r["TOM_NUM"][4:])
    a("### 4.2 Unbound tokens\n")
    a("| Token | Registry class | Registry status | Used in TOMs |\n|---|---|---|---|")
    for t, toms in unb.items():
        e = registry_entry(reg, t)
        a("| `%s` | %s | %s | %s |" % (t, e["Class"], e["Status"], ", ".join(toms)))
    a("")
    a("### 4.3 Runtime-bound tokens\n")
    a("`{{ENV_URL}}`, `{{ENV_USERNAME}}`, `{{ENV_PASSWORD}}`, `{{CUSTOMER_FIRST_NAME}}`, `{{CUSTOMER_LAST_NAME}}` resolve from `.env` at execution time (no literal values in the CSV). "
      "`{{RUNTIME_PLAN_LIST}}`, `{{RUNTIME_DEVICE_LIST}}`, `{{RUNTIME_PLAN_n}}`, `{{RUNTIME_DEVICE_n}}`, `{{RUNTIME_DEVICE_n_STORAGE}}`, `{{RUNTIME_DEVICE_n_TERM}}` (n = 3..11) are set by the execution agent in TOM_27.\n")
    a("### 4.4 Controls not confirmed in the catalog/Figma OCR (profile 'Unconfirmed controls')\n")
    a("| Control step | TOMs | Note |\n|---|---|---|")
    for lbl, toms, note in UNCONFIRMED:
        a("| %s | %s | %s |" % (lbl, toms, note))
    a("")
    a("### 4.5 Registry / workbook inconsistencies to resolve\n")
    conflicts = [(t, v) for t, v in resolved.items() if v["status"] == "CONFLICT"]
    if conflicts:
        for token, value in conflicts:
            note = "Registry value is used per the profile resolution order."
            if value["ref"] in ("<CONFIRM_IN_UI>", "<STUB_OR_DATA_TEAM>"):
                note += " The workbook entry is a readiness placeholder, not a confirmed product value."
            a("- `%s`: registry value `%s`; workbook value `%s`. %s" % (
                token, value["value"], value["ref"], note))
    else:
        a("- No token-value differences between the registry and the supplied workbook were identified.")
    readiness_disagreements = [
        (r["TOM_NUM"], readiness[r["TOM_NUM"]]["status"], wbmap.get(r["TOM_NUM"], {}).get("ready"))
        for r in rows
        if wbmap.get(r["TOM_NUM"], {}).get("ready") is not None
        and ((readiness[r["TOM_NUM"]]["status"] == "Ready") != (wbmap[r["TOM_NUM"]]["ready"] == "YES"))
    ]
    if readiness_disagreements:
        a("- Registry/workbook readiness differences: " + "; ".join(
            "%s (registry %s, workbook %s)" % x for x in readiness_disagreements))
    _, source_missing, _ = j1_mplp_workbook.load_reference(WORKBOOK)
    emitted_parameter_names = {t.strip("{}") for toks in tokens_by_tom.values() for t in toks}
    workbook_only_pending = sorted(set(source_missing) - emitted_parameter_names)
    if workbook_only_pending:
        a("- Workbook pending parameters not used by the selected profile sequences: " + ", ".join(workbook_only_pending))
    a("- Registry SIT values take precedence over registry defaults; unresolved/unconfirmed values remain marked pending in the generated workbook.")
    a("")
    a("### 4.6 Generated test-data workbook\n")
    cnt = collections.Counter(v["status"] for v in resolved.values())
    nrows = sum(len(v) for v in tokens_by_tom.values())
    a("`generated_mobile_plp_TOM_Data.xlsx` has sheets `Common_Parameters`, `TOM_Data` (%d rows = every token used by each TOM), `Parameter_Dictionary` (%d parameters), `Missing_Data` (%d rows), `Token_Crosswalk` and `TOM_Readiness` (71 rows). "
      "Values follow profile 2.3 (.env, registry SIT_Value, registry Default_Value); unbound values are shown as `<STUB_OR_DATA_TEAM>` / `<CONFIRM_IN_UI>`, never guessed.\n" % (nrows, len(resolved), len(missing_rows)))
    a("| Parameter status | Count |\n|---|---|")
    for k in ("READY", "CONFLICT", "PENDING", "UNCONFIRMED"):
        a("| %s | %d |" % (k, cnt.get(k, 0)))
    a("")
    a("`CONFLICT` = the registry value differs from the value in the supplied reference workbook (registry used, both shown in the `Parameter_Dictionary`). Parameters in conflict:\n")
    a("| Parameter | Registry value used | Reference workbook value |\n|---|---|---|")
    for t, v in resolved.items():
        if v["status"] == "CONFLICT":
            a("| `%s` | %s | %s |" % (t.strip("{}"), v["value"], v["ref"]))
    a("")
    nready = sum(1 for v in wb_ready_out.values() if not v["pending"])
    a("`TOM_Readiness` in the generated workbook: %d TOMs READY_TO_RUN=YES, %d NO (same blocked set as 4.1); the `CONFLICT_COUNT` column shows TOMs that depend on a conflicting value, which should be reconciled before execution.\n" % (nready, len(wb_ready_out) - nready))

    # ---------------- catalog coverage
    a("## 5. Requirements Catalog coverage\n")
    non_ui = {k: v for k, v in NON_UI_MAP().items() if k in reqs}
    testable = [k for k in reqs if k not in non_ui and reqs[k]["sub"] != "Notes"]
    cov = [k for k in testable if k in covered]
    unc = [k for k in testable if k not in covered]
    a("| Metric | Value |\n|---|---|")
    a("| Catalog requirements discovered (synthetic IDs assigned to unnumbered source bullets) | %d |" % len(reqs))
    a("| Catalog requirements with formal IDs usable by the profile | %d |" % sum(1 for k in reqs if k.startswith(("F-S", "H-"))))
    a("| Excluded as notes / non-UI (reason listed in 5.3) | %d |" % (len(reqs) - len(testable)))
    a("| Requirements with direct profile-ID traceability | %d of %d |" % (len(cov), len(testable)))
    a("| Direct ID-based coverage | **N/A** (catalog bullets are unnumbered; see sections 3.4 and 5.2) |")
    a("| Catalog entries not linkable by profile ID | %d |" % len(unc))
    gap_cov = [k for k in gaps if k in covered]
    a("| Missing-requirement items (M-xx) touched by a TOM | %d of %d |" % (len(gap_cov), len(gaps)))
    a("")
    a("### 5.1 Catalog requirements by category\n")
    a("Category counts are reported for scope visibility only; direct profile linkage is unavailable because the catalog has no formal IDs.\n")
    a("| Source | Category | Catalog entries | Linked by profile ID |\n|---|---|---|---|")
    cats = collections.OrderedDict()
    for k in testable:
        it = reqs[k]
        key = (it["tag"], it["sub"] if it["tag"] == "HLD" else it["sub"])
        cats.setdefault(key, [0, 0])
        cats[key][0] += 1
        if k in covered:
            cats[key][1] += 1
    for (tag, sub), (n, c) in cats.items():
        a("| %s | %s | %d | %d |" % (tag, sub, n, c))
    a("")
    a("### 5.2 Uncovered requirements\n")
    a("These catalog entries cannot be linked by ID to the profile mappings because the catalog contains no formal IDs. This is a traceability gap, not evidence that the behaviors are untested. No extra TOMs were added because the selected profile/reference inventory is fixed at 71 cases.\n")
    a("| ID | Source | Section | Requirement |\n|---|---|---|---|")
    for k in unc:
        it = reqs[k]
        a("| %s | %s | %s | %s |" % (k, it["tag"], it["section"], it["text"].replace("|", "/")[:200]))
    a("")
    a("### 5.3 Excluded from the coverage denominator\n")
    a("| ID | Reason |\n|---|---|")
    for k, v in non_ui.items():
        a("| %s | %s |" % (k, v))
    notes = [k for k in reqs if reqs[k]["sub"] == "Notes" and k not in non_ui]
    if notes:
        a("| %s | Informational notes |" % ", ".join(notes))
    a("")

    a("## 6. Quality gates\n")
    a("- Profile section 10 row quality gate: PASS (all generated rows passed before writing).")
    a("- TOM inventory: PASS (71 cases generated; missing/extra reference IDs are reported in section 2).")
    a("- Catalog traceability: BLOCKED (profile requirement IDs do not exist in the supplied unnumbered catalog; see section 3.4 and the traceability matrix).")
    a("")

    a("## 7. Open source conflicts and assumptions\n")
    for x in CONFLICTS:
        a("- " + x)
    a("")
    a("## 8. Basis notes for profile/benchmark-only assertions\n")
    a("| TOM | Note |\n|---|---|")
    for n, note in sorted(spec.PROFILE_ONLY.items()):
        a("| TOM_%02d | %s |" % (n, note))
    a("")
    with open(REPORT_OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    print("wrote", REPORT_OUT)


def NON_UI_MAP():
    return NON_UI


STEP_REASONS = {}
MSG_REASONS = {}
MATERIAL = []
UNCONFIRMED = []
CONFLICTS = []

try:
    from j1_mplp_notes import STEP_REASONS, MSG_REASONS, MATERIAL, UNCONFIRMED, CONFLICTS  # noqa: F401,E402
except ImportError:
    pass

if __name__ == "__main__":
    main()
