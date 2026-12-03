# SSJ Existing Customer - Mobile PLP

## Overview

- [Figma] The Sales Calculator shows an existing customer's services and allows an existing mobile service to be edited from the Mobile PLP.
- [Figma] The Mobile PLP provides product-category tabs, product search, brand filtering, sorting, device options, plan selection, stock checks, and cart actions.
- [HLD] Mobile phone products are filtered for Voice plans; Tablets & MBB products are filtered for MBB plans.
- [HLD] Selecting a device or rate plan updates the compatible choices shown; selections are committed through Add to cart or Update cart.

## Journey Flow

1. [Figma] Open the Sales Calculator for an existing customer and view customer details and existing services.
2. [Figma] Select Edit for an existing service and choose Mobile as the service type to edit.
3. [Figma] The Edit service view identifies the service being edited and offers Cancel editing.
4. [Figma] Use the Mobile phones listing and its product/plan selections; Show current mobiles and Show current plan are available in edit mode.
5. [Figma] Select a device and/or plan, then select Update cart to apply changes to the existing service. Add to cart is shown when adding a new service.
6. [Figma] Review the cart-updated state and existing-service changes, or open Purchase & offer details.
7. [Figma] Calculate Bundle & Save when values need calculation; the screen can show completed or not-eligible states.
8. [Figma] Continue using Create quote, Create order, or Save quote and exit.

--------------------------------------------------

## Screen 1 - Existing Customer Mobile PLP

### Navigation

- [Figma] The application navigation includes Home, Connection, Channel validation, Sales calculator, Search all quotes, Add new service, Service request, Customer accounts, Assets, and CVP operations.
- [Figma] Coverage check results appear above the product listing, including the searched address and mobile coverage status.

### Header

- [Figma] Sales calculator.
- [Figma] In edit mode, the header identifies Edit service and the service number and plan being edited.
- [Figma] Cancel editing is available while editing a service.

### Tabs

- [Figma] Mobile phones.
- [Figma] Tablets & MBB.
- [Figma] Bundles.
- [Figma] Wearables.
- [Figma] Accessories.
- [Figma] Plans is shown as a product/plan listing section.

### Filters

- [Figma] Sort by Most popular.
- [Figma] Filter by brand, with Apple, Samsung, Google, and Other shown.
- [Figma] Suburb or postcode, with Same as coverage check.
- [HLD] Mobile phones and Tablets & MBB sort options include Most Popular, Latest Release, Price (High), and Price (Low).

### Sections

- [Figma] Customer details show the customer name, active-services count, approved-services count, remaining equipment limit, and credit-check status.
- [Figma] Existing services show each service number, plan, product, service status, View EEF, and Edit.
- [Figma] The service being edited is marked Currently editing; other existing services can be marked Unchanged.
- [Figma] Mobile product cards show Brand name, Product name, In stock, From, Storage, Colour, Payment term, Device care, Store stock, and per-month/minimum-cost pricing.
- [Figma] Plan cards show Plan name, Contract type, National calls, National SMS, IDD Zone 1, IDD Zone 2, Critical information summary, and Rates and charges.
- [Figma] The current-mobile area can show the existing handset, its payment amount, Pay out device, and View EEF.
- [Figma] The current-plan area can show the existing plan name, contract period, plan name, and plan details.
- [Figma] The price summary includes Current estimated monthly bill, Recurring charges, Total, Due today, Next expected monthly bill, One time charges, and New services.
- [Figma] New services can show the selected plan, device, and Edit or Remove actions.
- [Figma] Pagination shows the displayed item range and total number of items.

### Controls

- [Figma] Product Search.
- [Figma] Suburb or postcode and Same as coverage check.
- [Figma] Service type choice: Mobile or Fixed when choosing the service to edit.
- [Figma] Sort by and Filter by brand.
- [Figma] Product selection and options including Storage, Colour, Payment term, and Device care where shown.
- [Figma] Check store stock.
- [Figma] Show current mobiles and Show current plan in edit mode.
- [HLD] Same as coverage check populates suburb, postcode, and state from the coverage-check address; it is disabled when a service qualification check has not been performed.

### Actions

- [Figma] Edit an existing service or Cancel editing.
- [Figma] Search for products, select a product or plan, and select product options.
- [Figma] Check store stock.
- [Figma] Clear selection.
- [Figma] Add to cart for a new service or Update cart for an edited service.
- [Figma] Calculate Bundle & Save.
- [Figma] View purchase & offer details.
- [Figma] Create quote, Create order, or Save quote and exit.
- [HLD] Selected products are committed to the cart only when Add to cart or Update cart is selected.

### States

- [Figma] Existing services can be Unchanged, Currently editing, or Edited.
- [Figma] A product or plan can be Selected; the captured flow also shows selected and cleared selections.
- [Figma] The existing handset and plan can be shown separately from candidate listing items.
- [Figma] Cart updated state displays that changes have been made successfully and invites the user to select a new item, edit another service, or continue to quote/order.
- [Figma] Values not updated state requests Bundle & Save calculation before proceeding.
- [Figma] Bundle and save calculation can show Calculation completed or Not eligible.
- [HLD] Selecting a device first refreshes the rate-plan list to compatible plans; selecting a rate plan first refreshes the device list to compatible devices.

### Messages

- [Figma] "Cart updated. Changes have been made to your order successfully. Select a new item below, edit another service or click Create quote or Create order to continue."
- [Figma] "Values not updated. Some items in your cart need final values to be calculated before proceeding. Please click Calculate Bundle & Save to update pricing and proceed."
- [Figma] "Bundle and save calculation is completed."
- [Figma] "The items in your cart are not eligible for bundle and save."
- [Figma] "No new services added" is shown when the new-services area is empty.
- [HLD] The stock-check warning for a technical error is listed under HLD Enrichments.

### Notes

- [Figma] The source shows Create order, but does not define the destination or completion flow from this PLP.
- [Figma] Purchase and offer details are presented as a panel/modal over the Sales Calculator.
- [Missing] [Figma] Search, sorting, brand filtering, pagination, and product-option update behavior are visible but their exact interaction rules are not specified.

--------------------------------------------------

## Screen 2 - Purchase & Offer Details

### Navigation

- [Figma] Open from View purchase & offer details; Close returns to the Sales Calculator.

### Header

- [Figma] Purchase & offer details.

### Tabs

- [Figma] Gaining / Losing offers.
- [Figma] Cost information.

### Filters

- [Figma] No filters are shown in this panel.

### Sections

- [Figma] Account level products can show No account level products.
- [Figma] Existing services show service identifiers, service status, current and proposed plans/devices, discounts, bonus data, recurring charges, one-time charges, and total charges.
- [Figma] New services show recurring cost, one-time cost, new service details, and total one-time charges.
- [Figma] Offer impacts are highlighted in yellow.
- [Figma] Cost information can show a minimum cost over a stated term and the device commitment-cost note.

### Controls

- [Figma] Close.

### Actions

- [Figma] Close the details panel.

### States

- [Figma] Existing-service upgrade and change-of-technology details can be shown alongside new-service charges.

### Messages

- [Figma] "Offer impacts are highlighted in yellow."

### Notes

- [Missing] [Figma] The source does not define the calculation formulas, offer eligibility logic, or how the gaining/losing offer values are derived.

--------------------------------------------------

## HLD Enrichments

### Validation Scenarios

- [HLD] When neither a device nor a rate plan is selected and Add to cart/Update cart is selected, show "Please select plan or device."
- [HLD] When a device is selected without a rate plan and Add to cart/Update cart is selected, show "Please select plan."
- [HLD] For a passport with a country other than Australia or New Zealand, compare remaining visa-expiry months with each newly purchased mobile, tablet, MBB, wearable, accessory, and rate-plan term during Add to cart/Update cart.
- [HLD] When the term exceeds remaining visa-expiry months, show the matching message for each applicable 12-, 24-, or 36-month GPP device contract, APP contract, or plan:
  - [HLD] "Maximum term allowed for GPP Device Contract is 12 months based on customer visa expiry"
  - [HLD] "Maximum term allowed for APP Contract is 12 months based on customer visa expiry."
  - [HLD] "Maximum term allowed for the plan is 12 months based on customer visa expiry."
  - [HLD] "Maximum term allowed for GPP Device Contract is 24 months based on customer visa expiry"
  - [HLD] "Maximum term allowed for APP Contract is 24 months based on customer visa expiry."
  - [HLD] "Maximum term allowed for the plan is 24 months based on customer visa expiry."
  - [HLD] "Maximum term allowed for GPP Device Contract is 36 months based on customer visa expiry"
  - [HLD] "Maximum term allowed for APP Contract is 36 months based on customer visa expiry."
  - [HLD] "Maximum term allowed for the plan is 36 months based on customer visa expiry."

### Negative Scenarios

- [HLD] Reject Add to cart/Update cart when neither a device nor plan is selected; show "Please select plan or device."
- [HLD] Reject Add to cart/Update cart when a device is selected without a plan; show "Please select plan."
- [HLD] A device cannot be selected while a SIM-only plan quantity is greater than one.

### Boundary Scenarios

- [HLD] More than five wearables for one service is rejected.
- [HLD] More than ten accessories for one service is rejected.
- [HLD] More than ten services in a quote is rejected.

### Business Rules

- [HLD] Mobile phones are listed for Voice plans; Tablets & MBB are listed for MBB plans.
- [HLD] Selecting a device first refreshes the compatible rate plans; selecting a rate plan first refreshes the compatible devices.
- [HLD] A selected device and rate plan are added or updated under the service only after Add to cart or Update cart is selected.
- [HLD] A SIM-only rate plan exposes a quantity control; quantity greater than one prevents device selection.
- [HLD] When Same as coverage check is selected, suburb, postcode, and state are populated from the coverage-check address.

### Restrictions

- [HLD] Maximum five wearables per service, ten accessories per service, and ten services per quote.
- [HLD] Same as coverage check is disabled if a service qualification check has not been performed.

### Limits

- [HLD] Up to five wearables can be added per service.
- [HLD] Up to ten accessories can be added per service.
- [HLD] Up to ten services can be added to a quote.

### Eligibility Rules

- [HLD] Mobile phone and Tablets & MBB product listings are filtered by Voice and MBB plan type respectively.
- [HLD] Visa-expiry eligibility is checked against the term of each newly purchased product and rate plan during Add to cart/Update cart.

### Compatibility Rules

- [HLD] Selecting a device refreshes the rate-plan list to show compatible plans.
- [HLD] Selecting a rate plan refreshes the device list to show compatible devices.

### RTSA Rules

- [HLD] Refresh device stock status when the shipping postcode is entered, device carousel is moved, device capacity or colour changes, or a device is searched.
- [HLD] A store-stock check requires a selected device and uses the selected device and postcode.

### Stock Rules

- [HLD] Display the returned stock status for the device options in the listing.
- [HLD] If a stock check returns a non-null error code other than 1001, show the stock-check warning below the relevant product category.

### Warning Messages

- [HLD] "Stock availability and/or Estimated Shipment Date (ESD) check failed. Please check stock and/or ESD manually and raise a Siebel Support ticket if you continue to receive this error."
- [HLD] When the total cost of devices, wearables, and accessories exceeds the existing customer's equipment limit, show the equipment-limit warning. The HLD's example says: "The Total Contract Amount Value $2000.00 exceeds equipment limit: $2100.00 by $100.00. Kindly add device/accessory plan within the approved limit or Check for prepayment option if available."

### Success Messages

- [Figma] "Cart updated. Changes have been made to your order successfully. Select a new item below, edit another service or click Create quote or Create order to continue."
- [Figma] "Bundle and save calculation is completed."

## Missing Requirements

- [Missing] [Figma] The source does not specify the exact behavior of product search, sorting, brand filtering, pagination, or updates to the listing when product options change.
- [Missing] [Figma] The exact conditions for showing Show current mobiles/Show current plan and the effect of toggling them are not specified.
- [Missing] [Figma] The destination and completion behavior for Create quote, Create order, and Save quote and exit are not fully defined by the scoped Mobile PLP source.
- [Missing] [HLD] The equipment-limit warning example is internally inconsistent: the stated contract amount ($2000.00) is below the stated equipment limit ($2100.00), while the message says it exceeds the limit by $100.00. The correct comparison and value wording require clarification.
- [Missing] [HLD] The HLD identifies 12-, 24-, and 36-month visa-expiry messages but the complete condition-to-message mapping is not clear in the scoped source.
- [Missing] [HLD] The HLD describes the stock warning and refresh triggers but does not specify the retry or recovery behavior after a technical stock-check error.
- [Missing] [HLD] The HLD does not specify the detailed eligibility or calculation behavior behind the visible bundle-and-save completed and not-eligible states.

## Traceability Notes

- Figma-derived requirements:
  - [Figma] `Siebel-reference/Figma/SSJ-Existing Customer.md` - Existing customer details, existing-service editing, Mobile PLP tabs, filters, product and plan cards, current-product displays, cart states, purchase/offer details, and visible messages.
- HLD-derived requirements:
  - [HLD] `Siebel-reference/HLD/MIAP-Siebel High Level Design - SSJ-210726-064100.pdf` - Sales Calculator product listing, compatibility, coverage-address reuse, stock/RTSA, cart validation, visa-expiry, and existing-customer equipment-limit rules (including the existing-customer validation material on PDF pages 89-90).
- Missing requirements:
  - [Missing] Ambiguous and unspecified source behavior is listed under Missing Requirements; no UI behavior or business rule has been inferred.
