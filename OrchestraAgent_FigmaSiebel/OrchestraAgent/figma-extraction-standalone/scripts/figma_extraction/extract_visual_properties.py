import argparse
import json
import re
from pathlib import Path

from extract_ticket_figma_properties import (
    ENV_PATH,
    extract_code_relevant_properties,
    extract_url_info,
    fetch_root_document,
    load_env_file,
)


ELEMENT_TYPES = {"FRAME", "INSTANCE", "COMPONENT", "TEXT", "RECTANGLE", "GROUP", "SECTION"}


def visual_elements(node):
    if node.get("visible", True) is False:
        return []
    children = [element for child in node.get("children", []) for element in visual_elements(child)]
    if node.get("type") not in ELEMENT_TYPES:
        return children

    properties = extract_code_relevant_properties(node)
    element = {"element": node.get("name", "")}
    element.update(properties.get("size", {}))
    for source, target in (
        ("layoutFlow", "layout"),
        ("padding", "padding"),
        ("spacing", "spacing"),
        ("cornerRadius", "cornerRadius"),
        ("cornerRadii", "cornerRadii"),
        ("effects", "effects"),
        ("strokes", "border"),
    ):
        if source in properties:
            value = properties[source]
            element[target] = {key: item for key, item in value.items() if item is not None} if isinstance(value, dict) else value
    if "opacity" in node:
        element["opacity"] = node["opacity"]
    if node.get("type") == "TEXT":
        text = properties.get("text", {})
        element["text"] = text.get("characters", "")
        element["typography"] = {
            key: value for key, value in text.items()
            if key != "characters" and value is not None
        }
        for key in ("textAlignHorizontal", "textAlignVertical"):
            if key in node.get("style", {}):
                element["typography"][key] = node["style"][key]
    elif "fills" in properties:
        element["background"] = properties["fills"]
    if children:
        element["elements"] = children
    return [element]


def walk_elements(element):
    yield element
    for child in element.get("elements", []):
        yield from walk_elements(child)


def main():
    parser = argparse.ArgumentParser(description="Fetch one Figma page's visible visual properties without node metadata.")
    parser.add_argument("--figma-url", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--expect-text", action="append", default=[])
    parser.add_argument("--exclude-navigation", action="store_true", default=True,
                        help="Exclude global navigation chrome (e.g. headers, menubars, tabs) and focus on form content.")
    parser.add_argument("--include-navigation", dest="exclude_navigation", action="store_false",
                        help="Include global navigation chrome in extraction.")
    parser.add_argument("--nav-pattern", default=None,
                        help="Regex pattern to exclude navigation chrome elements (defaults to FIGMA_NAV_EXCLUDE_PATTERN in env)")
    args = parser.parse_args()
    file_key, node_id = extract_url_info(args.figma_url)
    if not node_id or "," in node_id:
        parser.error("Provide a Figma URL for exactly one page frame.")

    env = load_env_file(ENV_PATH)
    document, _ = fetch_root_document(file_key, node_id, env)
    page = visual_elements(document)[0]
    nav_pattern = args.nav_pattern or env.get("FIGMA_NAV_EXCLUDE_PATTERN") or r"\b(header|menubar|menu.?bar|global.?nav|navigation.?bar)\b"
    if args.exclude_navigation and "elements" in page:
        filtered_elements = [
            child for child in page["elements"]
            if not re.search(nav_pattern, child.get("element", ""), re.IGNORECASE)
        ]
        if filtered_elements:
            page["elements"] = filtered_elements

    result = {"page": document["name"], "units": "px", "elements": [page]}
    elements = list(walk_elements(page))
    text = "\n".join(element.get("text", "") for element in elements)
    for expected in args.expect_text:
        if expected.casefold() not in text.casefold():
            raise RuntimeError(f"Expected page text was not returned: {expected}")
    if not page.get("width") or not page.get("height"):
        raise RuntimeError("Figma did not return page dimensions.")
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    saved = json.loads(output.read_text(encoding="utf-8"))
    if saved != result:
        raise RuntimeError("Saved visual properties failed JSON validation.")
    print(json.dumps({
        "output": str(output),
        "page": saved["page"],
        "visibleElements": len(elements),
        "verifiedText": args.expect_text,
        "dimensions": {key: page[key] for key in ("width", "height")},
    }, indent=2))


if __name__ == "__main__":
    main()