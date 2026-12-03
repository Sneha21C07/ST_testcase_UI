# {{JOURNEY_CODE}}_Custom_Instruction

## Purpose
Define how Agent 2 converts Agent 1 markdown into execution-ready CSV test cases for {{JOURNEY_NAME}}.

CSV schema:
- `TOM_NUM`
- `User_Journey`
- `TOM Description`
- `Order_Steps`
- `Post_Verification`

---

## 1) Journey Context
- Journey code: {{JOURNEY_CODE}}
- Journey name: {{JOURNEY_NAME}}
- Primary scope/screens: {{SCOPE_SCREENS}}
- Input markdown file: {{AGENT1_MARKDOWN_FILE}}
- Optional HLD source: {{HLD_SOURCE}}

Examples:
- J1_MPLP_Custom_Instruction.md
- J2_MPLP_Custom_Instruction.md
- J3_FixedPLP_Custom_Instruction.md

---

## 2) Source Interpretation Rules

## 2.1 Source hierarchy
1. Figma-derived Agent 1 details (controls/states/messages/actions)
2. HLD business rules (limits/eligibility/compatibility/errors)
3. Journey sequencing constraints

## 2.2 Hardcoding policy
- Reusable rules in this file must not hardcode journey values; the generated CSV must always use concrete values from the Test Data Profile (Section 11/13).
- Use source literals for message text when available.
- Use examples only as optional anchors, not as replacement for executable steps.

## 2.3 Business-rule literals allowed
- Validation messages
- Service limits
- Eligibility/compatibility logic
- Stock/RTSA behavior
- Pricing/tax/truncation rules

---

## 3) Step Construction Rules (`Order_Steps`)

## 3.1 Mandatory step pattern
1. Access and route to journey scope
2. Establish scenario preconditions
3. Perform atomic user actions
4. Execute trigger action

The TOM ends on the last user action; outcomes go to `Post_Verification` (Section 12).

## 3.2 Atomic decomposition
Expand compressed requirements into individual interactions:
- input/selection actions
- intermediate state checks
- final trigger and immediate observation

## 3.3 Navigation depth
For foundational TOMs (early-flow readiness), include realistic setup path from entry point to target tab/screen before assertion steps.

## 3.4 Negative and boundary triggers
Every negative/boundary TOM must explicitly state:
- what is missing/invalid,
- which action is attempted,
- where validation is observed.

---

## 4) Post Verification Rules (`Post_Verification`)
Use the 3-layer verification model.

## 4.1 Layer A: UI feedback
- message text / toast / inline validation
- selected/enabled/disabled state
- required controls/tabs visible

## 4.2 Layer B: Data mutation
- service/cart rows
- recalculated totals
- changed/unchanged values

## 4.3 Layer C: Context continuity
- user remains in correct journey context
- state persistence/reset behavior is correct

Requirement: minimum one assertion per relevant layer.

---

## 5) Validation Derivation Rules

## 5.1 From Figma
Generate checks for:
- control visibility and interactivity
- selection transitions
- tab/panel persistence
- filtering/sorting/search/pagination behavior

## 5.2 From HLD
Generate explicit checks for:
- limits/guardrails
- compatibility restrictions
- stock/RTSA outcomes
- warnings and technical errors

## 5.3 Message fidelity
If exact text exists in source, preserve literal text in expected outcomes.

---

## 6) Outcome Authoring Rules
Use measurable assertions, not generic statements.

Avoid:
- “works as expected”
- “successful behavior”

Prefer:
- exact message,
- exact state change,
- exact unchanged context.

---

## 7) Scenario Enrichment Matrix
For each TOM intent, apply enrichments:

- Navigation scenario → route verification + destination controls.
- Selection scenario → selected-state and compatibility propagation.
- Validation scenario → blocked action + exact error text + no unintended mutation.
- Success scenario → success message + cart/service mutation + continuity.
- Stock/RTSA scenario → status rendering + block/allow logic + fallback continuation.
- Edit/remove scenario → targeted mutation + totals refresh + unaffected rows retained.

---

## 8) Agent 2 Generation Algorithm
1. Parse markdown into section intents.
2. Build TOM title/description from intent.
3. Build `Order_Steps` using mandatory pattern.
4. Expand to atomic interactions.
5. Inject HLD enrichments for negative/boundary/business rules.
6. Build `Post_Verification` via 3-layer model.
7. Validate quality gates.

---

## 9) Quality Gates
Reject/regenerate TOM if any condition fails:
- missing trigger action,
- missing observable verification,
- vague expected outcome,
- literal source message paraphrased,
- mutation scenario has no mutation assertion,
- compatibility/selection scenario has no state-transition assertion.

---

## 10) Output Rules
- Keep numbering sequential.
- Keep titles behavior-specific.
- Keep steps executable without external assumptions.
- Avoid redundant “example values” filler lines.
- Ensure consistency across all TOM rows.

---

## 11) Business Value Binding (Deterministic Data Rules)

### 11.1 Rule
Concrete business values (plan, device, storage, colour, payment term, add-on, address, search keyword, filter value) **must appear literally** in `Order_Steps`. "Do not hardcode" applies only to this instruction file, never to the generated CSV.

### 11.2 Value Resolution Order
1. Journey Test Data Profile (Section 13)
2. HLD
3. Figma / SSJ literal screen values
4. Agent 1 markdown literal values
5. Otherwise emit `[[MISSING_TEST_DATA:<slot>]]`. Never guess.

Use the same value for a slot in every TOM unless the profile defines a secondary value.

### 11.3 Banned generic qualifiers in `Order_Steps`
`compatible`, `available`, `supported`, `eligible`, `valid`, `offered`, `any`, `one`, `some`, `a suitable`, `appropriate`, `when offered`, `if applicable`, `as needed`.

| BAD | GOOD |
|---|---|
| Select one compatible plan tile. | Select the {plan.primary} plan tile. |
| Select an available storage option. | Select the {device.primary.storage} storage option. |
| Add the add-on when offered. | Add {device.primary.addon}. |

These words are allowed in `Post_Verification` when they describe system behaviour.

### 11.4 Missing values
Write the token inline, list every unresolved slot in the run summary, and never drop the step.

---

## 12) Action-Only Step Rules

### 12.1 Banned leading verbs in `Order_Steps`
`Observe`, `Verify`, `Check`, `Confirm`, `Ensure`, `Validate`, `Inspect`, `Note`, `See`.
Exceptions:
- the word is part of a real control label (e.g. `Click Check store stock.`);
- explicit synchronisation: `Wait for <region> to finish loading.`

### 12.2 Allowed verbs
`Open`, `Click`, `Select`, `Tick`, `Untick`, `Enter`, `Clear`, `Fill`, `Filter`, `Add`, `Remove`, `Wait for`, `Navigate back`, `Leave … unselected`.

### 12.3 One action per step
One control and one value per step, named by its exact UI label and control type.

### 12.4 Move checks to `Post_Verification`
Every check removed from `Order_Steps` must reappear as an explicit expected outcome, naming the concrete object and quoting exact message text: `Message shown: "<exact text>".`

---

## 13) {{JOURNEY_CODE}} Test Data Profile
> Journey data, not rules. Update this section when the journey, HLD, Figma or test data changes.

### 13.1 Setup macro (verbatim)
{{FOUNDATIONAL_SETUP_PATH}}
<!-- numbered action-only steps from entry point to the target screen -->

### 13.2 Value slots
| Slot | Value | Source (Recorded / HLD / Figma / Agent 1) |
|---|---|---|
| `plan.primary` | {{VALUE}} | {{SOURCE}} |
| `device.primary` | {{VALUE}} | {{SOURCE}} |
| `device.primary.storage` | {{VALUE}} | {{SOURCE}} |
| `device.primary.payment_term` | {{VALUE}} | {{SOURCE}} |
| `device.primary.addon` | {{VALUE}} | {{SOURCE}} |
| `filter.value` | {{VALUE}} | {{SOURCE}} |
| `msg.<name>` | "{{EXACT_TEXT}}" | {{SOURCE}} |
<!-- add/remove slots per journey (e.g. fixed journeys: nbn.plan, modem, speed tier) -->

---

## 14) Benchmark TOM Blueprints
Each blueprint is the setup macro plus scenario actions using `{slot}` placeholders, followed by the matching `Post_Verification` outcomes.

**TOM_XX – {{SCENARIO_NAME}}**
Steps: {{ACTION}} → {{ACTION}} → {{TRIGGER_ACTION}}
PV: {{UI_FEEDBACK}}; {{DATA_CHANGE}}; {{CONTEXT_CONTINUITY}}

### 14.1 Self-check
- [ ] Every selection step names a concrete slot value.
- [ ] No banned qualifier (11.3) in `Order_Steps`.
- [ ] No banned leading verb (12.1).
- [ ] Every removed check appears in `Post_Verification`.
- [ ] Message strings match 13.2 exactly.

---

## 15) Journey-Specific Fill Section
Populate these placeholders before execution:
- `{{JOURNEY_CODE}}`
- `{{JOURNEY_NAME}}`
- `{{SCOPE_SCREENS}}`
- `{{AGENT1_MARKDOWN_FILE}}`
- `{{HLD_SOURCE}}`
- `{{MANDATORY_MESSAGE_LITERALS}}`
- `{{MANDATORY_GUARDRAILS}}`
- `{{FOUNDATIONAL_SETUP_PATH}}`
- Section 13.2 value slot table
- Section 14 benchmark TOM blueprints
