import argparse
import base64
import json
import os
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

import requests


ROOT = Path(__file__).resolve().parents[2]
ENV_PATH = ROOT / ".env"
OUT_DIR = ROOT / "figma_outputs"
JIRA_FIELDS = "summary,description,attachment,comment,issuelinks,issuetype"
FIGMA_BASE_URL = "https://api.figma.com"
MAX_DEPTH = 100
MAX_BATCH_IDS = 50
FIGMA_URL_PATTERN = re.compile(r"https://www\.figma\.com/[^\s\"'<>]+")
ACCEPTANCE_HEADING_PATTERN = re.compile(r"^\s*(acceptance criteria|acceptance criterion|acceptance criterias|ac)\s*:?\s*$", re.IGNORECASE)
SECTION_HEADING_PATTERN = re.compile(r"^[A-Z][A-Za-z0-9 /()_-]{2,60}:\s*$")
FIGMA_CONTEXT_PRIORITY = {
    "description": 40,
    "attachment": 25,
    "comment": 15,
    "issuelinks": 5,
}


def load_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = dict(os.environ)
    candidates = [path]
    if hasattr(path, "resolve"):
        candidates.extend([path.resolve().parents[1] / ".env", path.resolve().parents[2] / ".env"])
    for candidate in candidates:
        if candidate and candidate.exists():
            for raw_line in candidate.read_text(encoding="utf-8").splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def jira_headers(env: dict[str, str]) -> dict[str, str]:
    email = env.get("JIRA_EMAIL", "").strip()
    token = env.get("JIRA_API_TOKEN", "").strip()
    auth = base64.b64encode(f"{email}:{token}".encode("utf-8")).decode("ascii")
    return {
        "Accept": "application/json",
        "Authorization": f"Basic {auth}",
        "User-Agent": "extract-ticket-figma-properties/1.0",
    }


def figma_headers(env: dict[str, str]) -> dict[str, str]:
    token = env.get("FIGMA_API_TOKEN", "").strip()
    return {
        "Accept": "application/json",
        "X-Figma-Token": token,
        "User-Agent": "extract-ticket-figma-properties/1.0",
    }


def jira_get_issue(issue_key: str, env: dict[str, str]) -> dict[str, Any]:
    base_url = env.get("JIRA_BASE_URL", "").strip().rstrip("/")
    if not base_url:
        raise RuntimeError("JIRA_BASE_URL is missing from .env")

    response = requests.get(
        f"{base_url}/rest/api/3/issue/{issue_key}",
        params={"fields": JIRA_FIELDS},
        headers=jira_headers(env),
        timeout=30,
    )
    if not response.ok:
        message = response.text[:400]
        raise RuntimeError(f"Jira issue fetch failed with HTTP {response.status_code}: {message}")
    return response.json()


def _walk_strings(value: Any):
    if isinstance(value, str):
        yield value
        return
    if isinstance(value, dict):
        for nested in value.values():
            yield from _walk_strings(nested)
        return
    if isinstance(value, list):
        for nested in value:
            yield from _walk_strings(nested)


def _walk_strings_with_paths(value: Any, path: str = "root"):
    if isinstance(value, str):
        yield path, value
        return
    if isinstance(value, dict):
        for key, nested in value.items():
            yield from _walk_strings_with_paths(nested, f"{path}.{key}")
        return
    if isinstance(value, list):
        for index, nested in enumerate(value):
            yield from _walk_strings_with_paths(nested, f"{path}[{index}]")


def extract_figma_urls(issue_payload: dict[str, Any]) -> list[str]:
    urls: set[str] = set()
    for text in _walk_strings(issue_payload):
        for match in FIGMA_URL_PATTERN.findall(text):
            urls.add(match.rstrip(").,]"))
    return sorted(urls)


def _jira_rich_text_to_plain_text(value: Any) -> str:
    parts: list[str] = []

    def append_node(node: Any) -> None:
        if isinstance(node, str):
            parts.append(node)
            return
        if isinstance(node, list):
            for item in node:
                append_node(item)
            return
        if not isinstance(node, dict):
            return

        node_type = node.get("type")
        if node_type == "text":
            parts.append(node.get("text", ""))
            return
        if node_type == "hardBreak":
            parts.append("\n")
            return
        if node_type == "listItem":
            parts.append("- ")

        for child in node.get("content") or []:
            append_node(child)

        if node_type in {"paragraph", "heading", "listItem", "blockquote", "codeBlock"}:
            parts.append("\n")
        elif node_type in {"bulletList", "orderedList", "panel", "table", "doc"}:
            parts.append("\n")

    append_node(value)
    text = "".join(parts)
    text = text.replace("\u00a0", " ")
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]+\n", "\n", text)
    return text.strip()


def _normalize_text_block(value: Any) -> str:
    if isinstance(value, str):
        return value.strip()
    return _jira_rich_text_to_plain_text(value)


def _parse_acceptance_lines(text: str) -> list[str]:
    lines = [line.strip() for line in text.splitlines()]
    criteria: list[str] = []
    for line in lines:
        if not line:
            continue
        if "figma.com/" in line.lower():
            continue
        cleaned = re.sub(r"^(?:[-*•]+|\d+[.)])\s*", "", line).strip()
        if cleaned:
            criteria.append(cleaned)
    return criteria


def extract_acceptance_criteria(issue_payload: dict[str, Any]) -> list[str]:
    fields = issue_payload.get("fields") or {}
    blocks: list[str] = []
    for source in [fields.get("description"), (fields.get("comment") or {}).get("comments", [])]:
        text = _normalize_text_block(source)
        if text:
            blocks.append(text)

    criteria: list[str] = []
    for block in blocks:
        capture = False
        buffer: list[str] = []
        for raw_line in block.splitlines():
            line = raw_line.strip()
            if not line:
                if capture and buffer:
                    buffer.append("")
                continue
            if ACCEPTANCE_HEADING_PATTERN.match(line):
                capture = True
                buffer = []
                continue
            if capture and SECTION_HEADING_PATTERN.match(line) and not ACCEPTANCE_HEADING_PATTERN.match(line):
                break
            if capture:
                buffer.append(line)

        if capture and buffer:
            criteria.extend(_parse_acceptance_lines("\n".join(buffer)))

    seen: set[str] = set()
    result: list[str] = []
    for item in criteria:
        normalized = re.sub(r"\s+", " ", item).strip()
        key = normalized.casefold()
        if normalized and key not in seen:
            seen.add(key)
            result.append(normalized)
    return result


def extract_issue_summary(issue_payload: dict[str, Any]) -> str:
    return str(((issue_payload.get("fields") or {}).get("summary") or "")).strip()


def extract_issue_type(issue_payload: dict[str, Any]) -> str:
    issue_type = ((issue_payload.get("fields") or {}).get("issuetype") or {}).get("name")
    return str(issue_type or "").strip()


def rank_figma_url_candidates(issue_payload: dict[str, Any]) -> list[dict[str, Any]]:
    by_url: dict[str, dict[str, Any]] = {}
    for path, text in _walk_strings_with_paths(issue_payload):
        for match in FIGMA_URL_PATTERN.findall(text):
            url = match.rstrip(").,]")
            file_key, node_id = extract_url_info(url)
            has_node_id = bool(node_id)
            context_score = 0
            for context, weight in FIGMA_CONTEXT_PRIORITY.items():
                if context in path:
                    context_score = max(context_score, weight)
            score = context_score + (50 if has_node_id else 0)
            candidate = by_url.get(url)
            if candidate is None or score > candidate["score"]:
                by_url[url] = {
                    "url": url,
                    "fileKey": file_key,
                    "nodeId": node_id,
                    "hasNodeId": has_node_id,
                    "sourcePath": path,
                    "score": score,
                }

    return sorted(
        by_url.values(),
        key=lambda item: (-item["score"], item["sourcePath"], item["url"]),
    )


def select_figma_url(issue_payload: dict[str, Any], explicit_url: str | None = None) -> tuple[str | None, list[dict[str, Any]], str | None]:
    if explicit_url:
        file_key, node_id = extract_url_info(explicit_url)
        candidate = {
            "url": explicit_url,
            "fileKey": file_key,
            "nodeId": node_id,
            "hasNodeId": bool(node_id),
            "sourcePath": "cli.figma-url",
            "score": 999,
        }
        return explicit_url, [candidate], "Explicit --figma-url override"

    candidates = rank_figma_url_candidates(issue_payload)
    if not candidates:
        return None, [], None

    selected = candidates[0]
    reason = "Selected highest-ranked Figma URL"
    if selected["hasNodeId"]:
        reason += " with node-id"
    if selected["sourcePath"]:
        reason += f" from {selected['sourcePath']}"
    return selected["url"], candidates, reason


def build_ticket_context(issue_payload: dict[str, Any], figma_candidates: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "summary": extract_issue_summary(issue_payload),
        "issueType": extract_issue_type(issue_payload),
        "acceptanceCriteria": extract_acceptance_criteria(issue_payload),
        "figmaCandidates": figma_candidates,
    }


def normalize_node_ids(node_id_value: str | None) -> str | None:
    if not node_id_value:
        return None
    parts = re.split(r"[;,]", str(node_id_value).strip())
    normalized = []
    for part in parts:
        item = re.sub(r"(?<=\d)-(?=\d)", ":", part.strip())
        if item:
            normalized.append(item)
    return ",".join(normalized) if normalized else None


def extract_url_info(url_or_key: str) -> tuple[str, str | None]:
    value = (url_or_key or "").strip()
    if not value:
        raise ValueError("Missing Figma URL or file key")

    parsed = urlparse(value)
    if parsed.scheme in ("http", "https") and parsed.netloc:
        match = re.search(r"/(?:file|design|proto)/([A-Za-z0-9]+)", parsed.path)
        if not match:
            raise ValueError(f"Could not extract Figma file key from URL: {value}")

        query = parse_qs(parsed.query)
        node_id = query.get("node-id", [None])[0]
        if not node_id and parsed.fragment:
            fragment = parse_qs(parsed.fragment)
            node_id = fragment.get("node-id", [None])[0]
        return match.group(1), normalize_node_ids(node_id)

    if re.fullmatch(r"[A-Za-z0-9]+", value):
        return value, None
    raise ValueError(f"Input does not look like a valid Figma URL or file key: {value}")


def figma_request(path: str, env: dict[str, str], params: dict[str, Any] | None = None) -> dict[str, Any]:
    if not env.get("FIGMA_API_TOKEN", "").strip():
        raise RuntimeError("FIGMA_API_TOKEN is missing from .env")

    response = requests.get(
        f"{FIGMA_BASE_URL}{path}",
        params=params or {},
        headers=figma_headers(env),
        timeout=60,
    )
    if not response.ok:
        raise RuntimeError(f"Figma request failed with HTTP {response.status_code}: {response.text[:400]}")
    return response.json()


def fetch_root_document(file_key: str, root_node_id: str | None, env: dict[str, str]) -> tuple[dict[str, Any], str | None]:
    if root_node_id:
        payload = figma_request(
            f"/v1/files/{file_key}/nodes",
            env,
            {"ids": root_node_id, "depth": MAX_DEPTH},
        )
        entry = (payload.get("nodes") or {}).get(root_node_id) or {}
        document = entry.get("document") or {}
        if not document:
            raise RuntimeError(f"Figma node {root_node_id} was not returned for file {file_key}")
        return document, root_node_id

    payload = figma_request(f"/v1/files/{file_key}", env, {"depth": MAX_DEPTH})
    document = payload.get("document") or {}
    if not document:
        raise RuntimeError(f"Figma file {file_key} did not return a document tree")
    return document, None


def collect_node_ids(node: dict[str, Any], out: set[str]) -> None:
    node_id = node.get("id")
    if node_id:
        out.add(node_id)
    for child in node.get("children") or []:
        collect_node_ids(child, out)


def fetch_nodes_in_batches(file_key: str, node_ids: list[str], env: dict[str, str]) -> dict[str, dict[str, Any]]:
    nodes_map: dict[str, dict[str, Any]] = {}
    for start in range(0, len(node_ids), MAX_BATCH_IDS):
        batch = node_ids[start:start + MAX_BATCH_IDS]
        payload = figma_request(
            f"/v1/files/{file_key}/nodes",
            env,
            {"ids": ",".join(batch), "depth": 1},
        )
        for node_id, entry in (payload.get("nodes") or {}).items():
            if isinstance(entry, dict) and entry.get("document"):
                nodes_map[node_id] = entry["document"]
    return nodes_map


def rgba_to_hex(color: dict[str, Any] | None, include_alpha: bool = False) -> str | None:
    if not color:
        return None
    red = int(round((color.get("r", 0) or 0) * 255))
    green = int(round((color.get("g", 0) or 0) * 255))
    blue = int(round((color.get("b", 0) or 0) * 255))
    alpha = color.get("a", 1)
    if include_alpha and alpha is not None and alpha < 1:
        alpha_value = int(round(alpha * 255))
        return f"#{red:02X}{green:02X}{blue:02X}{alpha_value:02X}"
    return f"#{red:02X}{green:02X}{blue:02X}"


def parse_fills(fills: list[dict[str, Any]]) -> list[dict[str, Any]]:
    parsed: list[dict[str, Any]] = []
    for fill in fills:
        if fill.get("visible", True) is False:
            continue
        item = {"type": fill.get("type")}
        if fill.get("type") == "SOLID":
            color = rgba_to_hex(fill.get("color"), include_alpha=True)
            if color:
                item["color"] = color
        elif fill.get("type") in {"GRADIENT_LINEAR", "GRADIENT_RADIAL", "GRADIENT_ANGULAR", "GRADIENT_DIAMOND"}:
            item["stops"] = [
                {
                    "position": stop.get("position"),
                    "color": rgba_to_hex(stop.get("color"), include_alpha=True),
                }
                for stop in (fill.get("gradientStops") or [])
            ]
        elif fill.get("type") == "IMAGE":
            item["scaleMode"] = fill.get("scaleMode")
        parsed.append(item)
    return parsed


def parse_strokes(strokes: list[dict[str, Any]], stroke_weight: float | None) -> dict[str, Any] | None:
    parsed = parse_fills(strokes)
    if not parsed:
        return None
    return {
        "weight": stroke_weight,
        "strokes": parsed,
    }


def parse_effects(effects: list[dict[str, Any]]) -> list[dict[str, Any]]:
    parsed: list[dict[str, Any]] = []
    for effect in effects:
        if effect.get("visible", True) is False:
            continue
        item: dict[str, Any] = {"type": effect.get("type")}
        color = rgba_to_hex(effect.get("color"), include_alpha=True)
        if color:
            item["color"] = color
        if effect.get("radius") is not None:
            item["radius"] = effect.get("radius")
        if effect.get("spread") is not None:
            item["spread"] = effect.get("spread")
        offset = effect.get("offset") or {}
        if offset:
            item["offset"] = {"x": offset.get("x", 0), "y": offset.get("y", 0)}
        parsed.append(item)
    return parsed


def parse_text(node: dict[str, Any]) -> dict[str, Any] | None:
    if node.get("type") != "TEXT":
        return None

    style = node.get("style") or {}
    text_data = {
        "characters": node.get("characters", ""),
        "fontFamily": style.get("fontFamily"),
        "fontPostScriptName": style.get("fontPostScriptName"),
        "fontSize": style.get("fontSize"),
        "fontWeight": style.get("fontWeight"),
        "lineHeightPx": style.get("lineHeightPx"),
        "lineHeightPercent": style.get("lineHeightPercent"),
        "lineHeightUnit": style.get("lineHeightUnit"),
        "letterSpacing": style.get("letterSpacing"),
        "textCase": style.get("textCase"),
        "textDecoration": style.get("textDecoration"),
    }
    fills = parse_fills(node.get("fills") or [])
    if fills:
        text_data["color"] = fills[0].get("color")
    return text_data


def parse_variant_name(name: str | None) -> dict[str, str] | None:
    if not name or "=" not in name:
        return None
    pairs: dict[str, str] = {}
    for part in name.split(","):
        if "=" not in part:
            continue
        key, value = part.split("=", 1)
        pairs[key.strip()] = value.strip()
    return pairs or None


def parse_variable_modes(node: dict[str, Any]) -> dict[str, Any] | None:
    data: dict[str, Any] = {}
    for key in ("boundVariables", "explicitVariableModes", "resolvedVariableModes"):
        value = node.get(key)
        if value:
            data[key] = value
    return data or None


def extract_code_relevant_properties(node: dict[str, Any]) -> dict[str, Any]:
    absolute = node.get("absoluteBoundingBox") or node.get("absoluteRenderBounds") or {}
    result: dict[str, Any] = {
        "id": node.get("id"),
        "name": node.get("name"),
        "type": node.get("type"),
        "visible": node.get("visible", True),
    }

    if absolute:
        result["size"] = {
            "width": absolute.get("width"),
            "height": absolute.get("height"),
        }

    if node.get("layoutMode") or node.get("layoutWrap"):
        result["layoutFlow"] = {
            "mode": node.get("layoutMode"),
            "wrap": node.get("layoutWrap"),
            "primaryAxisAlign": node.get("primaryAxisAlignItems"),
            "counterAxisAlign": node.get("counterAxisAlignItems"),
            "primaryAxisSizingMode": node.get("primaryAxisSizingMode"),
            "counterAxisSizingMode": node.get("counterAxisSizingMode"),
        }

    sizing = {
        "horizontal": node.get("layoutSizingHorizontal"),
        "vertical": node.get("layoutSizingVertical"),
        "minWidth": node.get("minWidth"),
        "minHeight": node.get("minHeight"),
        "maxWidth": node.get("maxWidth"),
        "maxHeight": node.get("maxHeight"),
    }
    if any(value is not None for value in sizing.values()):
        result["sizing"] = sizing

    padding = {
        "top": node.get("paddingTop"),
        "right": node.get("paddingRight"),
        "bottom": node.get("paddingBottom"),
        "left": node.get("paddingLeft"),
    }
    if any(value is not None for value in padding.values()):
        result["padding"] = padding

    spacing = {
        "itemSpacing": node.get("itemSpacing"),
        "counterAxisSpacing": node.get("counterAxisSpacing"),
    }
    if any(value is not None for value in spacing.values()):
        result["spacing"] = spacing

    if node.get("cornerRadius") is not None:
        result["cornerRadius"] = node.get("cornerRadius")
    elif node.get("rectangleCornerRadii"):
        result["cornerRadii"] = node.get("rectangleCornerRadii")

    fills = parse_fills(node.get("fills") or [])
    if fills:
        result["fills"] = fills

    strokes = parse_strokes(node.get("strokes") or [], node.get("strokeWeight"))
    if strokes:
        result["strokes"] = strokes

    effects = parse_effects(node.get("effects") or [])
    if effects:
        result["effects"] = effects

    text = parse_text(node)
    if text:
        result["text"] = text

    variant_name = parse_variant_name(node.get("name"))
    if variant_name:
        result["variantName"] = variant_name

    component_definitions = node.get("componentPropertyDefinitions") or {}
    if component_definitions:
        result["componentPropertyDefinitions"] = component_definitions

    component_properties = node.get("componentProperties") or {}
    if component_properties:
        result["componentProperties"] = component_properties

    variable_modes = parse_variable_modes(node)
    if variable_modes:
        result["variableModes"] = variable_modes

    return result


def build_output_name(source_label: str, file_key: str, node_id: str | None) -> Path:
    safe_source = re.sub(r"[^A-Za-z0-9_-]+", "_", source_label).strip("_") or file_key
    safe_node = (node_id or "file").replace(":", "_")
    return OUT_DIR / f"{safe_source}_{file_key}_{safe_node}_code_properties.json"


def build_extraction_result(ticket: str | None, figma_url: str | None, env: dict[str, str]) -> dict[str, Any]:
    issue_payload = None
    figma_urls: list[str] = []
    figma_candidates: list[dict[str, Any]] = []
    selection_reason: str | None = None
    ticket_context: dict[str, Any] = {}

    if ticket:
        issue_payload = jira_get_issue(ticket, env)
        figma_urls = extract_figma_urls(issue_payload)
        selected_url, figma_candidates, selection_reason = select_figma_url(issue_payload, figma_url)
        ticket_context = build_ticket_context(issue_payload, figma_candidates)
        if not selected_url:
            raise RuntimeError(f"No Figma URL found in Jira ticket {ticket}")
        figma_target = selected_url
    else:
        figma_target = figma_url

    if not figma_target:
        raise RuntimeError("No Figma target URL available")

    file_key, root_node_id = extract_url_info(figma_target)
    root_document, effective_root_node_id = fetch_root_document(file_key, root_node_id, env)

    node_ids: set[str] = set()
    collect_node_ids(root_document, node_ids)
    sorted_node_ids = sorted(node_ids)
    nodes_map = fetch_nodes_in_batches(file_key, sorted_node_ids, env)

    extracted_nodes = [
        extract_code_relevant_properties(nodes_map[node_id])
        for node_id in sorted_node_ids
        if node_id in nodes_map
    ]

    result = {
        "jiraTicket": ticket,
        "figmaUrl": figma_target,
        "allFigmaUrlsInTicket": figma_urls,
        "figmaUrlCandidates": figma_candidates,
        "figmaSelectionReason": selection_reason,
        "fileKey": file_key,
        "rootNodeId": effective_root_node_id,
        "rootNodeName": root_document.get("name"),
        "requestedNodeCount": len(sorted_node_ids),
        "extractedNodeCount": len(extracted_nodes),
        "nodeIds": sorted_node_ids,
        "nodes": extracted_nodes,
        "ticketContext": ticket_context,
    }
    if issue_payload:
        result["jiraSummary"] = extract_issue_summary(issue_payload)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch Jira-linked Figma node properties relevant for code generation.")
    parser.add_argument("--ticket", help="Jira ticket key, for example IPDGEN-21681")
    parser.add_argument("--figma-url", help="Figma URL or file key. Overrides Jira extraction when provided.")
    parser.add_argument("--output", help="Optional output path for the extracted JSON payload.")
    args = parser.parse_args()

    if not args.ticket and not args.figma_url:
        parser.error("Provide either --ticket or --figma-url")

    env = load_env_file(ENV_PATH)
    result = build_extraction_result(args.ticket, args.figma_url, env)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    source_label = args.ticket or "figma"
    out_path = Path(args.output) if args.output else build_output_name(source_label, result["fileKey"], result["rootNodeId"])
    out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")

    print(json.dumps({
        "ticket": args.ticket,
        "figmaUrl": result["figmaUrl"],
        "figmaSelectionReason": result["figmaSelectionReason"],
        "fileKey": result["fileKey"],
        "rootNodeId": result["rootNodeId"],
        "requestedNodeCount": result["requestedNodeCount"],
        "extractedNodeCount": result["extractedNodeCount"],
        "output": str(out_path),
    }, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1)