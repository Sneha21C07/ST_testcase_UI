# J1_MPLP_Custom_Instruction_v2

> Companion data file: `test_data_tokens_template.csv` (token registry and per-environment values).

## 0) Purpose and Output
Agent 2 transforms Agent 1 markdown (`Output/Agent_1_uiux-requirements-catalog-generator/mobile_plp_flow_from_figma.md`) into **deterministic, execution-ready** Journey 1 Mobile PLP test cases.

CSV columns (unchanged): `TOM_NUM`, `User_Journey`, `TOM Description`, `Order_Steps`, `Post_Verification`.
Additional Excel output: `Output/Agent_2_uiux-test-case-generator/testcases_all.xlsx`, sheet `generated_mobile_plp_test_cases`, with columns `TOM_NUM`, `User_Journey`, `TOM Description`, `Order_Steps`, `Target Page`, `Executed`, `JSON Fetched`, `JSON Output Files`. Split each source TOM into page-specific child TOMs (`TOM_01_01`, `TOM_01_02`, etc.), one row for each Figma page visited. Give each child a page-specific journey/title and `Target Page`; include the complete numbered step prefix from login through that page so it runs independently. Category tabs remain on the Add new service page unless navigation enters a distinct Figma page. Preserve the 71 source TOMs in the CSV. Leave the three execution/evidence columns blank because generation does not execute tests or collect JSON evidence.

**Scope:** every rule applies to **every** TOM (TOM_01–TOM_71).

**Core principle:** an Execution Agent must run each TOM from a logged-out browser to the expected state using **only** the written steps, with **zero** inference.

---

## 1) Source Hierarchy

| Priority | Source | Provides |
|---|---|---|
| 1 | `test_data_tokens_template.csv` / `.env` | All test data values (via tokens) |
| 2 | HLD | Business rules, limits, stock states, validation text |
| 3 | Figma (`Siebel-reference/Figma/SSJ.md`) | Control labels, tabs, messages, screen values |
| 4 | Agent 1 markdown | Scenario intent and behaviours |
| — | `New_CSV-Template/*.csv` | **Structure only** (see 1.1) |

### 1.1 Template CSV is structure only
`New_CSV-Template/*.csv` provides only the column order, TOM IDs, `User_Journey`, `TOM Description`, and the intent of `Post_Verification`.
- **Never copy its `Order_Steps` wording.** It contains banned terms ("Observe", "Verify", "Ensure", "compatible", "Example values from SSJ.md/HLD").
- Rebuild every `Order_Steps` cell from Section 4 (setup), Section 6 (macros) and Section 7 (TOM sequences).

---

## 2) Token Strategy

### 2.1 Format
- One format only: `{{UPPER_SNAKE_CASE}}`.
- The following must **never** appear in the CSV: `{slot}`, `${ENV:KEY}`, `[[MISSING_TEST_DATA:…]]`, or literal credentials/URLs.

### 2.2 Token classes

| Class | Examples | Resolved by | Rule |
|---|---|---|---|
| `ENV` | `{{ENV_URL}}`, `{{ENV_USERNAME}}`, `{{ENV_PASSWORD}}` | `.env` only | Never written literally |
| `FIXED` | `{{PLAN_1}}`, `{{DEVICE_1}}`, `{{DEVICE_1_STORAGE}}` | `.env` → `test_data_tokens_template.csv` column for the target env | Same value across all TOMs |
| `FORCED_STATE` | `{{SKU_LOW_STOCK}}`, `{{DEVICE_INCOMPATIBLE_WITH_PLAN_1}}` | `test_data_tokens_template.csv` | Unresolved → TOM status **Blocked – test data** |
| `RUNTIME` | `{{RUNTIME_PLAN_3}}`, `{{RUNTIME_DEVICE_3}}` | Set by `MACRO_PICK_SERVICE(n)` during execution | Reused later in the same TOM only |
| Messages | `"Cart updated"` | — | **Always literal text, never a token** |
| UI labels | `Add to cart`, `Mobile phones` | — | **Always literal text, never a token** |

### 2.3 Resolution order (Execution Agent)
1. `.env`
2. `test_data_tokens_template.csv` (column for the active environment, e.g. `SIT_Value`)
3. `Default_Value` column
4. Runtime pick (Section 6.9), only for `FIXED` device/plan tokens whose value is not displayed, and only when `Runtime_Fallback = Y`.

### 2.4 Agent 2 obligations
- Use only tokens declared in `test_data_tokens_template.csv`.
- Emit the token even if it has no value; list it under **Unbound tokens** in the run report.
- A token counts as a concrete value for the ambiguity check (Section 3.1).

---

## 3) Language Rules for `Order_Steps`

### 3.1 Banned ambiguous terms
These must not appear in `Order_Steps` (case-insensitive, whole word):
`compatible`, `available`, `eligible`, `valid`, `supported`, `offered`, `suitable`, `appropriate`, `any`, `some`, `one` (as a selector), `a device`, `a plan`, `a service`, `an item`, `if applicable`, `as needed`, `when offered`, `etc.`

| BAD | GOOD |
|---|---|
| Select one compatible plan tile. | Select the {{PLAN_1}} plan tile. |
| Select an available storage option. | Select the {{DEVICE_1_STORAGE}} storage option. |
| Add Device Care when offered. | Add {{DEVICE_1_ADDON}}. |
| Enter a known device keyword in Search. | Enter {{SEARCH_KEYWORD}} in Search. |
| Click Remove service on one service row. | Click Remove service on the New service 2 row. |

`Post_Verification` and `TOM Description` may use `compatible`, `available` or `eligible` **only** to describe an HLD rule outcome (e.g. "Only plans compatible with {{DEVICE_1}} remain selectable.").

### 3.2 Banned leading verbs
`Order_Steps` lines must not start with:
`Observe`, `Verify`, `Check`, `Confirm`, `Ensure`, `Validate`, `Inspect`, `Note`, `See`, `Make sure`, `Attempt`, `Try`.

### 3.3 Banned summary phrases (anywhere in `Order_Steps`)
`Ensure … exists`, `Create multiple`, `Build a`, `Prepare a`, `Complete a valid`, `Trigger`, `Run … on`, `until count reaches`, `as before`, `repeat the above`, `Example values`, `Login and open`, `Navigate to Sales Calculator and open the Mobile PLP flow`, `Proceed with selection`, `Perform one valid action`.

### 3.4 Allowed verbs
`Open`, `Click`, `Select`, `Tick`, `Untick`, `Enter`, `Clear`, `Add`, `Wait for`, `Navigate back`, `Leave … unselected` (negative setup only), `Read … and store as` (runtime pick only), `Pick … and store as` (runtime pick only).

### 3.5 UI label whitelist
These real Figma labels contain banned words and are allowed **only** after an allowed verb:

| Label | Allowed usage |
|---|---|
| `Check store stock` | `Click Check store stock on the {{DEVICE_1}} device card.` |
| `Check delivery estimate` | `Enter {{DELIVERY_POSTCODE}} in Check delivery estimate.` |
| `Same as coverage check` | `Tick the Same as coverage check checkbox.` |
| `Coverage check` | `Wait for the Coverage check page to finish loading.` |
| `4G - Available`, `5G NSA - Not available` | `Post_Verification` only |

### 3.6 Atomicity
- One action, one control, one value per step.
- Name the control by exact UI label + control type (tile, card, button, tab, checkbox, link, drop-down, option).
- Name target objects by business identity (`New service 2`, `{{DEVICE_1}} device card`), never by position (`first row`, `a tile`).

### 3.7 Synchronisation steps
Allowed (they are actions for an Execution Agent, not checks):
- `Wait for the <page/region> to finish loading.`
- `Wait for New service <n> to be displayed in New services.`
- `Wait for the message "<exact text>" to be displayed.`

At most one wait per created object or page transition. The full expected result still goes to `Post_Verification`.

---

## 4) Mandatory Setup (every TOM)

### 4.1 SETUP (steps 1–14, verbatim)
1. Open {{ENV_URL}}.
2. Enter {{ENV_USERNAME}} in User ID.
3. Enter {{ENV_PASSWORD}} in Password.
4. Click Login.
5. Open Application Menu and click Site Map.
6. Enter {{SITEMAP_FILTER}} in the Site Map filter.
7. Click the Sales calculator link.
8. Enter {{CUSTOMER_FIRST_NAME}} in First name.
9. Enter {{CUSTOMER_LAST_NAME}} in Last name.
10. Click Enter new customer details.
11. Enter {{ADDRESS_SEARCH}} in Address lookup Search.
12. Click the address result whose text matches {{ADDRESS_RESULT_TEXT}}.
13. Wait for the Coverage check page to finish loading.
14. Click Next.

Scenario steps start at **15**. Step 5 is a single menu path and counts as one action.

### 4.2 SETUP_NO_COVERAGE (TOM_14 only)
Steps 1–10 of 4.1, then:
11. Open the Mobile phones tab.

### 4.3 Setup expectations
Setup checks go to `Post_Verification` only when the TOM tests them, e.g. `- Coverage check area shows 4G - Available, 5G - Outdoor only, 5G NSA - Not available before Next.`

---

## 5) Post_Verification Rules

### 5.1 Every removed check moves here
Any check that would have been an Observe/Verify/Confirm step becomes a `Post_Verification` bullet.

### 5.2 Format
- One expected result per bullet, starting with `- `.
- Message text exactly as in source: `- Message shown: "<exact text>".`
- Name concrete objects: `- The {{DEVICE_1}} device card shows Selected.`
- Order: **UI feedback → data/state change → context continuity**.
- At least one bullet per layer unless the layer does not apply.
- Banned weak wording: "works as expected", "behaves correctly", "is correct", "as applicable".

### 5.3 Literal message catalogue

| Key | Exact text | Source |
|---|---|---|
| MSG_NO_PLAN | Please select a Plan to proceed | HLD / reference |
| MSG_CART_UPDATED | Cart updated | Figma |
| MSG_CART_SUCCESS | Changes have been made to your order successfully. | Figma |
| MSG_SERVICE_ADDED | Service added to cart. | Figma |
| MSG_BUNDLE_DONE | Bundle and save calculation is completed. | Figma |
| MSG_BUNDLE_NOT_ELIGIBLE | The items in your cart are not eligible for bundle and save. | Figma |
| MSG_VALUES_NOT_UPDATED | Values not updated... Please click Calculate Bundle & Save to update pricing and proceed. | Figma |
| MSG_MAX_SERVICES | Adding more than 10 services into a quote is not allowed. | HLD |
| MSG_SELECT_OTHER_VARIANT | Please select another colour/storage option | HLD |
| MSG_RTSA_ERROR | Stock availability and/or Estimated Shipment Date (ESD) check failed... | HLD |
| MSG_PLAN_OR_DEVICE | Please select plan or device. | HLD |
| MSG_BACKORDER | Device will ship from (replenishment date) | HLD |

Keys are for this file only. The CSV always contains the exact text.

---

## 6) Business Action Macros
Macros are **always expanded in full** in `Order_Steps`. Macro names never appear in the CSV.

### 6.1 CREATE_SERVICE_1
1. Select the {{PLAN_1}} plan tile.
2. Open the {{DEVICE_1}} device card.
3. Select the {{DEVICE_1_STORAGE}} storage option.
4. Select the {{DEVICE_1_COLOUR}} colour option.
5. Select the {{DEVICE_1_TERM}} payment term.
6. Add {{DEVICE_1_ADDON}}.
7. Click Add to cart.
8. Wait for New service 1 to be displayed in New services.

### 6.2 CREATE_SERVICE_2 (requires CREATE_SERVICE_1)
1. Click Add new service.
2. Select the {{PLAN_2}} plan tile.
3. Open the {{DEVICE_2}} device card.
4. Select the {{DEVICE_2_STORAGE}} storage option.
5. Select the {{DEVICE_2_COLOUR}} colour option.
6. Select the {{DEVICE_2_TERM}} payment term.
7. Select {{DEVICE_2_ADDON}} in Device care.
8. Click Add to cart.
9. Wait for New service 2 to be displayed in New services.

### 6.3 REMOVE_SERVICE(n) (requires New service n)
1. Click Remove service on the New service n row.
2. Click {{REMOVE_CONFIRM_BUTTON}} in the removal confirmation dialog.
3. Wait for New services to finish refreshing.

### 6.4 REMOVE_ALL_SERVICES (requires at least New service 1 and New service 2)
1. Click Remove all new services.
2. Click {{REMOVE_CONFIRM_BUTTON}} in the removal confirmation dialog.
3. Wait for New services to finish refreshing.

### 6.5 CALCULATE (requires at least New service 1)
1. Click Calculate Bundle & Save.
2. Wait for the message "Bundle and save calculation is completed." to be displayed.

### 6.6 CREATE_QUOTE (requires CREATE_SERVICE_1 + CALCULATE)
1. Click Create quote.
2. Wait for the quote page to finish loading.

### 6.7 CREATE_ORDER (requires CREATE_SERVICE_1 + CALCULATE)
1. Click Create order.
2. Wait for the order page to finish loading.

### 6.8 EDIT_SERVICE_STORAGE(n) (requires New service n)
1. Click Edit on the New service n row.
2. Wait for the edit page header "You are editing New service n" to be displayed.
3. Select the {{DEVICE_1_STORAGE_ALT}} storage option.
4. Click Save and add to cart.
5. Wait for New service n to be displayed in New services.

### 6.9 PICK_SERVICE(n) (runtime catalogue selection; requires New service n−1)
Used only where Section 7 says `PICK(n)`, or as a fallback when a `FIXED` device/plan is not displayed and its `Runtime_Fallback = Y`.
1. Click Add new service.
2. Read the names of all plan tiles displayed on the Mobile phones tab and store them as `{{RUNTIME_PLAN_LIST}}`.
3. Pick a random entry from `{{RUNTIME_PLAN_LIST}}` and store it as `{{RUNTIME_PLAN_n}}`.
4. Select the {{RUNTIME_PLAN_n}} plan tile.
5. Read the names of all device cards that show In stock and an enabled Select button, and store them as `{{RUNTIME_DEVICE_LIST}}`.
6. Pick a random entry from `{{RUNTIME_DEVICE_LIST}}` and store it as `{{RUNTIME_DEVICE_n}}`.
7. Open the {{RUNTIME_DEVICE_n}} device card.
8. Pick the first storage option displayed on {{RUNTIME_DEVICE_n}}, select it and store it as `{{RUNTIME_DEVICE_n_STORAGE}}`.
9. Pick the first payment term displayed, select it and store it as `{{RUNTIME_DEVICE_n_TERM}}`.
10. Click Add to cart.
11. Wait for New service n to be displayed in New services.

**PICK rules**
- `FIXED` tokens always win. Picks are used only where specified.
- The device list is read **after** the plan is selected (it refreshes on plan selection).
- If Add to cart shows "Please select a Plan to proceed" or a compatibility error, repeat steps 2–10 with a different combination. Allow at most 3 attempts, then fail the TOM. A failed combination is never reused.
- Never pick a plan + device + storage combination already present in New services.
- The Execution Agent logs every stored `RUNTIME_*` value. `Post_Verification` refers to the same tokens.

### 6.10 Dependency rule
A macro's prerequisites must appear earlier in the same TOM. Any step or `Post_Verification` bullet that refers to New service n, a quote or an order is invalid unless its creating macro appears before it.

---

## 7) TOM Sequences (after SETUP)
Abbreviations: `CS1` = 6.1, `CS2` = 6.2, `RS(n)` = 6.3, `RSA` = 6.4, `CALC` = 6.5, `CQ` = 6.6, `CO` = 6.7, `EDIT(n)` = 6.8, `PICK(n)` = 6.9, `MP` = "Open the Mobile phones tab." Each arrow is one or more fully written atomic steps.

| TOM | Order_Steps sequence after SETUP |
|---|---|
| 01 | MP → CS1 → CALC → CQ → CO |
| 02 | MP → Open Filter by brand drop-down → Select {{BRAND_FILTER}} option |
| 03 | MP → Click Select on {{DEVICE_1}} device card → Click the next arrow on the device carousel → Click the previous arrow on the device carousel |
| 04 | MP → Leave all device cards unselected → Leave all plan tiles unselected → Click Add to cart |
| 05 | MP → Open {{DEVICE_1}} device card → Select {{DEVICE_1_STORAGE}} → Select {{DEVICE_1_COLOUR}} → Select {{DEVICE_1_TERM}} → Leave all plan tiles unselected → Click Add to cart |
| 06 | MP → Select {{PLAN_1}} plan tile → Click Clear selection |
| 07 | MP → Open {{DEVICE_1}} device card → Select {{DEVICE_1_STORAGE}} → Select {{DEVICE_1_COLOUR}} → Select {{DEVICE_1_TERM}} → Select {{PLAN_1}} plan tile |
| 08 | MP → CS1 |
| 09 | MP → CS1 (without its final wait step; the toast is the subject) |
| 10 | MP → CS1 → CS2 |
| 11 | MP → CS1 → CS2 → RS(2) |
| 12 | MP → CS1 → CS2 → RSA |
| 13 | MP → Select {{PLAN_1}} plan tile → Open {{DEVICE_1}} device card → Select {{DEVICE_1_STORAGE}} → Click Clear selection |
| 14 | SETUP_NO_COVERAGE → Click the Same as coverage check checkbox |
| 15 | MP → Tick the Same as coverage check checkbox → CS1 |
| 16 | MP → Enter {{SEARCH_KEYWORD}} in Search → Click Search → Clear Search → Click Search |
| 17 | MP → Open Sort by drop-down → Select Most popular → CS1 |
| 18 | MP → Open Sort by → Select Price High → Open Sort by → Select Most popular → Open Sort by → Select Price High |
| 19 | MP → Open Sort by → Select Price Low → Click Select on {{DEVICE_1}} device card → Click next arrow → Click previous arrow |
| 20 | MP → Open Filter by brand → Select {{BRAND_FILTER}} → Open Filter by brand → Select {{BRAND_FILTER_2}} → Open Filter by brand → Select Other |
| 21 | MP → Click Select on {{DEVICE_1}} device card → Click Check store stock on {{DEVICE_1}} → Click Close |
| 22 | MP → CS1 |
| 23 | MP → Enter {{DELIVERY_POSTCODE}} in Check delivery estimate → Click Search → Open {{SKU_NON_ORDERABLE}} device card → Select {{PLAN_1}} plan tile → Click Add to cart |
| 24 | MP → Enter {{DELIVERY_POSTCODE}} in Check delivery estimate → Click Search → Open {{SKU_RTSA_ERROR}} device card → Click Clear selection → CS1 |
| 25 | MP → Select {{PLAN_1}} plan tile |
| 26 | MP → Click Critical information summary on {{PLAN_1}} → Navigate back → Click Rates and charges on {{PLAN_1}} → Navigate back |
| 27 | MP → CS1 → CS2 → PICK(3) → PICK(4) → PICK(5) → PICK(6) → PICK(7) → PICK(8) → PICK(9) → PICK(10) → PICK(11) steps 1–10 only (no wait) |
| 28 | MP → CS1 → Click View purchase & offer details |
| 29 | MP → CS1 → Click View purchase & offer details → Click Close |
| 30 | MP → CS1 → CS2 → CALC |
| 31 | MP → CS1 → CS2 → CALC → Open Wearables tab → MP |
| 32 | MP → Select {{PLAN_NON_BUNDLE}} plan tile → Open {{DEVICE_NON_BUNDLE}} device card → Select {{DEVICE_NON_BUNDLE_STORAGE}} → Select {{DEVICE_NON_BUNDLE_TERM}} → Click Add to cart → Wait for New service 1 → Click Calculate Bundle & Save |
| 33 | MP → CS1 → CALC → EDIT(1) → Click Create quote → Click Go back |
| 34 | MP → CS1 → CALC → EDIT(1) → Click Create quote → Click Calculate Bundle & Save in the Values not updated popup → Wait for "Bundle and save calculation is completed." → Click Create quote |
| 35 | MP → CS1 → Click Edit on New service 1 row → Click Go back |
| 36 | MP → CS1 → Click Edit on New service 1 row → Select {{DEVICE_1_STORAGE_ALT}} → Click Cancel editing |
| 37 | MP → CS1 → CALC → CQ |
| 38 | MP → CS1 → CALC → CO |
| 39 | MP → CS1 → Click Save quote and exit → Click Search all quotes → Enter {{CUSTOMER_LAST_NAME}} in quote search → Click Search → Click Resume Quote on the latest quote row |
| 40 | Open Tablets & MBB tab → Select {{TABLET_PLAN_1}} plan tile → Open {{TABLET_1}} device card → Click Add to cart → Wait for New service 1 |
| 41 | Open Tablets & MBB tab → Select {{TABLET_PLAN_1}} plan tile → Open {{TABLET_1}} device card → Click Clear selection |
| 42 | Open Bundles tab → Click Select on {{BUNDLE_1}} → Click Add to cart → Wait for New service 1 |
| 43 | Open Bundles tab → Click Select on {{BUNDLE_1}} → Click Clear selection |
| 44 | MP → CS1 → Open Wearables tab → Click Select on {{WEARABLE_1}} |
| 45 | MP → CS1 → Open Wearables tab → Click Select on {{WEARABLE_1}} → … → Click Select on {{WEARABLE_6}} (6 separate steps) → Click {{CART_UPDATE_BUTTON}} |
| 46 | MP → CS1 → Open Accessories tab → Select {{APP_PAYMENT_TERM}} in APP payment term → Click Select on {{ACCESSORY_1}} |
| 47 | MP → CS1 → Open Accessories tab → Click Select on {{ACCESSORY_1}} → … → Click Select on {{ACCESSORY_11}} (11 separate steps) → Click {{CART_UPDATE_BUTTON}} |
| 48 | MP → CS1 → Open Accessories tab → Enter {{DELIVERY_POSTCODE}} in Check delivery estimate → Click Search → Click Select on {{ACCESSORY_1}} → Click {{CART_UPDATE_BUTTON}} → Click Edit on New service 1 row |
| 49 | MP → CS1 → Open Tablets & MBB tab → Select {{BRAND_FILTER}} → Open Bundles tab → Open Wearables tab → Select {{BRAND_FILTER}} → Open Accessories tab → Select {{BRAND_FILTER}} → MP |
| 50 | MP → Open Tablets & MBB tab → Open Bundles tab → Open Wearables tab → Open Accessories tab → MP → Open Filter by brand → Select {{BRAND_FILTER}} |
| 51 | MP → Select {{PLAN_SIMO}} plan tile → Click + on the {{PLAN_SIMO}} quantity control → Click Select on {{DEVICE_1}} device card → Click − on the {{PLAN_SIMO}} quantity control → Click Select on {{DEVICE_1}} device card |
| 52 | MP → Select {{PLAN_1}} plan tile |
| 53 | MP → Select {{PLAN_1}} plan tile → Click Select on {{DEVICE_INCOMPATIBLE_WITH_PLAN_1}} device card |
| 54 | MP → Enter {{DELIVERY_POSTCODE}} → Click Search → Open {{DEVICE_1}} device card → Select {{DEVICE_1_STORAGE}} → Select {{DEVICE_1_STORAGE_ALT}} |
| 55 | MP → Enter {{DELIVERY_POSTCODE}} → Click Search → Open {{DEVICE_1}} device card → Select {{DEVICE_1_COLOUR}} → Select {{DEVICE_1_COLOUR_ALT}} |
| 56 | MP → Enter {{DELIVERY_POSTCODE}} → Click Search → Open {{DEVICE_1}} device card → Enter {{DEVICE_2}} in Search → Click Search → Open {{DEVICE_2}} device card |
| 57 | MP → CS1 → Open Wearables tab → Enter {{DELIVERY_POSTCODE}} → Click Search → Open {{WEARABLE_1}} → Select {{WEARABLE_1_COLOUR_ALT}} colour option |
| 58 | as 57, final step: Select {{WEARABLE_1_CASE_SIZE_ALT}} case size option |
| 59 | as 57, final step: Select {{WEARABLE_1_BAND_ALT}} band option |
| 60 | as 57, final step: Select {{WEARABLE_1_BAND_SIZE_ALT}} band size option |
| 61 | MP → Enter {{DELIVERY_POSTCODE}} → Click Search → Select {{PLAN_1}} plan tile → Open {{SKU_LOW_STOCK}} device card → Click Add to cart |
| 62 | as 61 with {{SKU_BACKORDER}} |
| 63 | as 61 with {{SKU_NON_ORDERABLE}} |
| 64 | MP → Click Check store stock on {{DEVICE_1}} device card → Click Select on {{DEVICE_1}} device card → Click Check store stock on {{DEVICE_1}} device card |
| 65 | MP → Select {{PLAN_1}} plan tile → Click Select on {{DEVICE_1}} device card → Click next arrow → Click previous arrow |
| 66 | MP → Open Filter by brand → Select {{BRAND_FILTER}} → Click next arrow → Click previous arrow → Open {{DEVICE_1}} device card → Navigate back |
| 67 | MP → Select {{PLAN_1}} plan tile → Select {{PLAN_2}} plan tile → Click Add to cart → Wait for New service 2 |
| 68 | MP → Open Wearables tab → Click Select on {{WEARABLE_1}} → MP → CS1 → Open Wearables tab → Click Select on {{WEARABLE_1}} |
| 69 | MP → Open Accessories tab → Click Select on {{ACCESSORY_1}} → MP → CS1 → Open Accessories tab → Click Select on {{ACCESSORY_1}} |
| 70 | MP → Select {{PLAN_1}} plan tile → Add {{DEVICE_1_ADDON}} → Open {{DEVICE_1}} device card → Select {{DEVICE_1_STORAGE}} → Add {{DEVICE_1_ADDON}} |
| 71 | MP → CS1 → Open Wearables tab → Click Select on {{WEARABLE_1}} → Open Accessories tab → Click Select on {{ACCESSORY_1}} → Click {{CART_UPDATE_BUTTON}} → Click Save quote and exit → Click Search all quotes → Enter {{CUSTOMER_LAST_NAME}} in quote search → Click Search → Click Resume Quote on the latest quote row |

**Notes**
- "Wait for New service n" means `Wait for New service n to be displayed in New services.`
- If a control used above is not in Figma or the HLD (e.g. the confirmation dialog, quantity +/−, update-cart button), Agent 2 still emits the step and lists it under **Unconfirmed controls** in the run report. Its label stays in a token (`{{REMOVE_CONFIRM_BUTTON}}`, `{{CART_UPDATE_BUTTON}}`) until confirmed.

---

## 8) Worked Examples

### 8.1 TOM_11 – Remove service
**BAD (template):** `Ensure at least two services exist in New services.` → `Click Remove service on one service row.` → `Confirm the targeted service disappears from the list.`

**GOOD `Order_Steps`:**
1–14. SETUP (4.1)
15. Open the Mobile phones tab.
16. Select the {{PLAN_1}} plan tile.
17. Open the {{DEVICE_1}} device card.
18. Select the {{DEVICE_1_STORAGE}} storage option.
19. Select the {{DEVICE_1_COLOUR}} colour option.
20. Select the {{DEVICE_1_TERM}} payment term.
21. Add {{DEVICE_1_ADDON}}.
22. Click Add to cart.
23. Wait for New service 1 to be displayed in New services.
24. Click Add new service.
25. Select the {{PLAN_2}} plan tile.
26. Open the {{DEVICE_2}} device card.
27. Select the {{DEVICE_2_STORAGE}} storage option.
28. Select the {{DEVICE_2_COLOUR}} colour option.
29. Select the {{DEVICE_2_TERM}} payment term.
30. Select {{DEVICE_2_ADDON}} in Device care.
31. Click Add to cart.
32. Wait for New service 2 to be displayed in New services.
33. Click Remove service on the New service 2 row.
34. Click {{REMOVE_CONFIRM_BUTTON}} in the removal confirmation dialog.
35. Wait for New services to finish refreshing.

**GOOD `Post_Verification`:**
- New service 2 ({{PLAN_2}} / {{DEVICE_2}} {{DEVICE_2_STORAGE}}) is no longer displayed in New services.
- New service 1 still shows {{PLAN_1}} / {{DEVICE_1}} {{DEVICE_1_STORAGE}}.
- Recurring charges, One time charges and Total are recalculated to exclude New service 2.
- User remains on the Mobile phones tab.

### 8.2 TOM_31 – Bundle calculation completed note
**BAD (template):** `Run Calculate Bundle & Save on eligible items.` → `Observe completion note text in message area.` → `Verify calculated state remains persisted.` → `Example values from SSJ.md/HLD…`

**GOOD `Order_Steps` (after SETUP):** 15 MP → 16–23 CS1 → 24–32 CS2 → 33 Click Calculate Bundle & Save → 34 Wait for the message "Bundle and save calculation is completed." to be displayed → 35 Open the Wearables tab → 36 Open the Mobile phones tab.

**GOOD `Post_Verification`:**
- Message shown: "Bundle and save calculation is completed.".
- The message is still displayed after returning to the Mobile phones tab.
- New service 1 and New service 2 show the same Recurring charges, One time charges and Total as immediately after calculation.

### 8.3 TOM_04 – Negative (no selection)
**GOOD `Order_Steps` (after SETUP):** 15 Open the Mobile phones tab. → 16 Leave all device cards unselected. → 17 Leave all plan tiles unselected. → 18 Click Add to cart.

**GOOD `Post_Verification`:**
- Message shown: "Please select a Plan to proceed" above the listing tabs.
- No row is added to New services.
- User remains on the Mobile phones tab.

---

## 9) Generation Algorithm (Agent 2)
1. Load the TOM list (IDs, titles, descriptions) from the template CSV. Ignore its `Order_Steps`.
2. Load the token registry from `test_data_tokens_template.csv`.
3. For each TOM:
   1. Write SETUP (4.1), or SETUP_NO_COVERAGE (4.2) for TOM_14.
   2. Expand the Section 7 sequence, writing every macro out in full (Section 6).
   3. Number the steps continuously from 1.
   4. Write `Post_Verification` per Section 5, using literal messages from 5.3.
   5. Run the quality gate (Section 10). If any check fails, regenerate the row.
4. Write the CSV with `QUOTE_ALL` and UTF-8 (with BOM for Excel).
5. Write the run report: unbound tokens, unconfirmed controls, regenerated rows with the rule each broke.

---

## 10) Quality Gate (blocking)
Run on **every** row before output. Any failure means the row is regenerated. A failing row is never written.

**Order_Steps**
- [ ] Starts with SETUP 4.1 steps 1–14 verbatim (TOM_14: 4.2).
- [ ] Follows its Section 7 sequence with every macro fully expanded.
- [ ] No banned term (3.1), leading verb (3.2) or summary phrase (3.3), except whitelisted labels (3.5).
- [ ] One action per step (3.6).
- [ ] Every selection uses a declared token, never a generic word.
- [ ] Every service, quote, order, edit or removal is preceded by its creating macro (6.10).
- [ ] Every removal names the service (`New service n`) and includes the confirm and wait steps.
- [ ] Every service creation includes plan, device, storage, colour, payment term, add-on decision, Add to cart and wait.
- [ ] No `{slot}`, `${ENV:}`, `[[MISSING_TEST_DATA]]`, literal credential, or literal URL.
- [ ] No `Example values` line.

**Post_Verification**
- [ ] At least one bullet; UI → data → continuity ordering.
- [ ] Message text matches 5.3 exactly.
- [ ] Every check removed from `Order_Steps` is present.
- [ ] Objects are named by token or by `New service n`.
- [ ] No weak wording (5.2).

**Executability question (must be "yes")**
> Can an automation agent run this journey from a logged-out browser to the expected state without any additional assumption?

---

## 11) Change Log v1 → v2
| Area | v1 | v2 |
|---|---|---|
| Value format | Mixed `{slot}`, `${ENV:}`, literals, `[[MISSING_TEST_DATA]]` | `{{TOKEN}}` only + external registry CSV |
| Scope | Rules focused on TOM_01–TOM_10 | All TOM_01–TOM_71 |
| Template CSV | Implicitly copied | Structure only (1.1) |
| Setup | 9 compound steps, TOM_01–10 only | 14 atomic steps, all TOMs |
| Service creation | Missing colour; service 2 term missing | Full 8/9-step macros with colour, term, add-on, wait |
| Removal | Via Edit menu, generic confirm | Remove service on named row + `{{REMOVE_CONFIRM_BUTTON}}` + wait |
| Forced states | "Trigger …" wording | `FORCED_STATE` tokens, Blocked status if unresolved |
| Runtime selection | Slot names | `RUNTIME_*` tokens, retry and logging rules |
| Quality gate | Checklist | Blocking, with regeneration |
| Section order | 15.9 after 15.12 | Renumbered 0–11 |
