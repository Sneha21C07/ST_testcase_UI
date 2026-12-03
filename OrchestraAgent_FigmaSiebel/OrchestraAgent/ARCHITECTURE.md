# OrchestraAgent Architecture

## Overview
OrchestraAgent connects three specialized agents into a unified, automated UI verification pipeline:
1. **Stage 1 (Siebel Execution)**: Executes individual page testcases against the Siebel application using Playwright. Scoped to the active form/view content area (excluding universal header/chrome), captures DOM/CSS visual snapshots directly to `siebel_output/<pagename>.json` with screenshots disabled for high execution performance.
2. **Stage 2 (Figma Extraction)**: Connects to Figma REST API, extracts code-relevant visual properties for each page scoped to the form/content area (excluding universal header chrome). If a page mapping is missing, interactively prompts the user for the URL or Node ID rather than skipping.
3. **Stage 3 (Visual Parity Comparison)**: Matches corresponding Figma and Siebel JSON snapshots, requests user confirmation, produces detailed Markdown reports and 4-column Excel spreadsheets (`report.md` and `comparison.xlsx`), and updates each individual testcase row in `testcases.xlsx` with `Comparison Status` (PASS/FAIL) and `Failure Reason`.

---

## Directory & Data Flow Structure

```
OrchestraAgent/
├── testcases.xlsx                 # Individual page testcase rows + Figma_Mapping sheet + execution & comparison results
├── data.xlsx                      # Global settings (exclude_navigation: True, capture_screenshots: False, etc.)
├── .env                           # Root environment secrets (SIEBEL_*, FIGMA_API_TOKEN)
├── orchestrator.py                # Master CLI / programmatic pipeline coordinator
│
├── siebel_output/                 # Form-scoped Siebel DOM/CSS JSON output (<pagename>.json)
├── figma_output/                  # Form-scoped Figma page JSON (<pagename>_figma.json)
├── reports/                       # Comparison outputs (comparison-<page>-YYYYMMDD-HHMMSS/)
│
├── siebel agent/                  # Stage 1: Playwright Siebel browser capture agent
│   └── scripts/run_siebel_testcases.py
│
├── figma-extraction-standalone/   # Stage 2: Figma REST API visual properties extractor
│   └── scripts/figma_extraction/extract_visual_properties.py
│
├── XML_Comparision_Agent/         # Stage 3: Visual JSON comparator & report generator
│   └── .github/instructions/visual-json-compare.instructions.md
│
└── .github/agents/
    └── orchestra.agent.md         # Top-level @orchestraAgent for VS Code Copilot Chat
```

---

## Workflow Sequence

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Orch as orchestraAgent / orchestrator.py
    participant Siebel as Stage 1: Siebel Playwright Runner
    participant Figma as Stage 2: Figma Extractor
    participant Compare as Stage 3: Visual JSON Comparator

    User->>Orch: Run testcases / Run pipeline
    Orch->>Siebel: Execute testcase rows from testcases.xlsx
    Siebel->>Siebel: Navigate, capture DOM/CSS JSON & screenshots
    Siebel-->>Orch: Write to siebel_output/ & Screenshots/, update testcases.xlsx
    
    loop For each discovered Page in testcase
        Orch->>Orch: Check Figma_Mapping sheet in testcases.xlsx & .env
        alt URL / Node ID Missing
            Orch->>User: Prompt in chat for Page Figma URL / Node ID
            User-->>Orch: Provide Figma URL or Node ID
            Orch->>Orch: Save URL & Node ID to Figma_Mapping sheet
        end
        Orch->>Figma: Extract visual properties (extract_visual_properties.py)
        Figma-->>Orch: Write figma_output/<page>_figma.json
    end

    loop For each Page pair
        Orch->>User: Present pair (siebel_output/<page>.json & figma_output/<page>_figma.json) for confirmation
        User-->>Orch: Confirm comparison
        Orch->>Compare: Run visual comparison between Figma & Siebel JSON
        Compare-->>Orch: Generate reports/comparison-TIMESTAMP/ (report.md & comparison.xlsx)
    end
    Orch-->>User: Pipeline complete with links to artifacts & summary
```

---

## Component Responsibilities & Contract

### 1. Stage 1: Siebel Automation Runner
* **Script**: `siebel agent/scripts/run_siebel_testcases.py`
* **Inputs**: [testcases.xlsx](testcases.xlsx) (sheet: `generated_mobile_plp_test_cases`), [data.xlsx](data.xlsx) (`Config`, `Data`), `.env`
* **Outputs**:
  * Visual JSON snapshots: `siebel_output/`
  * Screenshots: `Screenshots/`
  * Workbook tracking updates: columns `Pages Contained`, `Executed`, `JSON Fetched`, `Screenshot Files`, `JSON Output Files`, `Execution Details`.

### 2. Stage 2: Figma Extraction
* **Script**: `figma-extraction-standalone/scripts/figma_extraction/extract_visual_properties.py`
* **Inputs**: Figma URL (with file key and node-id) or file key + node id, `FIGMA_API_TOKEN` in `.env`
* **Outputs**: `figma_output/<page>_figma.json`
* **Dynamic Resolution**: If page is not found in `Figma_Mapping` sheet or `.env`, prompt user in chat, then persist mapping.

### 3. Stage 3: Visual Parity Comparison
* **Specification**: `XML_Comparision_Agent/.github/instructions/visual-json-compare.instructions.md`
* **Inputs**:
  * Design reference: `figma_output/<page>_figma.json`
  * Application capture: `siebel_output/<case_id>_<page>.json`
* **User Confirmation**: Present both files to the user before running comparison.
* **Outputs**:
  * `reports/comparison-YYYYMMDD-HHMMSS/report.md`
  * `reports/comparison-YYYYMMDD-HHMMSS/comparison.xlsx` (4 columns: Property, Figma Value, Siebel Value, Status)
  * **Testcase Workbook Status Update**: Updates [testcases.xlsx](testcases.xlsx) with:
    * `Comparison Status`: `FAIL` if any compared page has $\ge 1$ failure, else `PASS`.
    * `Failed Pages`: Which page(s) failed.
    * `Failure Reason`: Concise failure reason per failed page.
