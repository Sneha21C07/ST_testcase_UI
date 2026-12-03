# OrchestraAgent Runbook

Operational runbook for the full OrchestraAgent pipeline.

## 1. Scope

This runbook covers day-to-day execution and support for:

1. Stage 1: Siebel runtime capture
2. Stage 2: Figma extraction
3. Stage 3: Visual parity comparison and report publishing

## 2. Preconditions

Before any run:

1. Confirm you are in workspace root containing `orchestrator.py`.
2. Ensure Python dependencies are installed.
3. Confirm `testcases.xlsx` and `data.xlsx` exist.
4. Ensure `.env` contains required values, especially `FIGMA_API_TOKEN`.
5. Close `testcases.xlsx` in Excel to avoid file lock failures.

## 3. Standard Operating Procedure

### 3.1 Preflight

```powershell
python orchestrator.py --stage status
```

Check for:

1. Discovered pages listed from workbook.
2. Existing Figma mappings visible.
3. Existing JSON outputs and available comparison pairs.

### 3.2 Stage 1 Execution

```powershell
python orchestrator.py --stage 1
```

Expected outcome:

1. Siebel page JSON files created or refreshed in `siebel_output/`.
2. Optional screenshots written to `Screenshots/` if enabled.
3. Execution tracking columns updated in `testcases.xlsx`.

### 3.3 Stage 2 Execution

```powershell
python orchestrator.py --stage 2
```

Expected outcome:

1. Figma page JSON files created or refreshed in `figma_output/`.
2. Missing mappings prompt for user input unless `--no-prompt` is set.

Non-interactive mode:

```powershell
python orchestrator.py --stage 2 --no-prompt
```

### 3.4 Stage 3 Execution

```powershell
python orchestrator.py --stage 3 --auto-confirm
```

Expected outcome:

1. Report folders generated in `reports/comparison-<page>-<timestamp>/`.
2. Each folder contains `report.md` and `comparison.xlsx`.
3. `testcases.xlsx` updated with `Comparison Status` and `Failure Reason`.

### 3.5 Full Pipeline

```powershell
python orchestrator.py --stage all --auto-confirm
```

Use full pipeline when Stage 1, Stage 2, and Stage 3 all need fresh outputs.

## 4. Run Through Chat (Copilot)

Use this when you want to run OrchestraAgent directly from VS Code chat.

1. Open Copilot Chat in this workspace.
2. Choose agent name: `orchestraAgent`.
3. Send one of the commands below as your prompt.

Recommended chat commands:

1. `Use orchestraAgent and run stage status`
2. `Use orchestraAgent and run stage 1`
3. `Use orchestraAgent and run stage 2`
4. `Use orchestraAgent and run stage 3 with auto confirm`
5. `Use orchestraAgent and run full pipeline`

Page-specific chat commands:

1. `Use orchestraAgent and run stage 2 for page Coverage check`
2. `Use orchestraAgent and run stage 3 for page Coverage check with auto confirm`

Expected behavior in chat:

1. Agent invokes `orchestrator.py` for the requested stage.
2. Output summary is returned in chat.
3. Artifacts are written to the same folders used by terminal runs (`siebel_output/`, `figma_output/`, `reports/`).

## 5. Targeted Page Runs

Run only one page when validating a specific fix.

Stage 2 page filter:

```powershell
python orchestrator.py --stage 2 --page "Coverage check"
```

Stage 3 page filter:

```powershell
python orchestrator.py --stage 3 --page "Coverage check" --auto-confirm
```

## 6. Validation Checklist

After runs, verify:

1. `siebel_output/` contains expected runtime JSON files.
2. `figma_output/` contains expected `_figma.json` files.
3. `reports/` contains newly timestamped comparison directories.
4. `testcases.xlsx` has updated comparison status values.

## 7. Failure Modes and Recovery

### 7.1 Workbook PermissionError

Symptoms:

1. Save failure while writing to `testcases.xlsx`.

Recovery:

1. Close workbook in Excel.
2. Re-run the failed stage.

### 7.2 Missing Figma Mapping

Symptoms:

1. Stage 2 skips page with mapping not found.

Recovery:

1. Add row in `Figma_Mapping` sheet for page name, URL, and node ID.
2. Re-run Stage 2 for that page.

### 7.3 No Comparison Pairs

Symptoms:

1. Stage 3 reports no matching Figma and Siebel pairs.

Recovery:

1. Confirm page naming compatibility between `siebel_output/` and `figma_output/`.
2. Re-run Stage 1 and Stage 2 for target page.
3. Re-run Stage 3 with `--page` filter.

### 7.4 Browser Channel Launch Failure

Symptoms:

1. Stage 1 cannot launch configured browser channel.

Recovery:

1. Install the configured browser channel.
2. Update channel values in config or environment.
3. Re-run Stage 1.

## 8. Daily Command Bundle

```powershell
python orchestrator.py --stage status
python orchestrator.py --stage 1
python orchestrator.py --stage 2
python orchestrator.py --stage 3 --auto-confirm
```

## 9. Escalation Data to Capture

When escalation is needed, include:

1. Exact command used.
2. Stage return code.
3. Relevant console error excerpt.
4. Path to output artifacts generated before failure.
