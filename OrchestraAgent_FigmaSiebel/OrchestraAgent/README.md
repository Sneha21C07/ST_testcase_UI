# OrchestraAgent

OrchestraAgent is an end-to-end visual parity pipeline that connects:

1. Stage 1: Siebel UI execution and runtime capture (Playwright)
2. Stage 2: Figma visual-property extraction (Figma REST API)
3. Stage 3: Figma vs Siebel comparison and report generation

This README is intentionally project-wide even though it is stored in the `siebel agent` folder.

## Project Goal

Given testcase definitions and page mappings, run a repeatable process that:

1. Captures live Siebel page structure and visual properties as JSON
2. Extracts corresponding design properties from Figma as JSON
3. Compares both sides and produces actionable pass or fail reports
4. Writes comparison outcomes back into the testcase workbook

## Key Files and Folders

- `orchestrator.py`: master coordinator CLI
- `testcases.xlsx`: testcase rows and comparison status columns
- `data.xlsx`: global config values for execution and comparison
- `.env`: root environment variables (including Figma token)
- `siebel_output/`: Stage 1 runtime JSON captures
- `figma_output/`: Stage 2 extracted Figma JSON files
- `reports/`: Stage 3 report artifacts per page and timestamp
- `Screenshots/`: optional screenshots from Stage 1
- `siebel agent/scripts/run_siebel_testcases.py`: Stage 1 runner
- `figma-extraction-standalone/scripts/figma_extraction/extract_visual_properties.py`: Stage 2 extractor

## Pipeline Stages

### Stage 1: Siebel Execution

- Reads testcases from `testcases.xlsx`
- Loads config from `data.xlsx` and `.env`
- Runs Playwright actions and captures JSON to `siebel_output/`
- Updates execution columns in `testcases.xlsx`

### Stage 2: Figma Extraction

- Resolves page to Figma URL or node mapping from `Figma_Mapping` sheet and env
- Prompts for missing mappings unless `--no-prompt` is used
- Writes `<page>_figma.json` files into `figma_output/`

### Stage 3: Visual Comparison

- Pairs `figma_output/*_figma.json` with matching `siebel_output/*.json`
- Generates per-page report bundles in `reports/comparison-<page>-<timestamp>/`
- Produces both `report.md` and `comparison.xlsx`
- Updates `Comparison Status` and `Failure Reason` in `testcases.xlsx`

## CLI Usage

Run from the workspace root:

```powershell
python orchestrator.py --stage status
python orchestrator.py --stage 1
python orchestrator.py --stage 2
python orchestrator.py --stage 3 --auto-confirm
python orchestrator.py --stage all --auto-confirm
```

Supported options:

- `--stage`: `1`, `2`, `3`, `all`, `status`
- `--auto-confirm`: skip per-page confirmation prompts in Stage 3
- `--no-prompt`: skip user input for missing Figma mappings in Stage 2
- `--page <name>`: run Stage 2 or Stage 3 for a specific page

Examples:

```powershell
python orchestrator.py --stage 2 --page "Coverage check"
python orchestrator.py --stage 3 --page "Enter new customer details" --auto-confirm
```

## Prerequisites

- Python environment with dependencies installed
- Browser channel installed for Playwright execution
- `testcases.xlsx` and `data.xlsx` present in workspace root
- Valid `FIGMA_API_TOKEN` available via `.env`
- Workbook not locked by Excel while writing outputs

## Typical End-to-End Run

```powershell
python orchestrator.py --stage status
python orchestrator.py --stage 1
python orchestrator.py --stage 2
python orchestrator.py --stage 3 --auto-confirm
```

## Outputs You Should Expect

- Stage 1: fresh JSON files in `siebel_output/`
- Stage 2: fresh JSON files in `figma_output/`
- Stage 3: new `reports/comparison-*/` directories
- Workbook updates in `testcases.xlsx`

## Troubleshooting Quick Notes

- `PermissionError` on workbook save: close `testcases.xlsx` in Excel and rerun
- Missing Figma mapping: add values in `Figma_Mapping` or rerun without `--no-prompt`
- No comparison pairs: verify both `siebel_output/` and `figma_output/` contain matching pages
- Browser launch issues: confirm configured browser channel is installed
