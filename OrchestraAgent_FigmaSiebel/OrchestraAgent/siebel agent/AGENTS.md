# Siebel workflow guidance

Use `testcases.xlsx` for testcase descriptions and ordered steps, and `data.xlsx` for browser settings and token values. Each row in `testcases.xlsx` represents an individual page view testcase. Do not hardcode page-specific selectors, labels, field values, or capture paths in agent instructions or the runner.

Run the `Run Siebel testcases from Excel` task to execute testcase rows through Playwright. Keep credentials in `.env`; reference them from `data.xlsx` with environment tokens such as `{{SIEBEL_USER}}`, and never print or save credential values.

### Form Content Scope
Capture only the active page view / form applet details (headings, field labels, required markers, inputs/checkboxes/selects, and form action buttons like Next/Exit). Exclude universal application chrome, top header navigation (Vodafone logo, global search, toolbar), menubars (File, Edit, View...), tier 1 screen tab bars (Home, Customer Overview, Sales Calculator), and tier 2 sub-navigation bars (Sales calculator, Search all quotes).

### Artifacts & Screenshots
By default, screenshot capture is disabled (`capture_screenshots: False` in `data.xlsx`). Save the scoped DOM/CSS JSON snapshots under `siebel_output/<pagename>.json`, using the shared visual capture schema.

The runner reads numbered natural-language actions from the testcase workbook, resolves tokens from the data workbook and `.env`, and writes execution status, target page, and JSON output paths back to each individual testcase row.

To change test steps, edit `Order_Steps` in `testcases.xlsx`; to change values or browser/output settings, edit `data.xlsx`. Keep only the Siebel navigation capture agent for this workflow; comparison tools are separate utilities and are not part of the browser-capture path.
