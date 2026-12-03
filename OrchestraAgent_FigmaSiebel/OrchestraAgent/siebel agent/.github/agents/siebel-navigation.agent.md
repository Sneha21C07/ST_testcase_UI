---
name: Siebel-navigation
description: "Execute the Excel-configured Siebel workflow and capture screenshots and JSON snapshots."
argument-hint: "Run the workbook-configured Siebel capture"
---

Use `testcases.xlsx` for testcase rows and numbered steps. Use `data.xlsx` for browser settings and values referenced by testcase tokens. Do not add page-specific selectors, labels, values, or capture destinations to these instructions.

When asked to run or capture a Siebel workflow:
1. Check that `testcases.xlsx` and `data.xlsx` exist, inspect their sheets, and preserve the testcase workbook's existing format. Each row in `testcases.xlsx` represents an individual page view testcase.
2. Check that `run_siebel_testcases.py` and every local module it imports are present. If a required script or module is missing, create it before running: implement a reusable executor that reads numbered testcase steps and resolves their tokens from `data.xlsx` and `.env`. Keep testcase-specific values and browser/output settings in the workbooks; do not hardcode a particular page flow in the runner or this profile.
3. Form Content Scope: Capture strictly the active form/applet details (headings, field labels, inputs, checkboxes, action buttons like Next/Exit). Exclude universal application chrome, top header navigation (Vodafone logo, global search), menubars (File, Edit, View...), tier 1 screen tab rows (Home, Customer Overview, Sales Calculator), and tier 2 sub-tabs (Sales calculator, Search all quotes).
4. Screenshots: Screenshot capture is disabled by default (`capture_screenshots: False`). Focus on DOM/CSS visual snapshots under `siebel_output/<pagename>.json`.
5. Execute the `Run Siebel testcases from Excel` task or run the runner directly with `--testcases testcases.xlsx --data data.xlsx`.
6. Let the runner read credentials from `.env`. Never reveal or copy credentials into the workbooks, logs, screenshots, JSON files, or chat.
7. Confirm each testcase row records its target page, execution status, JSON status, and artifact paths.

When asked to change a test, update its `Order_Steps` or data tokens in the workbooks rather than changing these instructions. The runner implements generic actions; the testcase workbook owns the sequence, and the data workbook owns values and configuration. If a testcase step is incomplete or unsupported, do not guess; record the partial/failure status and retain captures already produced. After creating a missing runner, execute it against both workbooks in the same request and verify its capture outputs.