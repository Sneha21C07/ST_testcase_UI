"""Build the per-TOM test-data workbook that accompanies the generated CSV.

Value resolution (profile 2.3): .env binding -> registry SIT_Value -> registry Default_Value -> pending.
The registry (test_data_tokens_template.csv) is authoritative for values; the supplied reference workbook is used
only to flag disagreements and to reuse its data-request wording. Nothing is guessed for unbound parameters.
"""
import collections
import re

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

PLACEHOLDER = {"FORCED_STATE": "<STUB_OR_DATA_TEAM>", "default": "<CONFIRM_IN_UI>"}


def _env_binding(sit):
    m = re.match(r"from \.env (\w+)", sit or "")
    return m.group(1) if m else None


def resolve(token, entry):
    """Return (value, source, status, note) for one token using the registry row."""
    name = token.strip("{}")
    cls = entry["Class"]
    reg_status = entry["Status"].strip()
    desc = entry["Description"]
    src_txt = entry["Source"]
    if cls == "RUNTIME":
        return ("set by execution agent at runtime", "RUNTIME", "READY", "%s. Logged by the execution agent; reused later in the same TOM only." % desc)
    env_key = _env_binding(entry["SIT_Value"]) or _env_binding(entry["UAT_Value"])
    if cls == "ENV" or env_key:
        key = env_key or name
        return (".env:%s" % key, "ENV", "READY", "%s. Execution agent reads key %s from .env; never stored in the CSV." % (desc, key))
    sit, default = entry["SIT_Value"].strip(), entry["Default_Value"].strip()
    if reg_status.lower().startswith("unbound"):
        status = "UNCONFIRMED" if "unconfirmed" in reg_status.lower() else "PENDING"
        if sit or default:
            return (sit or default, "TOKENS_CSV", status, "%s. Registry status '%s'. Source: %s." % (desc, reg_status, src_txt))
        ph = PLACEHOLDER.get(cls, PLACEHOLDER["default"])
        return (ph, "PENDING", status, "%s. Registry status '%s'; value not supplied and not guessed. Source: %s." % (desc, reg_status, src_txt))
    if sit:
        return (sit, "TOKENS_CSV", "READY", "%s. Registry SIT_Value. Source: %s." % (desc, src_txt))
    if default:
        return (default, "TOKENS_CSV", "READY", "%s. Registry Default_Value (no SIT_Value). Source: %s." % (desc, src_txt))
    return (PLACEHOLDER["default"], "PENDING", "PENDING", "%s. Registry marks Bound but no value exists." % desc)


def load_reference(path):
    """First non-env reference value per parameter, reference missing-data wording and reference readiness."""
    wb = load_workbook(path, data_only=True)
    vals, missing, ready = {}, {}, {}
    for r in wb["TOM_Data"].iter_rows(min_row=2, values_only=True):
        if r[0] and r[1] and r[1] not in vals and r[2] is not None:
            vals[r[1]] = str(r[2])
    for r in wb["Missing_Data"].iter_rows(min_row=2, values_only=True):
        if r[0] and r[1] and r[1] not in missing:
            missing[r[1]] = (r[3], r[4])
    for r in wb["TOM_Readiness"].iter_rows(min_row=2, values_only=True):
        if r[0]:
            ready[r[0]] = (r[4], r[5] or "")
    return vals, missing, ready


def _same(a, b):
    return re.sub(r"\s+", " ", a).strip().lower() == re.sub(r"\s+", " ", b).strip().lower()


def build(path, rows, tokens_by_tom, journeys, reg, entry_fn, ref_path, how_overrides=None):
    ref_vals, ref_missing, ref_ready = load_reference(ref_path)
    resolved = {}
    for toks in tokens_by_tom.values():
        for t in toks:
            if t not in resolved:
                e = entry_fn(reg, t)
                if e is None:
                    raise SystemExit("token %s is not declared in the registry" % t)
                v, s, st, n = resolve(t, e)
                ref = ref_vals.get(t.strip("{}"))
                conflict = (st == "READY" and s == "TOKENS_CSV" and ref is not None and not _same(ref, v))
                if conflict:
                    st = "CONFLICT"
                    n += " Reference workbook value differs: '%s'. Registry value used." % ref
                if s == "ENV" and ref and ref.startswith(".env:") and ref != v:
                    n += " Reference workbook binds %s." % ref
                resolved[t] = dict(value=v, source=s, status=st, note=n, ref=ref, cls=e["Class"], entry=e)

    used_by = collections.OrderedDict()
    for tom, toks in tokens_by_tom.items():
        for t in toks:
            used_by.setdefault(t, []).append(tom)
    all_toms = list(tokens_by_tom)

    wb = Workbook()
    hdr_font = Font(bold=True, color="FFFFFF")
    hdr_fill = PatternFill("solid", fgColor="305496")
    flag = {"PENDING": "F8CBAD", "UNCONFIRMED": "FFE699", "CONFLICT": "FFF2CC"}

    def sheet(ws, header, data, widths, status_col=None):
        ws.append(header)
        for r in data:
            ws.append(r)
        for c in ws[1]:
            c.font, c.fill = hdr_font, hdr_fill
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w
        for row in ws.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(vertical="top", wrap_text=True)
            if status_col is not None and row[status_col].value in flag:
                row[status_col].fill = PatternFill("solid", fgColor=flag[row[status_col].value])

    # Common_Parameters: tokens used by every TOM
    ws = wb.active
    ws.title = "Common_Parameters"
    common = [t for t, toms in used_by.items() if len(toms) == len(all_toms)]
    sheet(ws, ["PARAMETER", "VALUE", "SOURCE"],
          [[t.strip("{}"), resolved[t]["value"], resolved[t]["source"]] for t in common], [42, 50, 16])

    # TOM_Data
    data, readiness = [], {}
    for tom in all_toms:
        pend, conf = [], []
        for t in tokens_by_tom[tom]:
            r = resolved[t]
            data.append([tom, t.strip("{}"), r["value"], r["source"], r["note"], r["status"]])
            if r["status"] in ("PENDING", "UNCONFIRMED"):
                pend.append(t.strip("{}"))
            if r["status"] == "CONFLICT":
                conf.append(t.strip("{}"))
        readiness[tom] = dict(count=len(tokens_by_tom[tom]), pending=pend, conflicts=conf)
    ws = wb.create_sheet("TOM_Data")
    sheet(ws, ["TOM_NUM", "PARAMETER", "VALUE", "SOURCE", "NOTE", "STATUS"], data, [10, 34, 48, 14, 100, 14], status_col=5)

    # Parameter_Dictionary
    pdict = []
    for t, toms in used_by.items():
        r = resolved[t]
        pdict.append([t.strip("{}"), t, r["value"], r["source"], ", ".join(toms), r["note"], r["status"], r["ref"] or ""])
    ws = wb.create_sheet("Parameter_Dictionary")
    sheet(ws, ["PARAMETER", "TOKEN_IN_TESTCASE", "VALUE", "SOURCE", "USED_BY_TOMS", "NOTE", "STATUS", "REFERENCE_WORKBOOK_VALUE"],
          pdict, [32, 40, 48, 14, 60, 100, 14, 44], status_col=6)

    # Missing_Data
    miss = []
    for tom in all_toms:
        for t in tokens_by_tom[tom]:
            r = resolved[t]
            if r["status"] not in ("PENDING", "UNCONFIRMED"):
                continue
            name = t.strip("{}")
            why, how = ref_missing.get(name, (None, None))
            e = r["entry"]
            if not why:
                why = e["Description"]
            if not how:
                how = (how_overrides or {}).get(name)
            if not how:
                if r["status"] == "UNCONFIRMED":
                    how = "Open the PLP in the target environment and copy the exact visible label of the control; record it in the registry. Not guessed."
                elif r["cls"] == "FORCED_STATE":
                    how = "Raise an NPE data/stub request so the target variant returns the required state; record the exact card title."
                else:
                    how = "Open the PLP in the target environment and copy the exact visible card/option title as displayed."
            miss.append([tom, name, r["value"], why, how])
    ws = wb.create_sheet("Missing_Data")
    sheet(ws, ["TOM_NUM", "PARAMETER", "VALUE_TO_PROVIDE", "WHY_NEEDED", "HOW_TO_GET / EXAMPLE"], miss, [10, 34, 24, 70, 100])

    # Token_Crosswalk: registry token <-> reference workbook parameter
    cw = []
    for t, toms in used_by.items():
        r = resolved[t]
        name = t.strip("{}")
        in_ref = name in ref_vals or r["source"] == "ENV" or r["cls"] == "RUNTIME"
        if r["status"] == "CONFLICT":
            change, comment = "VALUE_DIFFERS", "Registry value used; reference workbook value '%s' differs." % r["ref"]
        elif name not in ref_vals and r["cls"] not in ("ENV", "RUNTIME"):
            change, comment = "NEW_IN_SUITE", "Parameter not present in the reference workbook TOM_Data."
        else:
            change, comment = "SAME", "Registry and reference workbook agree (or reference is an .env binding)."
        scope = "ALL" if len(toms) == len(all_toms) else ",".join(x[4:] for x in toms)
        cw.append([name, name, t, r["cls"], scope, change, comment])
    ws = wb.create_sheet("Token_Crosswalk")
    sheet(ws, ["REFERENCE_PARAMETER", "REGISTRY_PARAMETER", "TOKEN_IN_TESTCASE", "REGISTRY_CLASS", "TOM_SCOPE", "CHANGE", "COMMENT"],
          cw, [30, 30, 40, 16, 40, 16, 90])

    # TOM_Readiness
    rd = []
    for tom in all_toms:
        x = readiness[tom]
        ref_ready_flag = ref_ready.get(tom, ("n/a", ""))[0]
        rd.append([tom, journeys[tom], x["count"], len(x["pending"]), "NO" if x["pending"] else "YES",
                   ", ".join(x["pending"]), len(x["conflicts"]), ", ".join(x["conflicts"]), ref_ready_flag])
    ws = wb.create_sheet("TOM_Readiness")
    sheet(ws, ["TOM_NUM", "User_Journey", "PARAMETER_COUNT", "PENDING_COUNT", "READY_TO_RUN", "PENDING_PARAMETERS",
               "CONFLICT_COUNT", "CONFLICT_PARAMETERS", "REFERENCE_WORKBOOK_READY"], rd, [10, 52, 16, 14, 14, 70, 16, 70, 24])
    wb.save(path)
    return resolved, readiness, miss
