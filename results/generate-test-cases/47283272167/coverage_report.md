# Coverage Report - Journey 1 Mobile PLP UI/UX Test Suite

Output CSV: `Output/Agent_2_uiux-test-case-generator/generated_mobile_plp_test_cases_from_requirements.csv`  
Page-split testcase workbook: `Output/Agent_2_uiux-test-case-generator/testcases_all.xlsx`  
The Excel workbook expands 71 source TOMs into 238 page-specific child TOMs; the CSV retains the original TOM inventory.  
Traceability matrix: `Output/Agent_2_uiux-test-case-generator/traceability_matrix.csv`  
Test-data workbook: `Output/Agent_2_uiux-test-case-generator/generated_mobile_plp_TOM_Data.xlsx`  
Generator: `scripts/generate_j1_mplp_suite.py` (spec in `scripts/j1_mplp_spec.py`)

## 1. Inputs selected

| Role | File | Selection reason |
|---|---|---|
| Requirements Catalog | `Output/Agent_1_uiux-requirements-catalog-generator/mobile_plp_flow_from_figma.md` | Supplied (tagged) |
| Journey profile | `J1_MPLP_Custom_Instruction_v2.md` | Only non-template `*Custom_Instruction*.md`; Journey 1 Mobile PLP |
| Token registry | `test_data_tokens_template.csv` | Only registry; named by the profile as companion file |
| Per-TOM workbook | `New_CSV-Template/TOM_Data_globalized.xlsx` | Only supplied journey readiness workbook |
| Acceptance benchmark | `Siebel-reference/CSV/generated_mobile_plp_test_cases_from_ssj_md.csv` | Only supplied reference CSV |
| TOM IDs / journey / description | `New_CSV-Template/Journey1_mobile_plp_test_cases_from_ssj.csv` | Structure only (profile 1.1); `Order_Steps` and `Post_Verification` were not copied |
| Product behavior | `Output/Agent_1_uiux-requirements-catalog-generator/mobile_plp_flow_from_figma.md` | Scenario behavior is constrained by the supplied catalog and journey profile; reference CSV is used as an acceptance benchmark only |

## 2. Summary

| Metric | Result |
|---|---|
| Rows generated | 71 (TOM_01 - TOM_71, sequential, no gaps) |
| Columns | `TOM_NUM, User_Journey, TOM Description, Order_Steps, Post_Verification` (exact) |
| Profile quality gate (section 10) | **PASS** - 71/71 rows, 0 regenerations |
| Data readiness (token registry) | 56 Ready, 15 Blocked - test data |
| Missing reference IDs | none |
| Extra IDs vs reference | none |
| Journey-profile requirement IDs absent from catalog | 168 unique IDs |

## 3. Comparison with the acceptance benchmark

- ID inventory: 71 benchmark IDs, 71 generated IDs; missing: none; extra: none.
- Schema: columns identical and in the same order; QUOTE_ALL, UTF-8 with BOM, LF line ends as in the benchmark.
- `User_Journey` and `TOM Description`: 71/71 reference-matched rows identical; benchmark titles take precedence over template titles.
- `Order_Steps`: 0/71 reference-matched rows are step-for-step identical; 71 differ (below).

### 3.1 Order_Steps differences

| TOM | Steps (generated / benchmark) | Difference | Reason |
|---|---|---|---|
| TOM_01 | 29 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Confirm quote header and coverage summary are displayed.`; - `Verify category tabs show Mobile phones, Tablets & MBB, Bundles, Wearables, and Accessories.` | See note |
| TOM_02 | 17 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Open Mobile phones tab.`; - `Verify controls: Search, Sort by, Filter by brand, Check delivery estimate, and Same as coverage check.` | See note |
| TOM_03 | 18 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Check that item counter such as 1-3 of 50 items is displayed.`; - `Move carousel forward using next arrow.` | See note |
| TOM_04 | 18 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Keep all device tiles unselected.`; - `Keep all plan tiles unselected.` | See note |
| TOM_05 | 21 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Select one device tile and confirm Selected state.`; - `Do not select any plan tile.` | See note |
| TOM_06 | 17 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Select one plan tile first.`; - `Verify plan state changes to Selected.` | See note |
| TOM_07 | 20 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Select one device tile first.`; - `Verify device tile changes to Selected.` | See note |
| TOM_08 | 23 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Select one compatible device and plan.`; - `Optionally populate delivery using Same as coverage check when enabled.` | See note |
| TOM_09 | 22 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Complete a valid add-to-cart action.`; - `Observe top notification region.` | See note |
| TOM_10 | 32 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `After first service, click Add new service.`; - `Select second device and plan combination.` | See note |
| TOM_11 | 35 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Ensure at least two services exist in New services.`; - `Click Remove service on one service row.` | See note |
| TOM_12 | 35 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Create multiple new services.`; - `Confirm New services section is cleared.` | See note |
| TOM_13 | 19 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Select at least one device and one plan without adding to cart.`; - `Verify all Selected states are removed in current tab.` | See note |
| TOM_14 | 12 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Open listing before valid coverage context is available.`; - `Inspect Same as coverage check checkbox.` | The journey profile requires the same-as-coverage action in its no-coverage setup; the benchmark uses non-atomic wording. |
| TOM_15 | 24 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Ensure coverage check context is present.`; - `Select Same as coverage check checkbox.` | The profile requires the checkbox action and full service-creation sequence; the benchmark uses compound wording. |
| TOM_16 | 19 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Enter a known device keyword in Search.`; - `Execute search action.` | See note |
| TOM_17 | 25 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Open Sort by drop-down.`; - `Select Most popular.` | See note |
| TOM_18 | 21 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Open Sort by and choose Price High.`; - `Verify higher priced cards appear first.` | The profile specifies the complete sort sequence; the benchmark stops before the final selections asserted in its expected results. |
| TOM_19 | 20 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Open Sort by and choose Price Low.`; - `Verify lower priced cards appear first.` | See note |
| TOM_20 | 21 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Apply brand filter Apple.`; - `Verify all visible cards belong to Apple.` | See note |
| TOM_21 | 18 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Select one eligible device card.`; - `Click Check store stock for that selected item.` | See note |
| TOM_22 | 23 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Use a card showing In stock status.`; - `Select device and compatible plan.` | See note |
| TOM_23 | 20 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Trigger stock check where warning state is returned.`; - `Observe tile-level warning text/symbol.` | See note |
| TOM_24 | 27 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Trigger stock check with technical error response.`; - `Observe warning under impacted item tile.` | See note |
| TOM_25 | 16 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Inspect plan cards on Mobile phones tab.`; - `Verify contract type, national calls, national SMS, and IDD zone fields render.` | See note |
| TOM_26 | 19 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Click Critical information summary on a plan tile.`; - `Verify destination panel/page opens correctly.` | See note |
| TOM_27 | 130 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Add services sequentially until count reaches 10.`; - `Attempt to add 11th service.` | See note |
| TOM_28 | 24 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `With at least one service in cart, click View purchase & offer details.`; - `Verify Account level products section.` | See note |
| TOM_29 | 25 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Open purchase and offer details.`; - `Click Close.` | The benchmark's service-creation sequence omits the payment-term selection required by the profile macro. |
| TOM_30 | 34 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Create eligible cart baseline with multiple services.`; - `Wait for processing completion.` | See note |
| TOM_31 | 36 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Run Calculate Bundle & Save on eligible items.`; - `Observe completion note text in message area.` | The benchmark's service-creation sequence omits the payment-term selection required by the profile macro. |
| TOM_32 | 22 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Prepare a non-eligible cart mix.`; - `Observe not-eligible note text.` | See note |
| TOM_33 | 32 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Create a stale pricing condition by editing service after last calculation.`; - `Observe Values not updated popup with guidance text.` | See note |
| TOM_34 | 34 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Trigger Values not updated popup.`; - `Click Calculate Bundle & Save from popup.` | See note |
| TOM_35 | 25 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Click Edit on an existing New service row.`; - `Verify page shows You are editing New service X.` | See note |
| TOM_36 | 26 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Open edit/configurator for a service.`; - `Change one field intentionally.` | See note |
| TOM_37 | 27 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Ensure cart and pricing are valid.`; - `Verify navigation to next quote step/view.` | See note |
| TOM_38 | 27 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Ensure cart and pricing are valid.`; - `Verify navigation to next order flow page.` | See note |
| TOM_39 | 30 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Build at least one valid mobile service in cart.`; - `Verify user is redirected to expected parent/search context.` | The profile names the quote-search action but the supplied catalog and Figma OCR do not confirm its field label; profile wording is retained. |
| TOM_40 | 19 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Switch to Tablets & MBB tab.`; - `Verify search, filter, sort, and delivery controls are visible.` | See note |
| TOM_41 | 18 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Select a tablet/MBB device tile.`; - `Select a plan tile.` | See note |
| TOM_42 | 18 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Switch to Bundles tab.`; - `Verify bundle cards and per-month labels appear.` | See note |
| TOM_43 | 17 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Select one bundle card.`; - `Confirm Selected status appears.` | See note |
| TOM_44 | 25 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Switch to Wearables tab.`; - `Verify controls include vendor/brand filter, search, and sort.` | See note |
| TOM_45 | 31 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Add wearable selections up to five for one service.`; - `Attempt to add sixth wearable.` | See note |
| TOM_46 | 26 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Switch to Accessories tab.`; - `Verify 0 item selected indicator and APP payment term control.` | See note |
| TOM_47 | 36 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Select accessories up to ten for one service.`; - `Attempt to add one more accessory beyond ten.` | See note |
| TOM_48 | 29 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Enter suburb/postcode in Check delivery estimate.`; - `Execute search and observe estimated delivery updates.` | See note |
| TOM_49 | 34 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Navigate across all Mobile PLP tabs in sequence.`; - `Perform one valid action in each tab (select/filter/search).` | See note |
| TOM_50 | 22 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open the Mobile PLP flow from quote context.`; - `Open each tab: Mobile phones, Tablets & MBB, Bundles, Wearables, Accessories.`; - `In each tab verify footer actions are visible.` | See note |
| TOM_51 | 20 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Navigate to Sales Calculator and open Mobile PLP from quote context.`; - `Select a SIM Only eligible plan (Product category VF AU SIMO CSR / Product Line SIM ONLY).`; - `Increase plan quantity to 2 using quantity control.` | See note |
| TOM_52 | 16 / 6 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Open Mobile PLP and select one rate plan first.`; - `Verify plan status changes to Selected.`; - `Observe device carousel refresh after plan selection.` | See note |
| TOM_53 | 17 / 6 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI with Sales Calculator access.`; - `Open Mobile PLP and select a rate plan first.`; - `Identify a device outside the compatible set.`; - `Attempt to select the incompatible device.` | See note |
| TOM_54 | 20 / 6 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI and open Mobile phones tab.`; - `Enter shipping suburb/postcode (for example Sydney, 2000).`; - `Observe initial stock state on a listed device.`; - `Change device storage (for example 128GB to another available capacity).` | See note |
| TOM_55 | 20 / 6 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI and open Mobile phones tab.`; - `Provide shipping postcode/suburb context.`; - `Select a device and change Colour value.`; - `Verify stock status refreshes for the changed colour SKU.` | See note |
| TOM_56 | 21 / 6 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Siebel assisted UI and open Mobile phones tab.`; - `Enter shipping suburb/postcode.`; - `Select Device A and note stock state.`; - `Change to Device B (or search and open a specific device).` | See note |
| TOM_57 | 28 / 5 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login and open Wearables tab in Mobile PLP.`; - `Enter shipping suburb/postcode.`; - `Select a wearable tile and change Colour.`; - `Verify stock state refresh after colour change.` | See note |
| TOM_58 | 28 / 5 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login and open Wearables tab.`; - `Provide shipping postcode context.`; - `Change selected wearable Case size.`; - `Verify stock state refresh occurs for updated wearable SKU.` | See note |
| TOM_59 | 28 / 5 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login and open Wearables tab.`; - `Provide delivery estimate context.`; - `Change wearable Band value.`; - `Verify stock/availability re-check occurs for changed combination.` | See note |
| TOM_60 | 28 / 5 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login and open Wearables tab.`; - `Ensure postcode/suburb context is present.`; - `Change wearable Band size (for example S/M to another available option).`; - `Verify stock state refreshes for updated wearable SKU.` | See note |
| TOM_61 | 20 / 6 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login and open Mobile PLP listing with shipping context.`; - `Trigger RTSA response with StockAvailability = Low Stock.`; - `Verify tile shows Low Stock state.`; - `Confirm low-stock indicator styling is shown.` | See note |
| TOM_62 | 20 / 5 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login and open Mobile PLP listing with shipping context.`; - `Trigger RTSA response with StockAvailability = Back Order.`; - `Verify tile displays Back-order state.`; - `Verify replenishment message and date are shown under item.` | See note |
| TOM_63 | 20 / 6 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login and open Mobile PLP listing with shipping context.`; - `Trigger RTSA response with StockAvailability = Non-Orderable.`; - `Verify item shows Out of Stock state.`; - `Attempt to proceed with that variant selection.` | See note |
| TOM_64 | 18 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login to Mobile PLP and stay on device listing.`; - `Without selecting any device, attempt Check store stock path.`; - `Verify action/section is blocked or not available.`; - `Select one device tile.` | See note |
| TOM_65 | 19 / 6 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login and open Mobile phones tab.`; - `Select one device and one plan (do not clear selection).`; - `Navigate carousel forward using right arrow.`; - `Navigate back using left arrow.` | See note |
| TOM_66 | 21 / 6 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login and open Mobile phones tab.`; - `Apply Filter by brand (for example Apple).`; - `Navigate pagination forward and backward.`; - `Perform one safe navigation action (open details/return) without clearing filter.` | See note |
| TOM_67 | 19 / 6 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login and open Mobile PLP in plan-first mode.`; - `Select more than one eligible rate plan.`; - `Verify each selected rate plan is added under separate service rows.`; - `Confirm service rows are independently editable.` | See note |
| TOM_68 | 28 / 6 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login and open Mobile PLP with no device and no plan selected.`; - `Click Wearables tab and attempt selection.`; - `Verify prerequisite validation is shown and progression is blocked.`; - `Select valid device and plan.` | See note |
| TOM_69 | 28 / 6 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login and open Mobile PLP with no device and no plan selected.`; - `Click Accessories tab and attempt selection.`; - `Verify prerequisite validation appears above tabs.`; - `Select valid device and plan.` | See note |
| TOM_70 | 20 / 6 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login and open Mobile PLP.`; - `Select a plan only and attempt to add/select device care.`; - `Verify device care selection is blocked without device.`; - `Select a compatible device.` | See note |
| TOM_71 | 35 / 7 | + `Open {{ENV_URL}}.`; + `Enter {{ENV_USERNAME}} in User ID.`; + `Enter {{ENV_PASSWORD}} in Password.`; + `Click Login.`; - `Login and build a quote with device, plan, wearable, accessory, and optional device care.`; - `Open Search all quotes and locate saved quote (status Quote Submitted / Quote In Progress as applicable).`; - `Click Resume Quote.`; - `Verify resume opens device/plan listing page for same quote context.` | Same quote-search label limitation as TOM_39. |

### 3.2 Post_Verification differences in exact message literals

| TOM | Generated literal(s) | Benchmark literal(s) | Resolution |
|---|---|---|---|
| TOM_01 | `Bundle and save calculation is completed.`; `Cart updated` | - | See section 3.3 |
| TOM_05 | `Changes have been made to your order successfully.` | - | HLD Section 4.1.4 gives 'Please select plan.' when a device has no plan; the profile/reference also lists a different no-plan message. |
| TOM_09 | `Service added to cart.` | - | See section 3.3 |
| TOM_10 | `Cart updated`; `Changes have been made to your order successfully.` | - | See section 3.3 |
| TOM_15 | `Cart updated` | - | See section 3.3 |
| TOM_17 | `Cart updated` | - | See section 3.3 |
| TOM_24 | `Cart updated`; `Stock availability and/or Estimated Shipment Date (ESD) check failed. Please check stock and/or ESD manually and raise a Siebel Support ticket if you continue to receive this error.` | `Stock availability and/or Estimated Shipment Date check failed...` | The complete HLD warning text is used instead of the abbreviated profile/reference text. |
| TOM_33 | `Some items in your cart need final values to be calculated before proceeding. Please click Calculate Bundle & Save to update pricing and proceed.`; `Values not updated` | `Go back` | The complete Values not updated popup title and message are used rather than the abbreviated reference wording. |
| TOM_34 | `Some items in your cart need final values to be calculated before proceeding. Please click Calculate Bundle & Save to update pricing and proceed.`; `Values not updated` | - | Same complete popup text decision as TOM_33. |
| TOM_35 | `You are editing New service 1` | - | See section 3.3 |
| TOM_37 | `Bundle and save calculation is completed.` | - | See section 3.3 |
| TOM_38 | `Bundle and save calculation is completed.` | - | See section 3.3 |
| TOM_45 | `Maximum of 5 wearables only allowed. Please select less wearables.` | - | The exact maximum-wearables message is taken from HLD Section 4.1.4; the reference only describes a validation message. |
| TOM_47 | `Please select less Accessories and refer the customer to a store to purchase any additional accessories outright.` | - | The exact maximum-accessories message is taken from HLD Section 4.1.4; the reference only describes a validation message. |
| TOM_67 | `Cart updated` | - | See section 3.3 |

### 3.3 Material scenario differences

| # | TOM | Difference | Basis / decision |
|---|---|---|---|
| 1 | TOM_04, TOM_05 | The generated no-plan messages follow the two HLD cases; the profile/reference message catalogue supplies a different phrase for the no-selection case. | HLD Section 4.1.4 distinguishes no selections from device-without-plan. The competing profile/reference literal is not corroborated there; owner confirmation is needed. |
| 2 | TOM_68, TOM_69 | The profile/reference associates a validation with a selection attempt on Wearables/Accessories; the HLD validation table describes validation when those tabs are selected with no device/plan. | The generated sequences preserve the profile inventory; the trigger wording should be confirmed against the intended HLD UI flow. |
| 3 | TOM_17 | The benchmark expects the device order to change after selecting Most popular; the generated verification does not assert an ordering result. | HLD Mobile Phones says the Most Popular sorting method was still under discussion. |
| 4 | TOM_06 | The benchmark expects plan/device lists and counts to return to a prior state after Clear selection; that side effect is not stated in the supplied catalog. | Only the selected-state result is asserted. |
| 5 | TOM_20 | The benchmark expects Other to restore a mixed-brand list; the generated steps select Other without asserting an unspecified filter result. | The catalog identifies the filter control but does not define the Other option's result. |
| 6 | TOM_21, TOM_64 | The suite does not assert a product code in the store-stock panel. | HLD describes product code and postcode as inputs to the stock lookup; the supplied catalog does not establish that the code is displayed in the panel. |
| 7 | TOM_54-TOM_60 | Assertions are limited to visible stock/status results and do not claim that a particular API call occurred. | The profile and catalog describe UI outcomes; implementation-level calls are not asserted. |
| 8 | TOM_61, TOM_62 | The suite records the visible Low Stock/Back-order outcome without asserting whether Add to cart succeeds. | The supplied catalog/HLD does not define Add to cart behavior for these states. |
| 9 | TOM_23, TOM_63 | The profile/reference expects no service row for a Non-Orderable device, but the HLD describes the status/message without explicitly specifying that cart outcome. | Retained as profile intent and flagged for confirmation. |
| 10 | TOM_24 | The warning is expected below the device tiles, and no persistence after Clear selection is asserted. | HLD Section 4.1.4 places the stock-check warning beneath the relevant product category. |
| 11 | TOM_39, TOM_71 | The suite does not assert a quote status or a cart-update banner after resume/save. | Those outcomes are not established for these actions by the supplied catalog. |
| 12 | TOM_01 | The shell and category-tab assertions are included; sample coverage values are not asserted for the runtime-selected address. | Figma coverage values belong to a sample address, not the address token used by this journey. |
| 13 | TOM_02, TOM_25, TOM_46 | Visible sort/filter and product attributes are asserted where the catalog identifies them. | These are UI-content checks from the scoped catalog. |
| 14 | TOM_14, TOM_15, TOM_18, TOM_29, TOM_31, TOM_39, TOM_71 | Order steps differ from the benchmark. | The expanded profile sequences and atomic-step rules take precedence over benchmark shorthand. |
| 15 | TOM_32, TOM_40, TOM_42 | The profile sequences omit some product options that other service-creation paths include. | The sequences are retained as written; no missing tokens or actions were invented. |
| 16 | TOM_01 | The profile proceeds to Create order after loading the quote page. | The profile sequence is retained. The HLD identifies new-customer fulfilment as deferred, while the catalog/Figma shows the Create order action. |

### 3.4 Journey-profile mappings absent from the supplied catalog

The profile contains legacy requirement IDs, but the supplied catalog has no formal IDs. These rows remain visible in the traceability matrix as unresolved; no requirement text was inferred.

| Profile requirement ID | Referenced by TOMs |
|---|---|
| F-S1-005 | TOM_01, TOM_10 |
| F-S1-020 | TOM_01, TOM_49 |
| F-S1-040 | TOM_01 |
| F-S1-041 | TOM_01, TOM_11, TOM_12 |
| F-S1-055 | TOM_01, TOM_28, TOM_29, TOM_30, TOM_33, TOM_34, TOM_37, TOM_38, TOM_50 |
| F-S1-067 | TOM_01, TOM_06, TOM_08, TOM_13, TOM_39 |
| F-S1-074 | TOM_01, TOM_08, TOM_10, TOM_11, TOM_12, TOM_28, TOM_29, TOM_33, TOM_34, TOM_35, TOM_36 |
| F-S1-081 | TOM_01, TOM_08, TOM_09, TOM_10, TOM_15, TOM_17, TOM_22, TOM_24 |
| F-S1-082 | TOM_01, TOM_30, TOM_31, TOM_34, TOM_37 |
| H-01 | TOM_01, TOM_49 |
| H-03 | TOM_01 |
| H-44 | TOM_01, TOM_08, TOM_09, TOM_10, TOM_67 |
| H-80 | TOM_01, TOM_34, TOM_37, TOM_38 |
| F-S1-030 | TOM_02, TOM_17, TOM_18 |
| F-S1-031 | TOM_02, TOM_20 |
| F-S1-032 | TOM_02, TOM_16 |
| F-S1-033 | TOM_02 |
| F-S1-042 | TOM_02 |
| F-S1-043 | TOM_02, TOM_21 |
| F-S1-045 | TOM_02, TOM_25 |
| F-S1-046 | TOM_02, TOM_25 |
| F-S1-050 | TOM_02 |
| F-S1-051 | TOM_02, TOM_14, TOM_15 |
| F-S1-052 | TOM_02 |
| F-S1-053 | TOM_02, TOM_51 |
| F-S1-070 | TOM_02, TOM_06 |
| H-13 | TOM_02, TOM_20, TOM_66 |
| H-103 | TOM_02 |
| H-111 | TOM_02 |
| F-S1-044 | TOM_03 |
| F-S1-063 | TOM_03, TOM_06, TOM_07, TOM_13, TOM_19, TOM_52, TOM_53, TOM_65 |
| F-S1-066 | TOM_03, TOM_19, TOM_65, TOM_66 |
| H-16 | TOM_03, TOM_19, TOM_65 |
| H-112 | TOM_03 |
| M-05 | TOM_03 |
| F-S1-054 | TOM_04, TOM_05, TOM_08, TOM_13, TOM_39, TOM_50 |
| F-S1-072 | TOM_04, TOM_05, TOM_12 |
| H-60 | TOM_04, TOM_68, TOM_69 |
| H-62 | TOM_04 |
| H-65 | TOM_04 |
| M-15 | TOM_04 |
| H-61 | TOM_05 |
| H-64 | TOM_05 |
| H-66 | TOM_05 |
| F-S1-071 | TOM_06, TOM_07, TOM_13, TOM_25 |
| H-43 | TOM_06, TOM_52 |
| H-102 | TOM_06, TOM_52, TOM_53 |
| M-18 | TOM_06, TOM_13 |
| H-37 | TOM_07 |
| H-41 | TOM_07 |
| H-101 | TOM_07 |
| H-104 | TOM_07, TOM_53 |
| H-47 | TOM_10, TOM_67 |
| M-26 | TOM_11 |
| F-S1-061 | TOM_14, TOM_15 |
| H-72 | TOM_14 |
| H-93 | TOM_14 |
| H-17 | TOM_15 |
| H-18 | TOM_15 |
| F-S1-062 | TOM_16, TOM_17, TOM_20, TOM_66 |
| H-14 | TOM_16, TOM_56 |
| M-21 | TOM_16 |
| H-15 | TOM_17, TOM_18, TOM_19 |
| M-10 | TOM_17, TOM_18 |
| H-79 | TOM_18, TOM_19 |
| F-S1-064 | TOM_21, TOM_64 |
| H-22 | TOM_21, TOM_64 |
| H-94 | TOM_21, TOM_64 |
| M-14 | TOM_21, TOM_64 |
| F-S1-073 | TOM_22, TOM_54, TOM_55 |
| H-117 | TOM_22, TOM_23, TOM_54, TOM_55, TOM_56, TOM_57, TOM_58, TOM_59, TOM_60, TOM_61, TOM_62, TOM_63 |
| H-118 | TOM_22 |
| H-110 | TOM_23, TOM_24 |
| H-113 | TOM_23, TOM_24, TOM_48, TOM_61, TOM_62, TOM_63 |
| H-119 | TOM_23, TOM_54, TOM_55, TOM_63 |
| M-16 | TOM_23, TOM_61, TOM_62 |
| H-67 | TOM_24 |
| H-130 | TOM_24 |
| F-S1-065 | TOM_25, TOM_26 |
| H-30 | TOM_25 |
| H-33 | TOM_25 |
| H-34 | TOM_25 |
| H-35 | TOM_25 |
| H-39 | TOM_26 |
| M-11 | TOM_26 |
| H-71 | TOM_27 |
| H-75 | TOM_27 |
| H-82 | TOM_27 |
| H-98 | TOM_27 |
| F-S1-068 | TOM_28, TOM_29, TOM_30, TOM_31, TOM_32, TOM_33, TOM_34, TOM_37, TOM_38 |
| M-20 | TOM_28, TOM_29, TOM_30 |
| F-S1-083 | TOM_32 |
| F-S1-084 | TOM_33, TOM_34 |
| M-06 | TOM_38 |
| H-81 | TOM_39, TOM_71 |
| M-19 | TOM_39, TOM_71 |
| F-S2-001 | TOM_40, TOM_49 |
| F-S2-020 | TOM_40 |
| F-S2-030 | TOM_40 |
| F-S2-040 | TOM_40 |
| F-S2-041 | TOM_40 |
| F-S2-042 | TOM_40 |
| F-S2-060 | TOM_40, TOM_41 |
| F-S2-070 | TOM_40, TOM_41 |
| F-S2-071 | TOM_40, TOM_41 |
| H-27 | TOM_40, TOM_41 |
| H-28 | TOM_40 |
| H-29 | TOM_40 |
| F-S3-001 | TOM_42, TOM_49 |
| F-S3-020 | TOM_42 |
| F-S3-040 | TOM_42 |
| F-S3-050 | TOM_42, TOM_43, TOM_50 |
| F-S3-060 | TOM_42 |
| F-S3-071 | TOM_42, TOM_43 |
| M-01 | TOM_42, TOM_43 |
| F-S3-070 | TOM_43 |
| F-S4-001 | TOM_44, TOM_49, TOM_71 |
| F-S4-020 | TOM_44 |
| F-S4-030 | TOM_44 |
| F-S4-040 | TOM_44 |
| F-S4-041 | TOM_44 |
| F-S4-071 | TOM_44 |
| H-49 | TOM_44 |
| H-50 | TOM_44, TOM_57, TOM_58, TOM_59, TOM_60 |
| H-52 | TOM_44 |
| M-02 | TOM_44 |
| M-24 | TOM_44 |
| H-69 | TOM_45 |
| H-73 | TOM_45 |
| H-96 | TOM_45 |
| F-S5-001 | TOM_46, TOM_49, TOM_71 |
| F-S5-011 | TOM_46 |
| F-S5-020 | TOM_46 |
| F-S5-030 | TOM_46 |
| F-S5-041 | TOM_46 |
| F-S5-070 | TOM_46 |
| F-S5-071 | TOM_46 |
| H-55 | TOM_46 |
| M-22 | TOM_46 |
| H-70 | TOM_47 |
| H-74 | TOM_47 |
| H-97 | TOM_47 |
| F-S5-040 | TOM_48 |
| F-S5-060 | TOM_48 |
| F-S5-072 | TOM_48 |
| H-58 | TOM_48, TOM_69 |
| F-S1-060 | TOM_49, TOM_50 |
| F-S2-050 | TOM_50 |
| F-S4-050 | TOM_50 |
| F-S5-050 | TOM_50 |
| H-42 | TOM_51 |
| H-68 | TOM_51 |
| H-76 | TOM_51 |
| H-90 | TOM_51 |
| M-12 | TOM_51 |
| H-115 | TOM_54, TOM_55 |
| H-114 | TOM_56 |
| H-116 | TOM_57, TOM_58, TOM_59, TOM_60 |
| H-121 | TOM_61 |
| H-120 | TOM_62 |
| H-38 | TOM_65 |
| H-51 | TOM_68 |
| H-63 | TOM_68, TOM_69, TOM_70 |
| H-91 | TOM_68, TOM_69 |
| H-105 | TOM_68, TOM_69, TOM_71 |
| M-23 | TOM_68, TOM_69 |
| H-92 | TOM_70 |
| H-45 | TOM_71 |

## 4. Test-data readiness and run report

### 4.1 TOMs blocked by unbound test data (token registry)

| TOM | Status | Unbound tokens | Workbook READY_TO_RUN | Workbook pending parameters |
|---|---|---|---|---|
| TOM_23 | Blocked - test data | `{{SKU_NON_ORDERABLE}}` | NO | SKU_NON_ORDERABLE, STOCK_STATE_COLOUR, STOCK_STATE_STORAGE |
| TOM_24 | Blocked - test data | `{{SKU_RTSA_ERROR}}` | NO | SKU_RTSA_ERROR |
| TOM_32 | Blocked - test data | `{{DEVICE_NON_BUNDLE_STORAGE}}`, `{{DEVICE_NON_BUNDLE_TERM}}`, `{{DEVICE_NON_BUNDLE}}`, `{{PLAN_NON_BUNDLE}}` | NO | PLAN_NON_BUNDLE, DEVICE_NON_BUNDLE, DEVICE_NON_BUNDLE_STORAGE, DEVICE_NON_BUNDLE_TERM |
| TOM_45 | Blocked - test data | `{{CART_UPDATE_BUTTON}}`, `{{WEARABLE_2}}`, `{{WEARABLE_3}}`, `{{WEARABLE_4}}`, `{{WEARABLE_5}}`, `{{WEARABLE_6}}` | NO | CART_UPDATE_BUTTON |
| TOM_47 | Blocked - test data | `{{ACCESSORY_10}}`, `{{ACCESSORY_11}}`, `{{ACCESSORY_2}}`, `{{ACCESSORY_3}}`, `{{ACCESSORY_4}}`, `{{ACCESSORY_5}}`, `{{ACCESSORY_6}}`, `{{ACCESSORY_7}}`, `{{ACCESSORY_8}}`, `{{ACCESSORY_9}}`, `{{CART_UPDATE_BUTTON}}` | NO | CART_UPDATE_BUTTON |
| TOM_48 | Blocked - test data | `{{CART_UPDATE_BUTTON}}` | NO | CART_UPDATE_BUTTON |
| TOM_53 | Blocked - test data | `{{DEVICE_INCOMPATIBLE_WITH_PLAN_1}}` | NO | DEVICE_INCOMPATIBLE_WITH_PLAN_1 |
| TOM_57 | Blocked - test data | `{{WEARABLE_1_COLOUR_ALT}}` | NO | WEARABLE_1_COLOUR_ALT |
| TOM_58 | Blocked - test data | `{{WEARABLE_1_CASE_SIZE_ALT}}` | NO | WEARABLE_1_CASE_SIZE_ALT |
| TOM_59 | Blocked - test data | `{{WEARABLE_1_BAND_ALT}}` | NO | WEARABLE_1_BAND_ALT |
| TOM_60 | Blocked - test data | `{{WEARABLE_1_BAND_SIZE_ALT}}` | NO | WEARABLE_1_BAND_SIZE_ALT |
| TOM_61 | Blocked - test data | `{{SKU_LOW_STOCK}}` | NO | SKU_LOW_STOCK |
| TOM_62 | Blocked - test data | `{{SKU_BACKORDER}}` | NO | SKU_BACKORDER |
| TOM_63 | Blocked - test data | `{{SKU_NON_ORDERABLE}}` | NO | SKU_NON_ORDERABLE |
| TOM_71 | Blocked - test data | `{{CART_UPDATE_BUTTON}}` | NO | CART_UPDATE_BUTTON |

Registry vs workbook readiness disagreement: TOM_42 (registry Ready, workbook READY_TO_RUN=NO); TOM_43 (registry Ready, workbook READY_TO_RUN=NO).

Values for these tokens were **not** guessed; tokens are emitted unresolved and must be bound by the test-data owner.

### 4.2 Unbound tokens

| Token | Registry class | Registry status | Used in TOMs |
|---|---|---|---|
| `{{SKU_NON_ORDERABLE}}` | FORCED_STATE | Unbound | 23, 63 |
| `{{SKU_RTSA_ERROR}}` | FORCED_STATE | Unbound | 24 |
| `{{DEVICE_NON_BUNDLE_STORAGE}}` | FORCED_STATE | Unbound | 32 |
| `{{DEVICE_NON_BUNDLE_TERM}}` | FORCED_STATE | Unbound | 32 |
| `{{DEVICE_NON_BUNDLE}}` | FORCED_STATE | Unbound | 32 |
| `{{PLAN_NON_BUNDLE}}` | FORCED_STATE | Unbound | 32 |
| `{{CART_UPDATE_BUTTON}}` | FIXED | Unbound - unconfirmed control | 45, 47, 48, 71 |
| `{{WEARABLE_2}}` | FIXED | Unbound | 45 |
| `{{WEARABLE_3}}` | FIXED | Unbound | 45 |
| `{{WEARABLE_4}}` | FIXED | Unbound | 45 |
| `{{WEARABLE_5}}` | FIXED | Unbound | 45 |
| `{{WEARABLE_6}}` | FIXED | Unbound | 45 |
| `{{ACCESSORY_10}}` | FIXED | Unbound | 47 |
| `{{ACCESSORY_11}}` | FIXED | Unbound | 47 |
| `{{ACCESSORY_2}}` | FIXED | Unbound | 47 |
| `{{ACCESSORY_3}}` | FIXED | Unbound | 47 |
| `{{ACCESSORY_4}}` | FIXED | Unbound | 47 |
| `{{ACCESSORY_5}}` | FIXED | Unbound | 47 |
| `{{ACCESSORY_6}}` | FIXED | Unbound | 47 |
| `{{ACCESSORY_7}}` | FIXED | Unbound | 47 |
| `{{ACCESSORY_8}}` | FIXED | Unbound | 47 |
| `{{ACCESSORY_9}}` | FIXED | Unbound | 47 |
| `{{DEVICE_INCOMPATIBLE_WITH_PLAN_1}}` | FORCED_STATE | Unbound | 53 |
| `{{WEARABLE_1_COLOUR_ALT}}` | FIXED | Unbound | 57 |
| `{{WEARABLE_1_CASE_SIZE_ALT}}` | FIXED | Unbound | 58 |
| `{{WEARABLE_1_BAND_ALT}}` | FIXED | Unbound | 59 |
| `{{WEARABLE_1_BAND_SIZE_ALT}}` | FIXED | Unbound | 60 |
| `{{SKU_LOW_STOCK}}` | FORCED_STATE | Unbound | 61 |
| `{{SKU_BACKORDER}}` | FORCED_STATE | Unbound | 62 |

### 4.3 Runtime-bound tokens

`{{ENV_URL}}`, `{{ENV_USERNAME}}`, `{{ENV_PASSWORD}}`, `{{CUSTOMER_FIRST_NAME}}`, `{{CUSTOMER_LAST_NAME}}` resolve from `.env` at execution time (no literal values in the CSV). `{{RUNTIME_PLAN_LIST}}`, `{{RUNTIME_DEVICE_LIST}}`, `{{RUNTIME_PLAN_n}}`, `{{RUNTIME_DEVICE_n}}`, `{{RUNTIME_DEVICE_n_STORAGE}}`, `{{RUNTIME_DEVICE_n_TERM}}` (n = 3..11) are set by the execution agent in TOM_27.

### 4.4 Controls not confirmed in the catalog/Figma OCR (profile 'Unconfirmed controls')

| Control step | TOMs | Note |
|---|---|---|
| Click {{CART_UPDATE_BUTTON}}. | 45, 47, 48, 71 | The token is unbound and the exact visible button label is not confirmed by the supplied catalog. |
| Click {{REMOVE_CONFIRM_BUTTON}} in the removal confirmation dialog. | 11, 12 | The registry value is marked unconfirmed and the supplied Figma OCR does not show the confirmation dialog. |
| Click + / − on the {{PLAN_SIMO}} quantity control. | 51 | The catalog does not show the quantity control, although the HLD describes SIM-only quantity behavior. |
| Click Close on the store stock panel. | 21 | The supplied catalog does not show the expanded store-stock panel. |
| Click Close on the purchase & offer details view. | 29 | The Close control is not confirmed by the supplied Figma OCR. |
| Click the next / previous arrow on the device carousel. | 3, 19, 65, 66 | HLD describes device pagination arrows; the supplied Figma OCR does not expose their exact labels. |
| Click Search (device Search) vs Click Search in Check delivery estimate. | 16, 56 vs 23, 24, 48, 54-60 | Figma OCR lists Search more than once and does not disambiguate the controls; profile wording is retained. |
| Enter {{CUSTOMER_LAST_NAME}} in the quote search; Click Search; Click Resume Quote ... | 39, 71 | The quote-search field label is not confirmed by the supplied catalog/Figma OCR. |
| Tick / Click the Same as coverage check checkbox. | 14, 15 | The control type is not established by the supplied catalog; profile wording is retained. |

### 4.5 Registry / workbook inconsistencies to resolve

- `{{PLAN_2}}`: registry value `Large Plan Vodafone Handset MTM Plans Aug 2025`; workbook value `Vodafone Postpaid Infinite MTM July 2026`. Registry value is used per the profile resolution order.
- `{{DEVICE_2}}`: registry value `iPhone 16`; workbook value `Samsung`. Registry value is used per the profile resolution order.
- `{{DEVICE_2_STORAGE}}`: registry value `256GB`; workbook value `2TB`. Registry value is used per the profile resolution order.
- `{{DEVICE_2_COLOUR}}`: registry value `Black`; workbook value `White`. Registry value is used per the profile resolution order.
- `{{DEVICE_2_TERM}}`: registry value `12 months`; workbook value `36 months`. Registry value is used per the profile resolution order.
- `{{SEARCH_KEYWORD}}`: registry value `iPhone 17`; workbook value `iPhone`. Registry value is used per the profile resolution order.
- `{{DEVICE_1_STORAGE_ALT}}`: registry value `128GB`; workbook value `512GB`. Registry value is used per the profile resolution order.
- `{{BUNDLE_1}}`: registry value `NBN + Voice Plan Bundle`; workbook value `<CONFIRM_IN_UI>`. Registry value is used per the profile resolution order. The workbook entry is a readiness placeholder, not a confirmed product value.
- Registry/workbook readiness differences: TOM_42 (registry Ready, workbook NO); TOM_43 (registry Ready, workbook NO)
- Workbook pending parameters not used by the selected profile sequences: STOCK_STATE_COLOUR, STOCK_STATE_STORAGE
- Registry SIT values take precedence over registry defaults; unresolved/unconfirmed values remain marked pending in the generated workbook.

### 4.6 Generated test-data workbook

`generated_mobile_plp_TOM_Data.xlsx` has sheets `Common_Parameters`, `TOM_Data` (972 rows = every token used by each TOM), `Parameter_Dictionary` (101 parameters), `Missing_Data` (33 rows), `Token_Crosswalk` and `TOM_Readiness` (71 rows). Values follow profile 2.3 (.env, registry SIT_Value, registry Default_Value); unbound values are shown as `<STUB_OR_DATA_TEAM>` / `<CONFIRM_IN_UI>`, never guessed.

| Parameter status | Count |
|---|---|
| READY | 64 |
| CONFLICT | 8 |
| PENDING | 28 |
| UNCONFIRMED | 1 |

`CONFLICT` = the registry value differs from the value in the supplied reference workbook (registry used, both shown in the `Parameter_Dictionary`). Parameters in conflict:

| Parameter | Registry value used | Reference workbook value |
|---|---|---|
| `PLAN_2` | Large Plan Vodafone Handset MTM Plans Aug 2025 | Vodafone Postpaid Infinite MTM July 2026 |
| `DEVICE_2` | iPhone 16 | Samsung |
| `DEVICE_2_STORAGE` | 256GB | 2TB |
| `DEVICE_2_COLOUR` | Black | White |
| `DEVICE_2_TERM` | 12 months | 36 months |
| `SEARCH_KEYWORD` | iPhone 17 | iPhone |
| `DEVICE_1_STORAGE_ALT` | 128GB | 512GB |
| `BUNDLE_1` | NBN + Voice Plan Bundle | <CONFIRM_IN_UI> |

`TOM_Readiness` in the generated workbook: 56 TOMs READY_TO_RUN=YES, 15 NO (same blocked set as 4.1); the `CONFLICT_COUNT` column shows TOMs that depend on a conflicting value, which should be reconciled before execution.

## 5. Requirements Catalog coverage

| Metric | Value |
|---|---|
| Catalog requirements discovered (synthetic IDs assigned to unnumbered source bullets) | 93 |
| Catalog requirements with formal IDs usable by the profile | 0 |
| Excluded as notes / non-UI (reason listed in 5.3) | 2 |
| Requirements with direct profile-ID traceability | 0 of 91 |
| Direct ID-based coverage | **N/A** (catalog bullets are unnumbered; see sections 3.4 and 5.2) |
| Catalog entries not linkable by profile ID | 91 |
| Missing-requirement items (M-xx) touched by a TOM | 0 of 8 |

### 5.1 Catalog requirements by category

Category counts are reported for scope visibility only; direct profile linkage is unavailable because the catalog has no formal IDs.

| Source | Category | Catalog entries | Linked by profile ID |
|---|---|---|---|
| Figma | Navigation | 3 | 0 |
| Figma | Header | 3 | 0 |
| Figma | Tabs | 5 | 0 |
| Figma | Filters | 4 | 0 |
| HLD | Filters | 1 | 0 |
| Figma | Sections | 6 | 0 |
| HLD | Sections | 2 | 0 |
| Figma | Controls | 9 | 0 |
| HLD | Controls | 2 | 0 |
| Figma | Actions | 7 | 0 |
| HLD | Actions | 1 | 0 |
| Figma | States | 4 | 0 |
| HLD | States | 4 | 0 |
| Figma | Messages | 6 | 0 |
| HLD | Messages | 1 | 0 |
| HLD | Validation Scenarios | 4 | 0 |
| HLD | Negative Scenarios | 3 | 0 |
| HLD | Boundary Scenarios | 4 | 0 |
| HLD | Business Rules | 5 | 0 |
| HLD | Restrictions | 2 | 0 |
| HLD | Limits | 3 | 0 |
| HLD | Eligibility Rules | 2 | 0 |
| HLD | Compatibility Rules | 2 | 0 |
| HLD | RTSA Rules | 2 | 0 |
| HLD | Stock Rules | 2 | 0 |
| HLD | Warning Messages | 1 | 0 |
| Figma | Success Messages | 3 | 0 |

### 5.2 Uncovered requirements

These catalog entries cannot be linked by ID to the profile mappings because the catalog contains no formal IDs. This is a traceability gap, not evidence that the behaviors are untested. No extra TOMs were added because the selected profile/reference inventory is fixed at 71 cases.

| ID | Source | Section | Requirement |
|---|---|---|---|
| CAT-F-001 | Figma | Screen 1 - Mobile PLP / Navigation | The Sales calculator is the named page header. |
| CAT-F-002 | Figma | Screen 1 - Mobile PLP / Navigation | The visible application navigation includes Service request, Customer accounts, Assets, CVP operations, Mobile, and Coverage check. |
| CAT-F-003 | Figma | Screen 1 - Mobile PLP / Navigation | The new-customer flow provides Add new service with Mobile and Fixed choices before the product listing; this catalog covers the Mobile PLP path. |
| CAT-F-004 | Figma | Screen 1 - Mobile PLP / Header | Sales calculator. |
| CAT-F-005 | Figma | Screen 1 - Mobile PLP / Header | Quote details show Name and Quote number. |
| CAT-F-006 | Figma | Screen 1 - Mobile PLP / Header | The initial New services area displays No new services added. |
| CAT-F-007 | Figma | Screen 1 - Mobile PLP / Tabs | Mobile phones. |
| CAT-F-008 | Figma | Screen 1 - Mobile PLP / Tabs | Tablets & MBB. |
| CAT-F-009 | Figma | Screen 1 - Mobile PLP / Tabs | Bundles. |
| CAT-F-010 | Figma | Screen 1 - Mobile PLP / Tabs | Wearables. |
| CAT-F-011 | Figma | Screen 1 - Mobile PLP / Tabs | Accessories. |
| CAT-F-012 | Figma | Screen 1 - Mobile PLP / Filters | Sort by, with Most popular shown in the Mobile PLP state. |
| CAT-F-013 | Figma | Screen 1 - Mobile PLP / Filters | Filter by brand. |
| CAT-F-014 | Figma | Screen 1 - Mobile PLP / Filters | Filter by vendor and Show all are visible for Wearables and Accessories. |
| CAT-F-015 | Figma | Screen 1 - Mobile PLP / Filters | APP payment term is visible for Accessories. |
| CAT-H-001 | HLD | Screen 1 - Mobile PLP / Filters | The Mobile phones and Tablets & MBB sort values are Most Popular, Latest Release, Price (High), and Price (Low). |
| CAT-F-016 | Figma | Screen 1 - Mobile PLP / Sections | Mobile phone and tablet/MBB product cards show Brand name, Product name, In stock, From, Storage, Colour, Payment term, and Device care. |
| CAT-F-017 | Figma | Screen 1 - Mobile PLP / Sections | Mobile phone plan information includes Plan name, Contract type, Critical information summary, and Rates and charges. |
| CAT-F-018 | Figma | Screen 1 - Mobile PLP / Sections | Wearables product information includes Brand name, Product name, In stock, From, Colour, Case size, Band, Band size, Payment term, Device care, and Vendor. |
| CAT-F-019 | Figma | Screen 1 - Mobile PLP / Sections | Accessories product information includes Brand name, Product name, In stock, From, Model, Payment term, APP payment term, Estimated delivery date, Product code, and RRP inc. GST. |
| CAT-F-020 | Figma | Screen 1 - Mobile PLP / Sections | The PLP includes a price summary with Due today, Next expected monthly bill, Recurring charges, One time charges, and Total. |
| CAT-F-021 | Figma | Screen 1 - Mobile PLP / Sections | The Wearables and Accessories cards can display a no image available note. |
| CAT-H-002 | HLD | Screen 1 - Mobile PLP / Sections | Wearable product data is sourced from the Secondary Devices offer matrix and includes full name, RRP inc. GST, and Make. |
| CAT-H-003 | HLD | Screen 1 - Mobile PLP / Sections | Accessory product data is sourced from the Accessory Matrix and includes full name and RRP inc. GST. |
| CAT-F-022 | Figma | Screen 1 - Mobile PLP / Controls | Search. |
| CAT-F-023 | Figma | Screen 1 - Mobile PLP / Controls | Check delivery estimate with Suburb or postcode and a Search action. |
| CAT-F-024 | Figma | Screen 1 - Mobile PLP / Controls | Search all quotes is visible in the application navigation. |
| CAT-F-025 | Figma | Screen 1 - Mobile PLP / Controls | Suburb or postcode. |
| CAT-F-026 | Figma | Screen 1 - Mobile PLP / Controls | Same as coverage check. |
| CAT-F-027 | Figma | Screen 1 - Mobile PLP / Controls | Sort by and Filter by brand. |
| CAT-F-028 | Figma | Screen 1 - Mobile PLP / Controls | Wearables and Accessories expose Filter by vendor and Show all. |
| CAT-F-029 | Figma | Screen 1 - Mobile PLP / Controls | Accessories expose APP payment term. |
| CAT-F-030 | Figma | Screen 1 - Mobile PLP / Controls | Product cards expose selection controls and product-option values such as Storage, Colour, Payment term, Case size, Band, and Band size where applicable. |
| CAT-H-004 | HLD | Screen 1 - Mobile PLP / Controls | If Same as coverage check is selected, the suburb, postcode, and state are populated from the coverage-check address. |
| CAT-H-005 | HLD | Screen 1 - Mobile PLP / Controls | Same as coverage check is disabled if a service qualification check has not been performed. |
| CAT-F-031 | Figma | Screen 1 - Mobile PLP / Actions | Search for a product. |
| CAT-F-032 | Figma | Screen 1 - Mobile PLP / Actions | Select a product or product option. |
| CAT-F-033 | Figma | Screen 1 - Mobile PLP / Actions | Add to cart. |
| CAT-F-034 | Figma | Screen 1 - Mobile PLP / Actions | Add new service. |
| CAT-F-035 | Figma | Screen 1 - Mobile PLP / Actions | Clear selection. |
| CAT-F-036 | Figma | Screen 1 - Mobile PLP / Actions | Save quote and exit. |
| CAT-F-037 | Figma | Screen 1 - Mobile PLP / Actions | Check store stock. |
| CAT-H-006 | HLD | Screen 1 - Mobile PLP / Actions | Selecting a device or rate plan marks it Selected; it is not added to the cart until Add to cart is selected. |
| CAT-F-038 | Figma | Screen 1 - Mobile PLP / States | Product cards show In stock and Selected states. |
| CAT-F-039 | Figma | Screen 1 - Mobile PLP / States | The quote can show No new services added before selection, then a New service row after a successful add. |
| CAT-F-040 | Figma | Screen 1 - Mobile PLP / States | A Service added to cart notification is shown during the add flow; the cart-updated state remains on the Sales Calculator. |
| CAT-F-041 | Figma | Screen 1 - Mobile PLP / States | Accessories can show 0 item selected. |
| CAT-H-007 | HLD | Screen 1 - Mobile PLP / States | Selecting a device first refreshes the rate-plan list to show compatible plans. |
| CAT-H-008 | HLD | Screen 1 - Mobile PLP / States | Selecting a rate plan first refreshes the device list to show compatible devices. |
| CAT-H-009 | HLD | Screen 1 - Mobile PLP / States | A SIM-only rate plan exposes a quantity control. If its quantity is greater than one, a device cannot be selected. |
| CAT-H-010 | HLD | Screen 1 - Mobile PLP / States | Selecting Add to cart adds the selected device and rate plan under a service/MSISDN. If multiple rate plans are selected, each is added under a separate service. |
| CAT-F-042 | Figma | Screen 1 - Mobile PLP / Messages | 0 item selected. |
| CAT-F-043 | Figma | Screen 1 - Mobile PLP / Messages | "Service added to cart." |
| CAT-F-044 | Figma | Screen 1 - Mobile PLP / Messages | "Cart updated. Changes have been made to your order successfully. Select a new item below, edit another service or click Create quote or Create order to continue." |
| CAT-F-045 | Figma | Screen 1 - Mobile PLP / Messages | "Values not updated. Some items in your cart need final values to be calculated before proceeding. Please click Calculate Bundle & Save to update pricing and proceed." |
| CAT-F-046 | Figma | Screen 1 - Mobile PLP / Messages | "Bundle and save calculation is completed." |
| CAT-F-047 | Figma | Screen 1 - Mobile PLP / Messages | "The items in your cart are not eligible for bundle and save." |
| CAT-H-011 | HLD | Screen 1 - Mobile PLP / Messages | The scoped HLD validation and warning messages are listed under HLD Enrichments. |
| CAT-H-013 | HLD | HLD Enrichments / Validation Scenarios | When neither a device nor rate plan is selected and Add to cart is selected, show: "Please select plan or device." |
| CAT-H-014 | HLD | HLD Enrichments / Validation Scenarios | When a device is selected without a rate plan and Add to cart is selected, show: "Please select plan." |
| CAT-H-015 | HLD | HLD Enrichments / Validation Scenarios | For a customer with a non-Australian/New Zealand passport, compare the remaining visa expiry months with each newly purchased device, secondary-device, accessory, and rate-plan term during Add to cart |
| CAT-H-016 | HLD | HLD Enrichments / Validation Scenarios | When visa expiry limits the term, show the matching message: |
| CAT-H-017 | HLD | HLD Enrichments / Negative Scenarios | Add to cart is rejected when both a device and a rate plan are unselected; the validation is "Please select plan or device." |
| CAT-H-018 | HLD | HLD Enrichments / Negative Scenarios | Add to cart is rejected when a device is selected without a rate plan; the validation is "Please select plan." |
| CAT-H-019 | HLD | HLD Enrichments / Negative Scenarios | A device cannot be selected while a SIM-only plan quantity is greater than one. |
| CAT-H-020 | HLD | HLD Enrichments / Boundary Scenarios | A service can contain up to five wearables; adding more than five is rejected. |
| CAT-H-021 | HLD | HLD Enrichments / Boundary Scenarios | A service can contain up to ten accessories; adding more than ten is rejected. |
| CAT-H-022 | HLD | HLD Enrichments / Boundary Scenarios | A quote can contain up to ten services; adding more than ten is rejected. |
| CAT-H-023 | HLD | HLD Enrichments / Boundary Scenarios | A SIM-only plan quantity greater than one prevents device selection. |
| CAT-H-024 | HLD | HLD Enrichments / Business Rules | The default device-and-plan view lists distinct Voice mobile phones and distinct mobile rate plans and SIM-only plans. |
| CAT-H-025 | HLD | HLD Enrichments / Business Rules | Selecting a device first changes the compatible rate plans shown; selecting a rate plan first changes the compatible devices shown. |
| CAT-H-026 | HLD | HLD Enrichments / Business Rules | A selected device and rate plan are added to the cart only when Add to cart is selected. |
| CAT-H-027 | HLD | HLD Enrichments / Business Rules | Each selected rate plan is added under a separate service when multiple rate plans are selected. |
| CAT-H-028 | HLD | HLD Enrichments / Business Rules | Mobile phones are filtered by Plan Type = Voice; Tablets & MBB are filtered by Plan Type = MBB. |
| CAT-H-029 | HLD | HLD Enrichments / Restrictions | More than five wearables per service, more than ten accessories per service, or more than ten services per quote are not allowed. |
| CAT-H-030 | HLD | HLD Enrichments / Restrictions | The HLD describes only the accessory-search toggle-off scenario for this phase. |
| CAT-H-031 | HLD | HLD Enrichments / Limits | Maximum five wearables per service. |
| CAT-H-032 | HLD | HLD Enrichments / Limits | Maximum ten accessories per service. |
| CAT-H-033 | HLD | HLD Enrichments / Limits | Maximum ten services per quote. |
| CAT-H-034 | HLD | HLD Enrichments / Eligibility Rules | Mobile-phone and Tablets & MBB listings are filtered by their respective Voice and MBB plan types. |
| CAT-H-035 | HLD | HLD Enrichments / Eligibility Rules | Visa-expiry eligibility is evaluated against each newly purchased product and rate-plan term at Add to cart/Update cart. |
| CAT-H-036 | HLD | HLD Enrichments / Compatibility Rules | After a device is selected, show compatible rate plans. |
| CAT-H-037 | HLD | HLD Enrichments / Compatibility Rules | After a rate plan is selected, show compatible devices. |
| CAT-H-038 | HLD | HLD Enrichments / RTSA Rules | Refresh and display device stock status when the shipping postcode is entered, the device carousel is moved, device capacity or colour changes, or a device is searched. |
| CAT-H-039 | HLD | HLD Enrichments / RTSA Rules | A store-stock check requires a selected device and uses the device and postcode to retrieve store-stock availability. |
| CAT-H-040 | HLD | HLD Enrichments / Stock Rules | Display the returned stock status for the device options shown in the listing. |
| CAT-H-041 | HLD | HLD Enrichments / Stock Rules | When the stock check has a non-null error code other than 1001, show the stock-check warning below the relevant product category. |
| CAT-H-042 | HLD | HLD Enrichments / Warning Messages | "Stock availability and/or Estimated Shipment Date (ESD) check failed. Please check stock and/or ESD manually and raise a Siebel Support ticket if you continue to receive this error." |
| CAT-F-049 | Figma | HLD Enrichments / Success Messages | "Service added to cart." |
| CAT-F-050 | Figma | HLD Enrichments / Success Messages | "Cart updated. Changes have been made to your order successfully. Select a new item below, edit another service or click Create quote or Create order to continue." |
| CAT-F-051 | Figma | HLD Enrichments / Success Messages | "Bundle and save calculation is completed." |

### 5.3 Excluded from the coverage denominator

| ID | Reason |
|---|---|
| CAT-F-048, CAT-H-012 | Informational notes |

## 6. Quality gates

- Profile section 10 row quality gate: PASS (all generated rows passed before writing).
- TOM inventory: PASS (71 cases generated; missing/extra reference IDs are reported in section 2).
- Catalog traceability: BLOCKED (profile requirement IDs do not exist in the supplied unnumbered catalog; see section 3.4 and the traceability matrix).

## 7. Open source conflicts and assumptions

- **No-plan messages (TOM_04, TOM_05):** HLD Section 4.1.4 specifies different messages for no selections and device-without-plan. The profile/reference message catalogue includes a competing phrase for no selections. The suite follows the HLD cases; owner confirmation is needed.
- **Profile retry rule:** the profile cites 'Please select a Plan to proceed' during a retry. This differs from the HLD validation wording and is not included as an additional CSV message.
- **Truncated literals:** the profile abbreviates the RTSA warning and Values not updated popup with '...'; full text from the source is used where specified.
- **Defaults not asserted:** the suite does not infer a default payment term, colour, or runtime coverage result from sample content.
- **Stock-state outcomes:** HLD describes visible stock statuses and a warning but does not fully specify cart acceptance for every stock state; those outcomes are not invented.
- **Save/Resume status:** quote statuses are not asserted where the catalog does not define the transition result.
- **Unsupported statements kept out:** no Post_Verification bullet asserts API, payload, database, or middleware behavior.

## 8. Basis notes for profile/benchmark-only assertions

| TOM | Note |
|---|---|
| TOM_09 | Message "Service added to cart." comes from the profile literal catalogue; the supplied catalog does not associate it with the Mobile PLP action. |
| TOM_11 | Totals recalculation after removal comes from the profile worked example; the supplied catalog does not define cart recalculation after removal. |
| TOM_13 | Clear selection behavior comes from profile/reference intent; the supplied catalog does not define all Clear selection side effects. |
| TOM_23 | 'No row is added' for a Non-Orderable device is benchmark intent; the HLD defines status and message without specifying the cart result. |
| TOM_32 | Sequence omits colour and add-on steps exactly as the profile defines (no non-bundle colour/add-on tokens exist). |
| TOM_45 | Exact message text taken from HLD Section 4.1.4 row 4; the supplied catalog describes a wearable-count limit but not its message. |
| TOM_47 | Exact message text taken from HLD Section 4.1.4 row 5; the supplied catalog describes an accessory-count limit but not its message. |
| TOM_48 | Delivery location persistence in the Edit view is benchmark intent; the supplied catalog says the postcode is used for delivery-estimate behavior but does not state edit persistence. |
| TOM_61 | Low Stock Add to cart outcome is not defined in the supplied catalog/HLD; no cart result is asserted. |
| TOM_62 | Back-order Add to cart outcome is not defined in the supplied catalog/HLD; no cart result is asserted. |
| TOM_63 | 'No row is added' for a Non-Orderable device is benchmark intent; HLD describes the status and message without specifying the cart result. |
