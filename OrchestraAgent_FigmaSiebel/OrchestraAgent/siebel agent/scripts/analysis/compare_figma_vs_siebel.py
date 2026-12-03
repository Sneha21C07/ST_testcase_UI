import argparse
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Tuple

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_FIGMA_PATH = Path(os.environ.get("FIGMA_COMPARISON_SOURCE") or (ROOT / "output" / "sales-calculator-page-figma-full.json"))
DEFAULT_SIEBEL_PATH = Path(os.environ.get("SIEBEL_COMPARISON_SOURCE") or (ROOT / "output" / "sales-calculator-page.json"))
DEFAULT_OUTPUT_JSON = Path(os.environ.get("COMPARISON_OUTPUT_JSON") or (ROOT / "output" / "figma-vs-siebel-comparison-report.json"))
DEFAULT_OUTPUT_MD = Path(os.environ.get("COMPARISON_OUTPUT_MD") or (ROOT / "output" / "figma-vs-siebel-comparison-report.md"))


def normalize_text(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).strip().lower()
    text = text.replace("&", "and")
    text = text.replace("_", " ")
    text = re.sub(r"\s+", " ", text)
    return text


def normalize_color(value: Any) -> str:
    if value is None:
        return ""
    value = str(value).strip().lower()
    if not value:
        return ""
    if value.startswith("rgb"):
        numbers = re.findall(r"\d+\.?\d*", value)
        if len(numbers) >= 3:
            r, g, b = [int(float(x)) for x in numbers[:3]]
            return f"#{r:02x}{g:02x}{b:02x}"
    if value.startswith("#"):
        return value.lower()
    return value.lower()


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


def flatten_figma_nodes(node: Any, results: List[Dict[str, Any]]) -> None:
    if isinstance(node, dict):
        if any(key in node for key in ["element", "text", "typography", "background", "border", "layout"]):
            results.append(node)
        for value in node.values():
            flatten_figma_nodes(value, results)
    elif isinstance(node, list):
        for item in node:
            flatten_figma_nodes(item, results)


def collect_page_labels(node: Any, labels: set[str] | None = None) -> set[str]:
    if labels is None:
        labels = set()

    if isinstance(node, dict):
        for key in ("element", "text", "label", "name", "value"):
            value = node.get(key)
            if isinstance(value, str) and value.strip():
                labels.add(value.strip())
        for value in node.values():
            collect_page_labels(value, labels)
    elif isinstance(node, list):
        for item in node:
            collect_page_labels(item, labels)

    return labels


def collect_siebel_labels(siebel_data: Dict[str, Any]) -> set[str]:
    labels: set[str] = set()

    for control in siebel_data.get("controls", []):
        for key in ("label", "text", "name", "value", "id"):
            value = control.get(key)
            if isinstance(value, str) and value.strip():
                labels.add(value.strip())

    visible_text = siebel_data.get("visibleText", "")
    if isinstance(visible_text, str):
        for candidate in re.split(r"\n|\r|\s{2,}|\|", visible_text):
            item = candidate.strip()
            if item:
                labels.add(item)

    return labels


def find_figma_match(figma_nodes: List[Dict[str, Any]], label: str) -> Dict[str, Any] | None:
    target = normalize_text(label)
    for node in figma_nodes:
        values = []
        element = node.get("element")
        text = node.get("text")
        if element:
            values.append(element)
        if text:
            values.append(text)
        for value in values:
            if normalize_text(value) == target:
                return node
    return None


def find_siebel_control(siebel_controls: List[Dict[str, Any]], label: str) -> Dict[str, Any] | None:
    target = normalize_text(label)
    for control in siebel_controls:
        candidate_values = [
            control.get("label"),
            control.get("text"),
            control.get("name"),
            control.get("value"),
            control.get("id"),
        ]
        for val in candidate_values:
            if normalize_text(val) == target:
                return control
    return None


def find_siebel_section(siebel_data: Dict[str, Any], label: str) -> bool:
    text = siebel_data.get("visibleText", "")
    return normalize_text(label) in normalize_text(text)


def stringify_value(value: Any) -> str:
    if value is None:
        return "—"
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    text = str(value).strip()
    return text if text else "—"


def describe_node(node: Dict[str, Any] | None) -> str:
    if not node:
        return "—"

    parts: List[str] = []
    for key in ("element", "text", "label", "name", "value", "id"):
        value = node.get(key)
        if value not in (None, "", [], {}):
            parts.append(f"{key}={stringify_value(value)}")

    for key in ("width", "height", "fontSize", "fontWeight", "backgroundColor", "borderColor", "color"):
        value = node.get(key)
        if value not in (None, "", [], {}):
            parts.append(f"{key}={stringify_value(value)}")

    typography = node.get("typography")
    if isinstance(typography, dict):
        for key in ("fontSize", "fontWeight", "color"):
            value = typography.get(key)
            if value not in (None, "", [], {}):
                parts.append(f"typography.{key}={stringify_value(value)}")

    if not parts:
        return stringify_value(node)
    return "; ".join(parts)


def compare_style_values(figma_node: Dict[str, Any], siebel_control: Dict[str, Any]) -> List[str]:
    mismatches: List[str] = []

    figma_width = figma_node.get("width")
    siebel_width = siebel_control.get("width")
    if figma_width is not None and siebel_width is not None and abs(parse_numeric(figma_width) - parse_numeric(siebel_width)) > 25:
        mismatches.append(f"width: Figma {figma_width}px vs Siebel {siebel_width}px")

    figma_height = figma_node.get("height")
    siebel_height = siebel_control.get("height")
    if figma_height is not None and siebel_height is not None and abs(parse_numeric(figma_height) - parse_numeric(siebel_height)) > 12:
        mismatches.append(f"height: Figma {figma_height}px vs Siebel {siebel_height}px")

    figma_font = figma_node.get("typography", {}).get("fontSize")
    siebel_font = siebel_control.get("fontSize")
    if figma_font is not None and siebel_font is not None and abs(parse_numeric(figma_font) - parse_numeric(siebel_font)) > 3:
        mismatches.append(f"fontSize: Figma {figma_font}px vs Siebel {siebel_font}")

    figma_bg = figma_node.get("background")
    if figma_bg:
        figma_bg_color = figma_bg[0].get("color") if isinstance(figma_bg, list) and figma_bg else ""
        siebel_bg = siebel_control.get("backgroundColor")
        if figma_bg_color and siebel_bg and normalize_color(figma_bg_color) != normalize_color(siebel_bg):
            mismatches.append(f"backgroundColor: Figma {figma_bg_color} vs Siebel {siebel_bg}")

    figma_border = figma_node.get("border", {}).get("strokes") if isinstance(figma_node.get("border"), dict) else []
    if figma_border:
        figma_border_color = figma_border[0].get("color", "")
        siebel_border = siebel_control.get("borderColor")
        if siebel_border and normalize_color(figma_border_color) != normalize_color(siebel_border):
            mismatches.append(f"borderColor: Figma {figma_border_color} vs Siebel {siebel_border}")

    return mismatches


def build_report(figma_path: Path, siebel_path: Path) -> Dict[str, Any]:
    figma_data = json.loads(figma_path.read_text(encoding="utf-8"))
    siebel_data = json.loads(siebel_path.read_text(encoding="utf-8"))

    figma_nodes = []
    flatten_figma_nodes(figma_data, figma_nodes)

    figma_labels = collect_page_labels(figma_data)
    siebel_labels = collect_siebel_labels(siebel_data)
    page_labels = sorted(
        {label for label in figma_labels | siebel_labels if label and label.strip()},
        key=lambda label: normalize_text(label),
    )

    matched: List[Dict[str, Any]] = []
    unmatched: List[Dict[str, Any]] = []
    missing: List[Dict[str, Any]] = []

    for label in page_labels:
        figma_match = find_figma_match(figma_nodes, label)
        siebel_control = find_siebel_control(siebel_data.get("controls", []), label)
        visible_in_text = find_siebel_section(siebel_data, label)

        source_value = describe_node(figma_match) if figma_match else "Missing in Figma reference tree"
        target_value = describe_node(siebel_control) if siebel_control else ("Visible in page text" if visible_in_text else "Missing in Siebel capture")

        if figma_match and (siebel_control or visible_in_text):
            diff = compare_style_values(figma_match, siebel_control or {}) if siebel_control else []
            if diff:
                item = {
                    "section": label,
                    "figmaFile": str(figma_path),
                    "siebelFile": str(siebel_path),
                    "status": "unmatched",
                    "sourceValue": source_value,
                    "targetValue": target_value,
                    "reason": "; ".join(diff),
                    "details": diff,
                }
                unmatched.append(item)
            else:
                item = {
                    "section": label,
                    "figmaFile": str(figma_path),
                    "siebelFile": str(siebel_path),
                    "status": "matched",
                    "sourceValue": source_value,
                    "targetValue": target_value,
                    "reason": "Matched by label name and no material style differences were detected.",
                    "details": [
                        f"Found in Figma and live Siebel capture: {label}",
                        f"Figma node: {figma_match.get('element') or figma_match.get('text') or label}",
                    ],
                }
                matched.append(item)
        elif figma_match and not (siebel_control or visible_in_text):
            item = {
                "section": label,
                "figmaFile": str(figma_path),
                "siebelFile": str(siebel_path),
                "status": "missing",
                "sourceValue": source_value,
                "targetValue": target_value,
                "reason": "Present in Figma structure but not found in captured Siebel page data.",
                "details": ["Present in Figma structure but not found in captured Siebel page data."],
            }
            missing.append(item)
        elif not figma_match and (siebel_control or visible_in_text):
            item = {
                "section": label,
                "figmaFile": str(figma_path),
                "siebelFile": str(siebel_path),
                "status": "unmatched",
                "sourceValue": source_value,
                "targetValue": target_value,
                "reason": "Detected in Siebel UI but not found in Figma reference tree.",
                "details": ["Detected in Siebel UI but not found in Figma reference tree."],
            }
            unmatched.append(item)
        else:
            item = {
                "section": label,
                "figmaFile": str(figma_path),
                "siebelFile": str(siebel_path),
                "status": "missing",
                "sourceValue": source_value,
                "targetValue": target_value,
                "reason": "Not found in either Figma or runtime page capture.",
                "details": ["Not found in either Figma or runtime page capture."],
            }
            missing.append(item)

    all_sections = {
        "matched": matched,
        "unmatched": unmatched,
        "missing": missing,
    }
    summary = {
        "matchedCount": len(matched),
        "unmatchedCount": len(unmatched),
        "missingCount": len(missing),
    }

    return {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "files": {
            "figma": str(figma_path),
            "siebel": str(siebel_path),
        },
        "summary": summary,
        "matched": all_sections["matched"],
        "unmatched": all_sections["unmatched"],
        "missing": all_sections["missing"],
    }


def escape_table_cell(value: Any) -> str:
    result = stringify_value(value).replace("|", "\\|")
    return result.replace("\n", "<br>")


def build_markdown(report: Dict[str, Any]) -> str:
    lines: List[str] = []
    lines.append("# Figma vs Siebel Comparison Report")
    lines.append("")
    lines.append(f"- Figma: {report['files']['figma']}")
    lines.append(f"- Siebel: {report['files']['siebel']}")
    lines.append(f"- Generated: {report['generatedAt']}")
    lines.append("")
    lines.append("## Summary")
    lines.append(f"- Matched: {report['summary']['matchedCount']}")
    lines.append(f"- Unmatched: {report['summary']['unmatchedCount']}")
    lines.append(f"- Missing: {report['summary']['missingCount']}")
    lines.append("")

    rows: List[Dict[str, Any]] = []
    for group in (report['matched'], report['unmatched'], report['missing']):
        rows.extend(group)

    lines.append("## Detailed section comparison")
    lines.append("")
    lines.append("| Section | Status | Source (Figma) | Target (Siebel) | Reason |")
    lines.append("| --- | --- | --- | --- | --- |")
    if not rows:
        lines.append("| - | - | - | - | No rows available |")
    else:
        for item in rows:
            lines.append(
                f"| {escape_table_cell(item['section'])} | {escape_table_cell(item['status'])} | "
                f"{escape_table_cell(item.get('sourceValue', '—'))} | "
                f"{escape_table_cell(item.get('targetValue', '—'))} | "
                f"{escape_table_cell(item.get('reason', '—'))} |"
            )
    lines.append("")

    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Compare Figma and Siebel JSON UI snapshots.")
    parser.add_argument("--figma", type=Path, default=DEFAULT_FIGMA_PATH)
    parser.add_argument("--siebel", type=Path, default=DEFAULT_SIEBEL_PATH)
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--output-md", type=Path, default=DEFAULT_OUTPUT_MD)
    args = parser.parse_args()

    report = build_report(args.figma, args.siebel)
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    args.output_md.write_text(build_markdown(report), encoding="utf-8")

    print(f"Report JSON: {args.output_json}")
    print(f"Report Markdown: {args.output_md}")
    print(json.dumps(report['summary'], indent=2))


if __name__ == "__main__":
    main()
