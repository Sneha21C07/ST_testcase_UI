import argparse
import json

from extract_ticket_figma_properties import (
    ENV_PATH,
    OUT_DIR,
    build_extraction_result,
    figma_request,
    load_env_file,
)


def walk_nodes(node):
    yield node
    for child in node.get("children", []):
        yield from walk_nodes(child)


def main():
    parser = argparse.ArgumentParser(description="Extract separate sales calculator design pages.")
    parser.add_argument("--discover", action="store_true", help="List immediate children of a design section.")
    parser.add_argument("--file-key", default=None, help="Figma design file key (defaults to FIGMA_FILE_KEY in env)")
    parser.add_argument("--section-id", default=None, help="Figma design section ID (defaults to FIGMA_SECTION_ID in env)")
    args = parser.parse_args()
    env = load_env_file(ENV_PATH)
    file_key = (args.file_key or env.get("FIGMA_FILE_KEY") or "").strip()
    section_id = (args.section_id or env.get("FIGMA_SECTION_ID") or "").strip()
    if not file_key:
        raise RuntimeError("Missing Figma file key: set FIGMA_FILE_KEY in .env or pass --file-key")
    if not section_id:
        raise RuntimeError("Missing Figma section ID: set FIGMA_SECTION_ID in .env or pass --section-id")

    metadata = figma_request(
        f"/v1/files/{file_key}/nodes", env,
        {"ids": section_id, "depth": 1 if args.discover else 2}
    )
    roots = list(walk_nodes(metadata["nodes"][section_id]["document"]))
    if args.discover:
        print(json.dumps([
            {key: node.get(key) for key in ("id", "name", "type")}
            for node in roots
        ], indent=2), flush=True)
        return
    candidates = [
        node for node in roots
        if node.get("type") == "FRAME"
        and "fixed" in node.get("name", "").lower()
        and "plans" in node.get("name", "").lower()
        and "devices" in node.get("name", "").lower()
    ]
    matches = [
        node for node in candidates
        if node["name"].strip().lower() == "fixed - fixed plans & devices"
    ]
    if len(matches) != 1:
        raise RuntimeError(
            "Expected one Fixed - Fixed plans & devices frame: "
            + json.dumps([{key: node.get(key) for key in ("id", "name")} for node in candidates])
        )

    pages = [
        ("login-page-lead-capture-new-customer.json", "4165:449436", ["First name", "Last name"]),
        ("address-page-coverage-check.json", "4770:504716", ["Address lookup", "Next"]),
        ("address-page-coverage-results.json", "4770:504976", ["Results for"]),
        ("add-new-service-page-fixed-plans-and-devices.json", matches[0]["id"], ["Add new service", "Modems"]),
    ]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for filename, node_id, expected_labels in pages:
        url = f"https://www.figma.com/design/{file_key}/?node-id={node_id.replace(':', '-')}"
        print(f"Fetching {filename} from {node_id}", flush=True)
        result = build_extraction_result(None, url, env)
        if result["requestedNodeCount"] != result["extractedNodeCount"]:
            raise RuntimeError(f"Incomplete extraction for {filename}")
        text = "\n".join(node.get("text", {}).get("characters", "") for node in result["nodes"])
        missing = [label for label in expected_labels if label.casefold() not in text.casefold()]
        if missing:
            raise RuntimeError(f"Unexpected screen content for {filename}: missing {missing}")
        output = OUT_DIR / filename
        output.write_text(json.dumps(result, indent=2), encoding="utf-8")
        saved = json.loads(output.read_text(encoding="utf-8"))
        if saved["rootNodeId"] != node_id or len(saved["nodes"]) != saved["extractedNodeCount"]:
            raise RuntimeError(f"Output validation failed for {filename}")
        print(json.dumps({
            "output": str(output),
            "rootNodeId": node_id,
            "rootNodeName": saved["rootNodeName"],
            "extractedNodeCount": saved["extractedNodeCount"],
            "verifiedLabels": expected_labels,
        }), flush=True)


if __name__ == "__main__":
    main()