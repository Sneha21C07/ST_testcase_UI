# Figma Extraction Runbook

Use this runbook to extract Figma node properties for a Jira ticket or a Figma URL. For background, see [README.md](README.md).

Run all commands from the repo root.

## Prerequisites

- [ ] Python 3.10 or newer: `python3 --version`
- [ ] `requests` installed: `pip install requests`
- [ ] `.env` at the repo root, with values from `.env.example`
- [ ] Figma token that can read the target file
- [ ] For ticket mode: a Jira ticket that links a Figma URL, plus the `JIRA_*` values

## 1. Configure `.env`

1. Copy the template: `cp .env.example .env`
2. Set `FIGMA_API_TOKEN`.
3. For ticket mode, set `JIRA_BASE_URL`, `JIRA_EMAIL`, and `JIRA_API_TOKEN`.
4. Do not commit `.env` or share it.

## 2. Run the extraction

Ticket mode, which selects the Figma URL from the Jira ticket:

```bash
python3 scripts/figma_extraction/extract_ticket_figma_properties.py --ticket IPDGEN-21681
```

URL mode, which skips Jira. Quote the URL so the shell does not split it:

```bash
python3 scripts/figma_extraction/extract_ticket_figma_properties.py --figma-url "https://www.figma.com/design/<fileKey>/<name>?node-id=7999-6641"
```

Optional: write to a specific path.

```bash
python3 scripts/figma_extraction/extract_ticket_figma_properties.py --ticket IPDGEN-21681 --output figma_outputs/my_extract.json
```

## 3. Verify the result

The command prints a JSON summary with `output`, `fileKey`, `rootNodeId`, `requestedNodeCount`, and `extractedNodeCount`.

Check that:

- [ ] The `output` file exists under `figma_outputs/` (or your `--output` path).
- [ ] `extractedNodeCount` equals `requestedNodeCount`. If it is lower, some nodes were not returned. Rerun, or check the node IDs.
- [ ] `figmaSelectionReason` names the URL you expected (ticket mode).

## 4. Reduce the output (optional)

Use this when the raw file is too large for your use case. Commands are run from the repo root.

Normalized, no extra API call, about 6x smaller:

```bash
python3 scripts/ui_core_codegen/normalize_figma_code_properties.py figma_outputs/<raw-file>.json --mode normalized
```

Codegen, one extra API call, about 70x smaller, component descendants only. The source URL must include `node-id`:

```bash
python3 scripts/ui_core_codegen/normalize_figma_code_properties.py figma_outputs/<raw-file>.json --mode codegen
```

The script prints the input and output paths, node counts, and bytes saved.

## 5. Hand off the output

- Share the normalized or codegen file if the recipient only needs the reduced data.
- Do not share the raw file unless it is needed. It can contain Jira content.
- Do not share `.env` or `figma_outputs/` as a whole.

## Troubleshooting

| Message or symptom | Cause | Fix |
| --- | --- | --- |
| `Missing env file: .../.env` | `.env` not at the repo root | Create `.env` from `.env.example` at the repo root |
| `JIRA_BASE_URL is missing from .env` | Ticket mode without Jira config | Set `JIRA_BASE_URL` |
| `Jira issue fetch failed with HTTP 401` | Jira token expired or wrong email | Generate a new token at https://id.atlassian.com/manage-profile/security/api-tokens and update `JIRA_API_TOKEN` |
| `Jira issue fetch failed with HTTP 404` | Wrong ticket key, or no access | Check the key and your Jira permissions |
| `No Figma URL found in Jira ticket KEY` | Ticket has no Figma link | Add the link to the ticket, or use `--figma-url` |
| `FIGMA_API_TOKEN is missing from .env` | Token not set | Set `FIGMA_API_TOKEN` |
| `Figma request failed with HTTP 403` | Token cannot read the file | Use a token with access to the file |
| `Figma request failed with HTTP 404` | Wrong file key or URL | Check the URL |
| `Figma request failed with HTTP 429` | Figma rate limit | Wait, then rerun. The script does not retry |
| `Figma node ID was not returned for file KEY` | Node ID wrong, or node deleted | Check the `node-id` in the URL |
| `Could not extract Figma file key from URL` | URL format not recognized | Use `https://www.figma.com/design/<fileKey>/...` |
| `Input does not look like a valid Figma URL or file key` | Bad value passed to `--figma-url` | Pass the full URL or the file key only |
| `Provide either --ticket or --figma-url` | Neither option given | Pass one of them |
| `The source figmaUrl does not include a node-id` (normalize codegen) | Source URL has no `node-id` | Extract with a URL that includes `node-id` |
| `Raw payload is missing figmaUrl` (normalize codegen) | Input is not an extraction output | Pass a file produced by the extraction script |
| `TypeError` on `str \| None` or `dict[...]` | Python older than 3.10 | Use Python 3.10 or newer |

## Notes

- Extraction only reads from Jira and Figma. It does not change either.
- Rerunning with the same source, file, and node overwrites the output file. Use `--output` to keep earlier runs.
- Each run makes about `1 + ceil(nodes / 50)` Figma calls, plus one Jira call in ticket mode. Large frames use more calls.
