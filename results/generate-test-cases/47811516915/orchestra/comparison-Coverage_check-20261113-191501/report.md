# Coverage check: Visual Parity Report

## Business Summary
**Overall result: FAIL.** Discrepancies detected between Figma design reference and Siebel live capture.

| Assessment | Pass | Fail | Needs Review | Not Testable | Total |
| --- | --- | --- | --- | --- | --- |
| Form element presence | 11 | 2 | 3 | 0 | 16 |
| Shared-element properties | 11 | 0 | 5 | 0 | 16 |
| **Total** | **22** | **2** | **8** | **0** | **32** |

- **Figma Design Reference**: [Coverage_check_figma.json](Coverage_check_figma.json)
- **Siebel Runtime Capture**: [Coverage_check.json](Coverage_check.json)
- **Generated At**: 2026-11-13T08:15:01.442297+00:00

## Form Element Presence
| Property | Figma Value | Siebel Value | Status | Reason |
| --- | --- | --- | --- | --- |
| Address lookup - presence | Present | Present | Pass | Found in both Figma design reference and Siebel live capture (Address lookup). |
| Coverage Check - presence | Present | Present | Pass | Found in both Figma design reference and Siebel live capture (Coverage check). |
| Coverage check - presence | Present | Present | Pass | Found in both Figma design reference and Siebel live capture (Coverage check). |
| Coverage check - New - Default - presence | Present | Present | Pass | Found in both Figma design reference and Siebel live capture (Coverage check). |
| Coverage check / Search - presence | Present | Present | Pass | Found in both Figma design reference and Siebel live capture (Coverage check). |
| Exit - presence | Present | Present | Pass | Found in both Figma design reference and Siebel live capture (Exit). |
| Next - presence | Present | Present | Pass | Found in both Figma design reference and Siebel live capture (Next). |
| Outlined / Search - presence | Present | Present | Pass | Found in both Figma design reference and Siebel live capture (Search). |
| Retrieve NBN Business Plan only - presence | Present | Present | Pass | Found in both Figma design reference and Siebel live capture (Retrieve NBN Business Plan only). |
| Search - presence | Present | Present | Pass | Found in both Figma design reference and Siebel live capture (Search). |
| Search field - presence | Present | Present | Pass | Found in both Figma design reference and Siebel live capture (Search). |
| Input field - presence | Present | Not present | Fail | Expected element from Figma is absent in Siebel capture. |
| Text input - presence | Present | Not present | Fail | Expected element from Figma is absent in Siebel capture. |
| Advanced Options - presence (extra runtime element) | Not present | Present | Needs Review | Additional application option present in Siebel; approval or configuration unknown. |
| Manual address lookup - presence (extra runtime element) | Not present | Present | Needs Review | Additional application option present in Siebel; approval or configuration unknown. |
| Manualaddresslookup - presence (extra runtime element) | Not present | Present | Needs Review | Additional application option present in Siebel; approval or configuration unknown. |

## Shared Element Properties
Property naming guide: text font size = rendered text size; text color = rendered text color; element box width/height = rendered control bounding-box size (in px).
| Property | Figma Value | Siebel Value | Status |
| --- | --- | --- | --- |
| Coverage check - text font size | 24px | 24px | Pass |
| Coverage check - text color | #002244 | #002244 | Pass |
| Address lookup - text font size | 16px | 16px | Pass |
| Address lookup - text color | #002244 | #002244 | Pass |
| Retrieve NBN Business Plan only - text font size | 16px | 16px | Pass |
| Retrieve NBN Business Plan only - text color | #002244 | #002244 | Pass |
| Retrieve NBN Business Plan only - element box width | 238px | 20px | Needs Review |
| Retrieve NBN Business Plan only - element box height | 20px | 20px | Pass |
| Exit - text font size | 16px | 16px | Pass |
| Exit - text color | #252434 | #252434 | Pass |
| Exit - element box width | 27px | 51px | Needs Review |
| Exit - element box height | 20px | 36px | Needs Review |
| Next - text font size | 16px | 16px | Pass |
| Next - text color | #FFFFFF | #FFFFFF | Pass |
| Next - element box width | 33px | 57px | Needs Review |
| Next - element box height | 20px | 36px | Needs Review |
