# Journey 2 Existing Customer Mobile PLP Coverage Report

## Inputs

| Role | Selected input | Treatment |
|---|---|---|
| Requirements Catalog | `Output/Agent_1_uiux-requirements-catalog-generator/j2_mobile_plp_flow_from_figma.md` | UI and business-rule evidence |
| Journey profile | `Existing_Customer_Sales_Calculator_Custom_Instruction.md` | Launch path (MSISDN, Asset, Sales Calculator, Billing Account, Coverage check) and the quote-to-order sequence for TOM_37/TOM_38 |
| Token registry | `test_data_tokens_template.csv` | Authoritative token values; four J2 tokens added as Unbound |
| Reference inventory | `Siebel-reference/CSV/generated_mobile_plp_test_cases_from_ssj_md.csv` | 71 IDs, User_Journey and TOM Description only; its steps are not product evidence |
| Reference data workbook | `New_CSV-Template/TOM_Data_globalized.xlsx` | J1 workbook; used only for conflict detection and data-request wording |
| Not used | `Siebel-reference/CSV/SSJ FULLFILLMENT_TESTCASES.xlsx` | Covers post-order fulfillment pages, not the Mobile PLP; earlier IMEI/EID assertions from it were removed |

## Results

- CSV: 71 rows, columns `TOM_NUM, User_Journey, TOM Description, Order_Steps, Post_Verification`.
- Page workbook `j2_testcases_all.xlsx` / sheet `j2_mobile_plp_test_cases`: 232 page-specific child rows; Executed, JSON Fetched and JSON Output Files left blank.
- Missing reference IDs: none. Extra IDs: none.
- Requirements discovered: 107; covered (mapped to at least one TOM): 103; coverage 96.3%.
- Data readiness: 0 Ready, 71 Blocked - test data.
- Order_Steps wording gate (banned leading verbs / ambiguous terms): PASS.
- Quality gate: **FAIL** - 4 uncovered requirements; 71 TOMs blocked by test data.

## Coverage by Category

| Category | Requirements | Covered | Uncovered | Coverage |
|---|---:|---:|---:|---:|
| Actions | 10 | 10 | 0 | 100.0% |
| Boundary Scenarios | 3 | 3 | 0 | 100.0% |
| Business Rules | 5 | 5 | 0 | 100.0% |
| Compatibility Rules | 2 | 2 | 0 | 100.0% |
| Controls | 9 | 9 | 0 | 100.0% |
| Eligibility Rules | 2 | 1 | 1 | 50.0% |
| Filters | 5 | 5 | 0 | 100.0% |
| Header | 4 | 4 | 0 | 100.0% |
| Journey | 4 | 4 | 0 | 100.0% |
| Limits | 3 | 3 | 0 | 100.0% |
| Messages | 7 | 7 | 0 | 100.0% |
| Navigation | 3 | 3 | 0 | 100.0% |
| Negative Scenarios | 3 | 3 | 0 | 100.0% |
| Notes | 2 | 2 | 0 | 100.0% |
| RTSA Rules | 2 | 2 | 0 | 100.0% |
| Restrictions | 2 | 2 | 0 | 100.0% |
| Sections | 15 | 15 | 0 | 100.0% |
| States | 8 | 8 | 0 | 100.0% |
| Stock Rules | 2 | 2 | 0 | 100.0% |
| Success Messages | 2 | 2 | 0 | 100.0% |
| Tabs | 8 | 8 | 0 | 100.0% |
| Validation Scenarios | 4 | 2 | 2 | 50.0% |
| Warning Messages | 2 | 1 | 1 | 50.0% |

## Uncovered Requirements

- H-010 [HLD] HLD Enrichments / Validation Scenarios: For a passport with a country other than Australia or New Zealand, compare remaining visa-expiry months with each newly purchased mobile, tablet, MBB, wearable, accessory, and rate-plan term during Add to cart/Update cart.
- H-011 [HLD] HLD Enrichments / Validation Scenarios: When the term exceeds remaining visa-expiry months, show the matching message for each applicable 12-, 24-, or 36-month GPP device contract, APP contract, or plan:
- H-029 [HLD] HLD Enrichments / Eligibility Rules: Visa-expiry eligibility is checked against the term of each newly purchased product and rate plan during Add to cart/Update cart.
- H-037 [HLD] HLD Enrichments / Warning Messages: When the total cost of devices, wearables, and accessories exceeds the existing customer's equipment limit, show the equipment-limit warning. The HLD's example says: "The Total Contract Amount Value $2000.00 exceeds equipment limit: $2100.00 by $100.00. Kindly add device/accessory plan within the approved limit or Check for prepayment option if available."

Visa-expiry and equipment-limit rules have no TOM in the 71-case reference inventory; adding cases would change the requested inventory, so they are reported here instead.

## Material Scenario Differences vs Reference

| TOMs | Difference |
|---|---|
| ALL | Setup replaced: J1 new-customer Site Map/address path -> Existing Customer MSISDN -> Asset -> Sales Calculator -> Billing Account -> Launch Sales Calculator -> Coverage check -> Next. |
| TOM_01 | Adds profile Section 3.1 Address Information checks (Primary/Shipping Address, Edit fields, new address fill-in via Change Address/PSMA search, Discard/Save) on Coverage check before Next. |
| ALL | Coverage check setup reads Primary Address; if it is not `{{EXISTING_PRIMARY_ADDRESS}}`, it is modified to `{{ADDRESS_SEARCH}}` via Edit, Change Address, PSMA search and Save. Only TOM_01 asserts address details in Post_Verification. |
| TOM_04, 05, 33-36, 45, 47, 54, 55, 57-60, 70, 71 | Run in Edit service mode on `{{EXISTING_POSTPAY_MSISDN}}` and use Update cart (catalog edit flow) instead of Add to cart. |
| TOM_09 | Reference expects a Service added toast; J2 catalog documents only the Cart updated message, which is asserted. |
| TOM_37, TOM_38 | Rebuilt from the Existing Customer instruction: plan, device, accessory, wearable, Add to cart, Calculate Bundle & Save, Purchase & offer details, Create quote, Quote and Summary, Create order. |
| TOM_44, TOM_46 | Reference fulfillment IMEI/EID assertions removed; only tab listing is asserted. |
| TOM_45, TOM_47, TOM_27 | Limit messages are HLD literals (also used by J1); the J2 catalog states the limits but not the text. |
| TOM_67-TOM_70 | Prerequisite/multi-plan rules are not in the J2 catalog; outcome is recorded, not asserted. |

## Profile Requirements (Section 3.1 Address Information)

| ID | Requirement | TOMs |
|---|---|---|
| P-001 | Primary Address field is displayed and shows the initial address. | ALL (TOM_01-TOM_71) |
| P-002 | Shipping Address label beside Primary Address shows "Same as primary address". | TOM_01 |
| P-003 | Shipping Address does not show "Same as primary address" when data was created without the check box (negative). | UNCOVERED |
| P-004 | Edit beside Address Information shows Primary Address, PSMA Address search field, Change Address, Manual Address check box, Shipping Address, Same as primary address check box. | TOM_01 |
| P-005 | Address Information edit mode shows Discard and Save buttons. | TOM_01 |
| P-006 | In Address Information edit mode a new address can be filled in (Change Address, PSMA Address search). | TOM_01 |

## Source Clarification Needed

- EXISTING_POSTPAY_MSISDN / EXISTING_BILLING_ACCOUNT: No existing Postpay MSISDN or associated billing account is bound in the registry.
- MSISDN_SEARCH_VIEW: The Siebel view and field used to find and drill down into the MSISDN are not specified by the instruction, Figma or catalog.
- Coverage check inputs: The Existing Customer instruction says to perform Coverage check, but its inputs/controls are not specified; steps wait for the results and click Next.
- Address Information labels: Profile Section 3.1 labels (Address Information, Primary Address, Shipping Address, PSMA Address search, Change Address, Manual Address, Same as primary address, Edit, Discard, Save) are not present in the Existing Customer Figma text; exact text/capitalisation must be confirmed in the UI.
- Address edit exit: Profile Section 3.1 does not document Discard or Save behaviour. Every TOM saves {{ADDRESS_SEARCH}} as Primary Address when it does not show {{EXISTING_PRIMARY_ADDRESS}}; this persists customer data. TOM_01 additionally fills in a new address and clicks Discard. The Change Address/PSMA search order and the address suggestion control need UI confirmation.
- Address negative case (3.1 C): Requires a separate customer whose shipping address was created without Same as primary address. Not added because the 71-case inventory must stay unchanged; tokens EXISTING_POSTPAY_MSISDN_SEPARATE_SHIPPING / EXISTING_BILLING_ACCOUNT_SEPARATE_SHIPPING are also not registered.
- Accessory / wearable add control: The control used to add an accessory or wearable is not named in the catalog; steps use Click Select on the card, matching the mobile device card.
- TOM_03: Pagination interaction and selection persistence are not fully specified.
- TOM_09: A separate Service added toast is not established by the J2 catalog.
- TOM_11: Removal confirmation control/value is not specified.
- TOM_12: Removal confirmation control/value is not specified.
- TOM_14: A no-qualification existing-customer setup is not supplied.
- TOM_16: Search term and expected results are not supplied.
- TOM_17: Most Popular ordering behavior is not specified.
- TOM_18: Price (High) ordering behavior is not fully specified.
- TOM_19: Price (Low) ordering behavior is ambiguous in the HLD.
- TOM_20: Brand-filter result expectations are not specified.
- TOM_23: Forced stock-state product fixture is not supplied.
- TOM_24: Forced RTSA-error product fixture is not supplied.
- TOM_26: The destinations of plan information links are not specified.
- TOM_27: Eleven distinct existing-customer service fixtures are not supplied.
- TOM_32: A cart/product combination that yields Not eligible is not supplied.
- TOM_33: The steps that produce Values not updated are not fully specified.
- TOM_34: The Values not updated prompt trigger is not specified.
- TOM_37: Quote and Summary page content is not specified in the catalog; only its display is asserted.
- TOM_38: The destination and completion behavior of Create order are not specified.
- TOM_39: Save/exit destination and resume route are not specified.
- TOM_40: J2 Tablets & MBB product fixtures and selection behavior are not specified.
- TOM_42: Bundle listing and selection behavior are not specified.
- TOM_43: Bundle selection reset behavior is not specified.
- TOM_44: J2 wearable-card details and selection behavior are not specified.
- TOM_45: Six wearable fixtures are not supplied.
- TOM_46: J2 accessory-card details and APP payment-term options are not specified.
- TOM_47: Eleven accessory fixtures are not supplied.
- TOM_48: Accessory delivery-estimate behavior and postcode fixture are not specified.
- TOM_49: Cross-category selection and filter behavior are not specified.
- TOM_50: Footer-action persistence across category tabs is not specified.
- TOM_51: A SIM-only plan fixture and quantity-control label are not supplied.
- TOM_53: An incompatible device fixture is not supplied.
- TOM_54: A J2 shipping postcode and device-capacity fixture are not supplied.
- TOM_55: A J2 shipping postcode and alternate-colour fixture are not supplied.
- TOM_56: A J2 shipping postcode and device-search fixture are not supplied.
- TOM_57: J2 wearable colour data is not supplied.
- TOM_58: J2 wearable case-size data is not supplied.
- TOM_59: J2 wearable band data is not supplied.
- TOM_60: J2 wearable band-size data is not supplied.
- TOM_61: A Low Stock product fixture is not supplied.
- TOM_62: A Back-order product fixture is not supplied.
- TOM_63: A Non-Orderable product fixture is not supplied.
- TOM_64: A device and store-stock postcode fixture are not supplied.
- TOM_65: Selection persistence during pagination is not specified.
- TOM_66: Brand-filter persistence during pagination is not specified.
- TOM_67: Multi-plan selection outcome is not specified in the J2 catalog.
- TOM_68: The wearable prerequisite rule is not in the J2 catalog.
- TOM_69: The accessory prerequisite rule is not in the J2 catalog.
- TOM_70: Device-care prerequisite behavior is not specified.
- TOM_71: Save/resume destination and selection persistence are not specified.

## Data Readiness

Blocked - test data (71): TOM_01, TOM_02, TOM_03, TOM_04, TOM_05, TOM_06, TOM_07, TOM_08, TOM_09, TOM_10, TOM_11, TOM_12, TOM_13, TOM_14, TOM_15, TOM_16, TOM_17, TOM_18, TOM_19, TOM_20, TOM_21, TOM_22, TOM_23, TOM_24, TOM_25, TOM_26, TOM_27, TOM_28, TOM_29, TOM_30, TOM_31, TOM_32, TOM_33, TOM_34, TOM_35, TOM_36, TOM_37, TOM_38, TOM_39, TOM_40, TOM_41, TOM_42, TOM_43, TOM_44, TOM_45, TOM_46, TOM_47, TOM_48, TOM_49, TOM_50, TOM_51, TOM_52, TOM_53, TOM_54, TOM_55, TOM_56, TOM_57, TOM_58, TOM_59, TOM_60, TOM_61, TOM_62, TOM_63, TOM_64, TOM_65, TOM_66, TOM_67, TOM_68, TOM_69, TOM_70, TOM_71.

| Parameter | Status | Value | Used by TOMs |
|---|---|---|---|
| MSISDN_SEARCH_VIEW | UNCONFIRMED | <CONFIRM_IN_UI> | 71 TOMs |
| EXISTING_POSTPAY_MSISDN | PENDING | <CONFIRM_IN_UI> | 71 TOMs |
| EXISTING_BILLING_ACCOUNT | PENDING | <CONFIRM_IN_UI> | 71 TOMs |
| EXISTING_PRIMARY_ADDRESS | PENDING | <CONFIRM_IN_UI> | 71 TOMs |
| SKU_LOW_STOCK | PENDING | <STUB_OR_DATA_TEAM> | 2 TOMs |
| SKU_BACKORDER | PENDING | <STUB_OR_DATA_TEAM> | 2 TOMs |
| SKU_NON_ORDERABLE | PENDING | <STUB_OR_DATA_TEAM> | 2 TOMs |
| SKU_RTSA_ERROR | PENDING | <STUB_OR_DATA_TEAM> | 1 TOMs |
| PLAN_NON_BUNDLE | PENDING | <STUB_OR_DATA_TEAM> | 1 TOMs |
| DEVICE_NON_BUNDLE | PENDING | <STUB_OR_DATA_TEAM> | 1 TOMs |
| DEVICE_NON_BUNDLE_STORAGE | PENDING | <STUB_OR_DATA_TEAM> | 1 TOMs |
| DEVICE_NON_BUNDLE_TERM | PENDING | <STUB_OR_DATA_TEAM> | 1 TOMs |
| WEARABLE_2 | PENDING | <CONFIRM_IN_UI> | 1 TOMs |
| WEARABLE_3 | PENDING | <CONFIRM_IN_UI> | 1 TOMs |
| WEARABLE_4 | PENDING | <CONFIRM_IN_UI> | 1 TOMs |
| WEARABLE_5 | PENDING | <CONFIRM_IN_UI> | 1 TOMs |
| WEARABLE_6 | PENDING | <CONFIRM_IN_UI> | 1 TOMs |
| ACCESSORY_2 | PENDING | <CONFIRM_IN_UI> | 1 TOMs |
| ACCESSORY_3 | PENDING | <CONFIRM_IN_UI> | 1 TOMs |
| ACCESSORY_4 | PENDING | <CONFIRM_IN_UI> | 1 TOMs |
| ACCESSORY_5 | PENDING | <CONFIRM_IN_UI> | 1 TOMs |
| ACCESSORY_6 | PENDING | <CONFIRM_IN_UI> | 1 TOMs |
| ACCESSORY_7 | PENDING | <CONFIRM_IN_UI> | 1 TOMs |
| ACCESSORY_8 | PENDING | <CONFIRM_IN_UI> | 1 TOMs |
| ACCESSORY_9 | PENDING | <CONFIRM_IN_UI> | 1 TOMs |
| ACCESSORY_10 | PENDING | <CONFIRM_IN_UI> | 1 TOMs |
| ACCESSORY_11 | PENDING | <CONFIRM_IN_UI> | 1 TOMs |
| DEVICE_INCOMPATIBLE_WITH_PLAN_1 | PENDING | <STUB_OR_DATA_TEAM> | 1 TOMs |
| WEARABLE_1_COLOUR_ALT | PENDING | <CONFIRM_IN_UI> | 1 TOMs |
| WEARABLE_1_CASE_SIZE_ALT | PENDING | <CONFIRM_IN_UI> | 1 TOMs |
| WEARABLE_1_BAND_ALT | PENDING | <CONFIRM_IN_UI> | 1 TOMs |
| WEARABLE_1_BAND_SIZE_ALT | PENDING | <CONFIRM_IN_UI> | 1 TOMs |

Product values come from the registry (J1-recorded). Their eligibility for the existing customer and billing account must be confirmed before execution.

## Registry vs Reference Workbook Conflicts

- `{{PLAN_2}}`: registry `Large Plan Vodafone Handset MTM Plans Aug 2025` used; reference workbook `Vodafone Postpaid Infinite MTM July 2026`.
- `{{DEVICE_2}}`: registry `iPhone 16` used; reference workbook `Samsung`.
- `{{DEVICE_2_STORAGE}}`: registry `256GB` used; reference workbook `2TB`.
- `{{DEVICE_2_COLOUR}}`: registry `Black` used; reference workbook `White`.
- `{{DEVICE_2_TERM}}`: registry `12 months` used; reference workbook `36 months`.
- `{{SEARCH_KEYWORD}}`: registry `iPhone 17` used; reference workbook `iPhone`.
- `{{DEVICE_1_STORAGE_ALT}}`: registry `128GB` used; reference workbook `512GB`.
- `{{BUNDLE_1}}`: registry `NBN + Voice Plan Bundle` used; reference workbook `<CONFIRM_IN_UI>`.

## Missing Source Requirements (from catalog)

- [Figma] Search, sorting, brand filtering, pagination, and product-option update behavior are visible but their exact interaction rules are not specified.
- [Figma] The source does not define the calculation formulas, offer eligibility logic, or how the gaining/losing offer values are derived.
- [Figma] The source does not specify the exact behavior of product search, sorting, brand filtering, pagination, or updates to the listing when product options change.
- [Figma] The exact conditions for showing Show current mobiles/Show current plan and the effect of toggling them are not specified.
- [Figma] The destination and completion behavior for Create quote, Create order, and Save quote and exit are not fully defined by the scoped Mobile PLP source.
- [HLD] The equipment-limit warning example is internally inconsistent: the stated contract amount ($2000.00) is below the stated equipment limit ($2100.00), while the message says it exceeds the limit by $100.00. The correct comparison and value wording require clarification.
- [HLD] The HLD identifies 12-, 24-, and 36-month visa-expiry messages but the complete condition-to-message mapping is not clear in the scoped source.
- [HLD] The HLD describes the stock warning and refresh triggers but does not specify the retry or recovery behavior after a technical stock-check error.
- [HLD] The HLD does not specify the detailed eligibility or calculation behavior behind the visible bundle-and-save completed and not-eligible states.

## Outputs

- `j2_mobile_plp_test_cases_from_requirements.csv`
- `j2_testcases_all.xlsx`
- `j2_mobile_plp_TOM_Data.xlsx`
- `j2_traceability_matrix.csv`
- `j2_coverage_report.md`
