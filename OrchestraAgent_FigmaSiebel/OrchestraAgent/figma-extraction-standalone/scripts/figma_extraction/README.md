# Figma Extraction

Extracts Figma node properties, either for a Jira ticket's linked design or for a Figma URL, and writes them to a JSON file in `figma_outputs/`.

This package is standalone. It calls the Jira and Figma REST APIs directly, so it does not need the Flask services in `figma-rest-api/` or `jira-rest-api/`, the MCP server, or `ui-core/`.

For step-by-step commands, see [RUNBOOK.md](RUNBOOK.md).

## Files

| File | Role |
| --- | --- |
| `extract_ticket_figma_properties.py` | Extraction CLI |
| `README.md` | This document |
| `RUNBOOK.md` | Operating steps and troubleshooting |

Related, optional: `scripts/ui_core_codegen/normalize_figma_code_properties.py` reduces the extraction output (see Reducing the output below).

## Requirements

- Python 3.10 or newer
- `requests` (`pip install requests`)
- A `.env` file at the repo root (copy from `.env.example`)

## Modes

1. Ticket mode (`--ticket KEY`): fetches the Jira issue, finds Figma URLs in its description, attachments, comments, and issue links, and selects the best one. URLs with a `node-id` rank highest. It also records the summary, issue type, and acceptance criteria.
2. URL mode (`--figma-url URL`): skips Jira and uses the given Figma URL or file key. This overrides the URL selected from a ticket.

### Scope: Form Content Only
When extracting UI properties for visual parity verification (`extract_visual_properties.py`), extract only the active page/form content structure (e.g. form fields, labels, inputs, checkboxes, and action buttons like Next/Exit). By default, universal global chrome wrappers (such as `Siebel header`, menu bars, and navigation tab bars) are excluded via `--exclude-navigation` to focus on the active form under test. If a page mapping URL or node ID is missing, prompt the user for input rather than skipping.

In both modes the script:
1. Fetches the node tree from the Figma REST API at depth 100.
2. Fetches each node in batches of 50 IDs at depth 1.
3. Keeps only code-relevant properties per node: size, layout flow, sizing, padding, spacing, corner radius, fills, strokes, effects, text, variant name, component property definitions and values, and variable bindings.
4. Writes one JSON file.

## Output

File name: `<source>_<fileKey>_<nodeId>_code_properties.json`, written to `figma_outputs/`. The `:` in the node ID becomes `_`. For example, `IPDGEN-21681_9NCX5Ue39xagGbm7HO0Wz4_7999_6641_code_properties.json`. A rerun with the same source, file, and node overwrites the file. Use `--output` to keep it.

Top-level fields:

- `jiraTicket`, `jiraSummary` (ticket mode only), `ticketContext`
- `figmaUrl`, `allFigmaUrlsInTicket`, `figmaUrlCandidates`, `figmaSelectionReason`
- `fileKey`, `rootNodeId`, `rootNodeName`
- `requestedNodeCount`, `extractedNodeCount`, `nodeIds`
- `nodes`: one entry per Figma node with its extracted properties

## Size

Measured on the existing sample for `IPDGEN-21681`:

| Stage | File | Lines | Size |
| --- | --- | ---: | ---: |
| Raw extraction | `*_code_properties.json` | 222,784 | 6.8 MB |
| Normalized | `*_code_properties_normalized.json` | 36,080 | 1.1 MB |
| Codegen | `*_code_properties_codegen.json` | 3,316 | 97 KB |

The raw output is large because the script walks the full subtree at depth 100 and stores every code-relevant property for every node, including nodes that are not needed for a given use case.

## Reducing the output

Run the normalize script on a raw extraction file:

- `--mode normalized` (default): no Figma API call. Drops low-signal nodes (vector, group, ellipse, boolean operation) that have no codegen signal, removes default and empty fields, and compresses variable modes into alias bindings. About 6x smaller.
- `--mode codegen`: makes one Figma API call and keeps only descendants of the root's `COMPONENT` and `COMPONENT_SET` children. Intended for `ui-core` generation. About 70x smaller. The input must have a `figmaUrl` that includes a `node-id`. If the selected node has no component children, the output has no nodes.

If you need the full property set for another use case, use the raw file or the normalized file. Adjust the filters in `normalize_figma_code_properties.py` if neither fits.

## Configuration

Set these in `.env` at the repo root:

| Variable | Needed for | Purpose |
| --- | --- | --- |
| `FIGMA_API_TOKEN` | All runs, and normalize codegen mode | Figma REST access. The token must be able to read the file. |
| `JIRA_BASE_URL` | Ticket mode | Jira Cloud base URL, for example `https://your-domain.atlassian.net` |
| `JIRA_EMAIL` | Ticket mode | Account email for Basic auth |
| `JIRA_API_TOKEN` | Ticket mode | Jira API token |

## Limitations

- Figma calls have no retry. An HTTP 429 (rate limit) fails the run. Wait and rerun.
- Each run handles one root node. Run again for other nodes.
- Request count is about 1 call for the root, plus 1 Jira call in ticket mode, plus `ceil(nodes / 50)` node batches.
- The output contains design data and, in ticket mode, Jira ticket content. Do not commit or share the `figma_outputs/` folder.
