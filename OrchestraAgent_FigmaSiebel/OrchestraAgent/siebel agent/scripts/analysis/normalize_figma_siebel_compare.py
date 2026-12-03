#!/usr/bin/env python3
import argparse
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Tuple

_env_labels = os.environ.get("COMPARISON_ESSENTIAL_LABELS")
ESSENTIAL_LABELS = [x.strip().lower() for x in _env_labels.split(";")] if _env_labels else [
    "enter new customer details",
    "sales calculator",
    "search all quotes",
    "first name",
    "last name",
    "next",
    "home",
    "customer overview",
    "cases",
    "connection",
    "channel validation",
    "service request",
    "customer accounts",
]

_env_noise = os.environ.get("COMPARISON_LAYOUT_NOISE")
LAYOUT_NOISE = {x.strip().lower() for x in _env_noise.split(";")} if _env_noise else {
    "main",
    "top",
    "logo",
    "menu bar",
    "controls",
    "column",
    "spacer",
    "breadcrumb wrapper",
    "breadcrumbs",
    "breadcrumb 1",
    "tab wrapper",
    "primary tabs",
    "subtabs",
    "subtab 1",
    "subtab 2",
    "tab 1",
    "tab 2",
    "tab 3",
    "tab 4",
    "tab 5",
    "tab 6",
    "tab 7",
    "tab 8",
    "overflow wrapper",
    "content",
    "content wrapper",
    "text",
    "fields",
    "input wrapper",
    "input label",
    "input placeholder",
    "placeholder",
    "icon",
    "button",
    "label",
    "dropdown",
    "form item / horizontal",
    "input / basic",
    "input / item / label horizontal",
    "chevron",
    "chevron wrapper",
    "image 8",
    "overlay1",
    "overlay2",
    "outlines",
    "site map",
    "tasks",
    "help",
    "file",
    "edit",
    "view",
    "query",
    "quick links",
    "tools",
    "navigate",
    "ihelp",
    "search",
    "lead capture",
    "lead capture (new customer)",
    "siebel header",
    "tab title",
    "title",
    "search text box",
    "advanced options",
    "form applet",
    "tab",
    "page",
    "frame",
}

_env_patterns = os.environ.get("COMPARISON_RUNTIME_PATTERNS")
RUNTIME_PATTERNS = tuple(x.strip() for x in _env_patterns.split(";")) if _env_patterns else (
    r"^ui-id-",
    r"^s_\d+_\d+_\d+_\d+$",
    r"^srch_",
    r"^j_s_",
    r"^swe",
    r"^s_pdq$",
)


def normalize_text(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).strip().lower()
    text = text.replace("&", " and ")
    text = text.replace("_", " ")
    text = text.replace("\\", " ")
    text = re.sub(r"[^a-z0-9]+", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def parse_numeric(value: Any) -> float:
    if value is None:
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        match = re.findall(r"-?\d*\.?\d+", value)
        if match:
            return float(match[0])
    return 0.0


def canonical_label(raw: Any) -> str:
    return normalize_text(raw)


def is_runtime_noise(raw_label: str, width: Any, height: Any, raw_id: Any = None) -> bool:
    norm = canonical_label(raw_label)
    if not norm:
        return True
    if norm in LAYOUT_NOISE:
        return True
    if any(re.match(pattern, str(raw_id or ""), re.IGNORECASE) for pattern in RUNTIME_PATTERNS):
        return True
    if raw_id and any(re.match(pattern, str(raw_id), re.IGNORECASE) for pattern in RUNTIME_PATTERNS):
        return True
    if parse_numeric(width) <= 0 or parse_numeric(height) <= 0:
        return True
    return False


def flatten_figma_nodes(node: Any, results: List[Dict[str, Any]]) -> None:
    if isinstance(node, dict):
        if "element" in node or "text" in node or "label" in node:
            results.append(node)
        for value in node.values():
            flatten_figma_nodes(value, results)
    elif isinstance(node, list):
        for item in node:
            flatten_figma_nodes(item, results)


def figma_fact_candidates(figma_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    outcomes: List[Dict[str, Any]] = []
    for node in flatten_figma_nodes_raw(figma_data):
        label = node.get("element") or node.get("text") or node.get("label")
        if label is None:
            continue
        norm = canonical_label(label)
        if not norm:
            continue
        if is_runtime_noise(norm, node.get("width"), node.get("height"), node.get("id")):
            continue
        outcomes.append({
            "label": str(label).strip(),
            "normalized": norm,
            "type": "figma",
            "width": node.get("width"),
            "height": node.get("height"),
            "fontSize": node.get("typography", {}).get("fontSize") if isinstance(node.get("typography"), dict) else None,
            "color": (node.get("typography", {}).get("color") if isinstance(node.get("typography"), dict) else None) or node.get("color"),
            "raw": node,
        })
    return outcomes


def flatten_figma_nodes_raw(node: Any) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    def walk(item: Any):
        if isinstance(item, dict):
            results.append(item)
            for value in item.values():
                walk(value)
        elif isinstance(item, list):
            for child in item:
                walk(child)
    walk(node)
    return results


def siebel_fact_candidates(siebel_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    candidates: List[Dict[str, Any]] = []

    for control in siebel_data.get("controls", []) or []:
        label = control.get("label") or control.get("text") or control.get("value") or control.get("name")
        if not label:
            continue
        raw_label = str(label).strip()
        norm = canonical_label(raw_label)
        if not norm:
            continue
        if is_runtime_noise(norm, control.get("width"), control.get("height"), control.get("id")):
            continue
        candidates.append({
            "label": raw_label,
            "normalized": norm,
            "type": "siebel",
            "width": control.get("width"),
            "height": control.get("height"),
            "fontSize": control.get("fontSize"),
            "color": control.get("color"),
            "raw": control,
        })

    visible_text = siebel_data.get("visibleText", "") or ""
    for candidate in re.split(r"\n|\r|\s{2,}|\|", str(visible_text)):
        label = candidate.strip()
        if not label:
            continue
        norm = canonical_label(label)
        if norm and norm in {canonical_label(item) for item in ESSENTIAL_LABELS}:
            candidates.append({
                "label": label,
                "normalized": norm,
                "type": "siebel_text",
                "width": None,
                "height": None,
                "fontSize": None,
                "color": None,
                "raw": {"text": label},
            })
    return dedupe_by_normalized(candidates)


def dedupe_by_normalized(candidates: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen: Dict[str, Dict[str, Any]] = {}
    for item in candidates:
        key = item["normalized"]
        if key not in seen:
            seen[key] = item
    return list(seen.values())


def allowed_semantic(label: str) -> bool:
    norm = canonical_label(label)
    all_required = {canonical_label(item) for item in ESSENTIAL_LABELS}
    if norm in all_required:
        return True
    # allow direct page-heading values likely relevant in current page context
    if "enter new customer details" in norm or "sales calculator" in norm:
        return True
    return False


def normalize_inputs(figma_data: Dict[str, Any], siebel_data: Dict[str, Any]) -> Dict[str, List[Dict[str, Any]]]:
    figma = [item for item in figma_fact_candidates(figma_data) if allowed_semantic(item["label"])]
    siebel = [item for item in siebel_fact_candidates(siebel_data) if allowed_semantic(item["label"])]
    return {"figma": dedupe_by_normalized(figma), "siebel": dedupe_by_normalized(siebel)}


def compare_values(figma_item: Dict[str, Any], siebel_item: Dict[str, Any]) -> List[str]:
    mismatches: List[str] = []
    figma_w = parse_numeric(figma_item.get("width"))
    siebel_w = parse_numeric(siebel_item.get("width"))
    if figma_w and siebel_w and abs(figma_w - siebel_w) > 20:
        mismatches.append(f"width differs: Figma {figma_w}px vs Siebel {siebel_w}px")

    figma_h = parse_numeric(figma_item.get("height"))
    siebel_h = parse_numeric(siebel_item.get("height"))
    if figma_h and siebel_h and abs(figma_h - siebel_h) > 12:
        mismatches.append(f"height differs: Figma {figma_h}px vs Siebel {siebel_h}px")

    figma_font = parse_numeric(figma_item.get("fontSize"))
    siebel_font = parse_numeric(siebel_item.get("fontSize"))
    if figma_font and siebel_font and abs(figma_font - siebel_font) > 3:
        mismatches.append(f"font size differs: Figma {figma_font}px vs Siebel {siebel_font}px")

    figma_color = figma_item.get("color")
    siebel_color = siebel_item.get("color")
    if figma_color and siebel_color and normalize_text(figma_color) != normalize_text(siebel_color):
        mismatches.append(f"color differs: Figma {figma_color} vs Siebel {siebel_color}")
    return mismatches


def build_report(figma_path: Path, siebel_path: Path) -> Dict[str, Any]:
    figma_data = json.loads(figma_path.read_text(encoding="utf-8"))
    siebel_data = json.loads(siebel_path.read_text(encoding="utf-8"))
    normalized = normalize_inputs(figma_data, siebel_data)

    figma_map = {item["normalized"]: item for item in normalized["figma"]}
    siebel_map = {item["normalized"]: item for item in normalized["siebel"]}

    matched = []
    unmatched = []
    missing = []

    for required in [canonical_label(label) for label in ESSENTIAL_LABELS]:
        figma_item = figma_map.get(required)
        siebel_item = siebel_map.get(required)

        if figma_item and siebel_item:
            diff = compare_values(figma_item, siebel_item)
            if diff:
                unmatched.append({
                    "section": required,
                    "status": "unmatched",
                    "sourceValue": figma_item["label"],
                    "targetValue": siebel_item["label"],
                    "reason": "; ".join(diff),
                })
            else:
                matched.append({
                    "section": required,
                    "status": "matched",
                    "sourceValue": figma_item["label"],
                    "targetValue": siebel_item["label"],
                    "reason": "Normalized match after filtering runtime noise and comparing only essential UI attributes.",
                })
        elif figma_item:
            missing.append({
                "section": required,
                "status": "missing",
                "sourceValue": figma_item["label"],
                "targetValue": "Missing in Siebel capture",
                "reason": "Present in Figma design, but not found in the normalized Siebel runtime capture.",
            })
        elif siebel_item:
            unmatched.append({
                "section": required,
                "status": "unmatched",
                "sourceValue": "Missing in Figma reference tree",
                "targetValue": siebel_item["label"],
                "reason": "Detected in Siebel page capture but not found in the normalized Figma reference tree.",
            })
        else:
            missing.append({
                "section": required,
                "status": "missing",
                "sourceValue": "Not found in Figma",
                "targetValue": "Not found in Siebel",
                "reason": "Not present in either normalized snapshot for the required page checklist.",
            })

    report = {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "files": {"figma": str(figma_path), "siebel": str(siebel_path)},
        "summary": {
            "matchedCount": len(matched),
            "unmatchedCount": len(unmatched),
            "missingCount": len(missing),
        },
        "matched": matched,
        "unmatched": unmatched,
        "missing": missing,
    }
    return report


def build_markdown(report: Dict[str, Any]) -> str:
    lines = [
        "# Normalized Figma vs Siebel Comparison Report",
        "",
        f"- Figma: {report['files']['figma']}",
        f"- Siebel: {report['files']['siebel']}",
        f"- Generated: {report['generatedAt']}",
        "",
        "## Summary",
        f"- Matched: {report['summary']['matchedCount']}",
        f"- Unmatched: {report['summary']['unmatchedCount']}",
        f"- Missing: {report['summary']['missingCount']}",
        "",
        "## Detailed section comparison",
        "",
        "| Section | Status | Source (Figma) | Target (Siebel) | Reason |",
        "| --- | --- | --- | --- | --- |",
    ]
    for group in (report["matched"], report["unmatched"], report["missing"]):
        for item in group:
            lines.append(
                f"| {item['section']} | {item['status']} | {item['sourceValue']} | {item['targetValue']} | {item['reason']} |"
            )
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Normalize and compare Figma and Siebel UI JSON snapshots.")
    parser.add_argument("--figma", type=Path, required=True)
    parser.add_argument("--siebel", type=Path, required=True)
    parser.add_argument("--output-json", type=Path, required=True)
    parser.add_argument("--output-md", type=Path, required=True)
    args = parser.parse_args()

    report = build_report(args.figma, args.siebel)
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    args.output_md.write_text(build_markdown(report), encoding="utf-8")

    print(json.dumps(report["summary"], indent=2))


if __name__ == "__main__":
    main()
