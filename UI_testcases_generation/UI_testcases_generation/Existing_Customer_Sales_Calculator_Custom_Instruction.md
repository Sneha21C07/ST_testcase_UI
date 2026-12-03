# Existing Customer Sales Calculator Custom Instruction

## 0) Purpose and Output

Generate execution-ready UI test cases for an existing Postpay customer creating an order through Sales Calculator. Use the matching Agent 1 requirements catalog when supplied, the Existing Customer Figma source, the applicable HLD, and the test data registry.

CSV columns: `TOM_NUM`, `User_Journey`, `TOM Description`, `Order_Steps`, `Post_Verification`.

Use a distinct Existing Customer output name; do not overwrite the New Customer or other journey outputs. Do not assume a fixed number of test cases or copy an unrelated journey's case inventory.

## 1) Scope and Source Rules

- Start with an existing Postpay MSISDN and its associated billing account.
- Cover the path from the selected MSISDN and Asset section through Sales Calculator, Coverage Check, product selection, cart, bundle calculation, quote, and Create Order.
- Use the supplied journey steps for sequencing, `Siebel-reference/Figma/SSJ-Existing Customer.md` for evidenced UI labels and states, and the HLD for evidenced business rules and validations. Use the matching Agent 1 catalog for requirement and scenario intent.
- Use `test_data_tokens_template.csv` and environment configuration for test data. Treat product defaults as candidates, not proof that they can be used with this customer.
- Do not infer labels, intermediate actions, messages, eligibility, pricing, or order status. Resolve discrepancies against the applicable source or report them as unresolved.
- Do not reuse the New Customer setup path or assert backend, database, or API outcomes without an explicit source and test scope.

## 2) Test Data and Readiness

Use the existing `{{UPPER_SNAKE_CASE}}` token convention. Resolve environment and product values using the registry and target environment; never put literal credentials or URLs in generated test cases.

| Data | Token | Readiness |
|---|---|---|
| Environment URL, username, password | `{{ENV_URL}}`, `{{ENV_USERNAME}}`, `{{ENV_PASSWORD}}` | Resolve from environment configuration. |
| Existing Postpay MSISDN | `{{EXISTING_POSTPAY_MSISDN}}` | Required; not currently declared in the registry. |
| Billing account associated with that MSISDN | `{{EXISTING_BILLING_ACCOUNT}}` | Required; not currently declared in the registry. |
| Plan and mobile phone | `{{PLAN_1}}`, `{{DEVICE_1}}` | Resolve from registry for this customer and environment. |
| Accessory and wearable | `{{ACCESSORY_1}}`, `{{WEARABLE_1}}` | Resolve from registry for this customer and environment. |
| Primary address recorded for that customer | `{{EXISTING_PRIMARY_ADDRESS}}` | Required for the Coverage Check address assertions; not currently declared in the registry. |
| Existing Postpay MSISDN and billing account whose shipping address was created without selecting Same as primary address | `{{EXISTING_POSTPAY_MSISDN_SEPARATE_SHIPPING}}`, `{{EXISTING_BILLING_ACCOUNT_SEPARATE_SHIPPING}}` | Required only for the negative shipping address case; not currently declared in the registry. |
| Other selections or coverage inputs | Applicable registry tokens | Use only when the source establishes that the input is needed. |

The Existing Customer tokens are proposed identifiers, not registered or bound values. Before generating executable cases, declare them in the registry and obtain their values from the test data owner. Identify and register any other required missing data in the same way. Do not substitute invented values or perform a random selection. Report missing values, unconfirmed controls, and prerequisite paths; mark affected cases **Blocked - test data** or **Blocked - source clarification** as appropriate.

The customer, billing account, and chosen products must meet the applicable documented prerequisites for the target environment. Do not assume that a registry default is eligible, in stock, or compatible.

## 3) Journey Sequence

Use this sequence as the baseline happy path. Expand it into atomic actions using confirmed UI controls and the supplied test data; include the confirmed login and navigation path needed to reach the selected MSISDN. The starting navigation, coverage inputs, and any product configuration or add controls are not specified by the supplied steps and must be obtained from the applicable source or recorded execution. Do not invent them.

1. Select the existing Postpay MSISDN `{{EXISTING_POSTPAY_MSISDN}}`.
2. Drill down into that MSISDN.
3. In the Asset section, click Sales Calculator.
4. Select `{{EXISTING_BILLING_ACCOUNT}}`.
5. Confirm that the displayed MSISDN matches `{{EXISTING_POSTPAY_MSISDN}}`, then click Launch Sales Calculator.
6. Perform Coverage Check, including the Address Information checks in Section 3.1, using source-confirmed inputs and controls, then click Next.
7. On the PLP, select `{{PLAN_1}}` and select `{{DEVICE_1}}` as the mobile phone.
8. Open Accessories and add `{{ACCESSORY_1}}`.
9. Open Wearables and add `{{WEARABLE_1}}`.
10. Click Add to Cart.
11. Click Calculate Bundle and Save.
12. Review Purchase Details and Offer Details.
13. Click Create Quote.
14. Navigate to the Quote and Summary page and review the quote.
15. Click Create Order.

Use the exact source-confirmed control labels in generated cases, including capitalization and punctuation; the labels above describe the requested flow and do not establish additional UI details. Do not add a separate order submission, confirmation, or completion step unless supported by the source.

### 3.1) Coverage Check - Address Information

Generate the following checks on the Coverage Check page. Put actions in `Order_Steps` and the checks in `Post_Verification`. Confirm the exact label text and capitalization against the Figma source; report any label that cannot be confirmed instead of guessing.

**A. Primary address (positive)**
- Under Address Information, assert that the Primary Address field is displayed.
- Assert that the Primary Address field shows the customer's initial address, `{{EXISTING_PRIMARY_ADDRESS}}`.
- In every case, include this check in the shared Coverage Check setup in `Order_Steps` as a wait step ("Wait for the Primary Address field under Address Information to show `{{EXISTING_PRIMARY_ADDRESS}}`."). Include address modification steps (Section E) only in the case that tests Address Information editing, and add address assertions to `Post_Verification` only in that case.

**B. Shipping address (positive)**
- Assert that a Shipping Address label is displayed beside the Primary Address.
- Assert that the text under Shipping Address is "Same as primary address".

**C. Shipping address (negative)**
- Precondition: use `{{EXISTING_POSTPAY_MSISDN_SEPARATE_SHIPPING}}` and `{{EXISTING_BILLING_ACCOUNT_SEPARATE_SHIPPING}}`, whose data was created without selecting the Same as primary address check box for the shipping address.
- Repeat the journey through Launch Sales Calculator and Coverage Check with this customer.
- Assert that "Same as primary address" is not displayed under Shipping Address.
- Mark this case **Blocked - test data** until the tokens are registered and bound.

**D. Edit address details**
- Assert that an Edit button is displayed beside Address Information.
- Click Edit.
- Assert that the following are displayed:
  1. Primary Address
  2. PSMA Address search field
  3. Change Address button
  4. Manual Address check box
  5. Shipping Address
  6. Same as primary address check box
- Assert that Discard and Save buttons are displayed.

**E. Fill in a new address (edit mode)**
- In edit mode, click Change Address, enter `{{ADDRESS_SEARCH}}` in the PSMA Address search field, and select `{{ADDRESS_RESULT_TEXT}}` from the suggestions.
- Assert that the selected new address is filled in Primary Address.
- Click Discard, then assert that Primary Address shows the same address it showed before Edit was clicked.

Do not assert the behavior of Save, the Manual Address check box, or the Same as primary address check box beyond their display unless the source documents it. For the happy path, exit edit mode using a source-confirmed control before clicking Next.

## 4) Case Construction

- Include the complete confirmed setup and navigation prefix for each independently executable case. Expand all macros and use one user action per numbered step.
- Name each control and the specific tokenized object being acted on. Avoid vague selectors such as "any accessory" or "a plan".
- Keep `Order_Steps` action-only: move MSISDN checks and the Purchase Details, Offer Details, and quote review assertions into `Post_Verification` at the appropriate checkpoints. A wait for a page or region to load is permitted.
- Preserve the sequence: calculate after adding the selected products, create the quote after reviewing purchase and offer details, and create the order from the Quote and Summary page.
- For negative or boundary cases, include the missing or invalid condition, the attempted action, and the source-supported result. Generate only scenarios supported by the requirements catalog, Figma, or HLD; do not invent error text or business rules.
- Use exact source text for messages, and report missing source details instead of guessing. Do not require a success message where none is documented.

## 5) Post Verification and Quality Gates

- Write specific observable assertions for the relevant UI feedback, data/state changes, and customer context continuity; omit layers that do not apply.
- At the relevant checkpoints, assert the selected MSISDN and billing account, the selected products and cart contents, the displayed Purchase Details and Offer Details, and the quote context, to the extent supported by the source.
- After Create Order, assert only the source-supported visible outcome. Do not claim that an order was created or assign an order status without evidence of that outcome.
- Reject or mark blocked cases with missing prerequisites, unknown navigation or controls, unbound required data, vague outcomes, or unsupported messages and behavior.
- Keep case IDs sequential unless a matching Existing Customer reference inventory is supplied, in which case preserve its IDs and scenario intent. Include coverage and traceability against the supplied Existing Customer requirements when available.