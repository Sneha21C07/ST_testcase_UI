# Mobile PLP

## Overview

- [Figma] The new-customer Sales Calculator shows quote details and a product-listing screen with tabs for Mobile phones, Tablets & MBB, Bundles, Wearables, and Accessories.
- [Figma] The listing includes product search, category-specific filters, product cards, selection states, and product actions.
- [Figma] The quote context shows the customer name, quote number, and an initially empty New services section.
- [HLD] Mobile phones are listed for Voice plans; Tablets & MBB are listed for MBB plans.

## Journey Flow

1. [Figma] Open the Sales Calculator for a new-customer quote and continue to the Mobile PLP after coverage check.
2. [Figma] Select a product category tab.
3. [Figma] Search for a product or refine the list with the visible filters and sort control.
4. [Figma] Enter a suburb or postcode for delivery estimate, or select Same as coverage check where available.
5. [HLD] Select a device and then a compatible rate plan, or select a rate plan and then a compatible device.
6. [Figma] Select product options and use Add to cart to continue.

## Screen 1 - Mobile PLP

### Navigation

- [Figma] The Sales calculator is the named page header.
- [Figma] The visible application navigation includes Service request, Customer accounts, Assets, CVP operations, Mobile, and Coverage check.
- [Figma] The new-customer flow provides Add new service with Mobile and Fixed choices before the product listing; this catalog covers the Mobile PLP path.

### Header

- [Figma] Sales calculator.
- [Figma] Quote details show Name and Quote number.
- [Figma] The initial New services area displays No new services added.

### Tabs

- [Figma] Mobile phones.
- [Figma] Tablets & MBB.
- [Figma] Bundles.
- [Figma] Wearables.
- [Figma] Accessories.

### Filters

- [Figma] Sort by, with Most popular shown in the Mobile PLP state.
- [Figma] Filter by brand.
- [Figma] Filter by vendor and Show all are visible for Wearables and Accessories.
- [Figma] APP payment term is visible for Accessories.
- [HLD] The Mobile phones and Tablets & MBB sort values are Most Popular, Latest Release, Price (High), and Price (Low).

### Sections

- [Figma] Mobile phone and tablet/MBB product cards show Brand name, Product name, In stock, From, Storage, Colour, Payment term, and Device care.
- [Figma] Mobile phone plan information includes Plan name, Contract type, Critical information summary, and Rates and charges.
- [Figma] Wearables product information includes Brand name, Product name, In stock, From, Colour, Case size, Band, Band size, Payment term, Device care, and Vendor.
- [Figma] Accessories product information includes Brand name, Product name, In stock, From, Model, Payment term, APP payment term, Estimated delivery date, Product code, and RRP inc. GST.
- [Figma] The PLP includes a price summary with Due today, Next expected monthly bill, Recurring charges, One time charges, and Total.
- [Figma] The Wearables and Accessories cards can display a no image available note.
- [HLD] Wearable product data is sourced from the Secondary Devices offer matrix and includes full name, RRP inc. GST, and Make.
- [HLD] Accessory product data is sourced from the Accessory Matrix and includes full name and RRP inc. GST.

### Controls

- [Figma] Search.
- [Figma] Check delivery estimate with Suburb or postcode and a Search action.
- [Figma] Search all quotes is visible in the application navigation.
- [Figma] Suburb or postcode.
- [Figma] Same as coverage check.
- [Figma] Sort by and Filter by brand.
- [Figma] Wearables and Accessories expose Filter by vendor and Show all.
- [Figma] Accessories expose APP payment term.
- [Figma] Product cards expose selection controls and product-option values such as Storage, Colour, Payment term, Case size, Band, and Band size where applicable.
- [HLD] If Same as coverage check is selected, the suburb, postcode, and state are populated from the coverage-check address.
- [HLD] Same as coverage check is disabled if a service qualification check has not been performed.

### Actions

- [Figma] Search for a product.
- [Figma] Select a product or product option.
- [Figma] Add to cart.
- [Figma] Add new service.
- [Figma] Clear selection.
- [Figma] Save quote and exit.
- [Figma] Check store stock.
- [HLD] Selecting a device or rate plan marks it Selected; it is not added to the cart until Add to cart is selected.

### States

- [Figma] Product cards show In stock and Selected states.
- [Figma] The quote can show No new services added before selection, then a New service row after a successful add.
- [Figma] A Service added to cart notification is shown during the add flow; the cart-updated state remains on the Sales Calculator.
- [Figma] Accessories can show 0 item selected.
- [HLD] Selecting a device first refreshes the rate-plan list to show compatible plans.
- [HLD] Selecting a rate plan first refreshes the device list to show compatible devices.
- [HLD] A SIM-only rate plan exposes a quantity control. If its quantity is greater than one, a device cannot be selected.
- [HLD] Selecting Add to cart adds the selected device and rate plan under a service/MSISDN. If multiple rate plans are selected, each is added under a separate service.

### Messages

- [Figma] 0 item selected.
- [Figma] "Service added to cart."
- [Figma] "Cart updated. Changes have been made to your order successfully. Select a new item below, edit another service or click Create quote or Create order to continue."
- [Figma] "Values not updated. Some items in your cart need final values to be calculated before proceeding. Please click Calculate Bundle & Save to update pricing and proceed."
- [Figma] "Bundle and save calculation is completed."
- [Figma] "The items in your cart are not eligible for bundle and save."
- [HLD] The scoped HLD validation and warning messages are listed under HLD Enrichments.

### Notes

- [Figma] The Bundles tab is visible, but the scoped Mobile PLP source does not establish its listing contents or behavior.
- [HLD] Accessory search is specified for the toggle-off scenario in this phase; the toggle-on scenario was not resolved because of an Elasticsearch performance issue.

--------------------------------------------------

## HLD Enrichments

### Validation Scenarios

- [HLD] When neither a device nor rate plan is selected and Add to cart is selected, show: "Please select plan or device."
- [HLD] When a device is selected without a rate plan and Add to cart is selected, show: "Please select plan."
- [HLD] For a customer with a non-Australian/New Zealand passport, compare the remaining visa expiry months with each newly purchased device, secondary-device, accessory, and rate-plan term during Add to cart/Update cart.
- [HLD] When visa expiry limits the term, show the matching message:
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

- [HLD] Add to cart is rejected when both a device and a rate plan are unselected; the validation is "Please select plan or device."
- [HLD] Add to cart is rejected when a device is selected without a rate plan; the validation is "Please select plan."
- [HLD] A device cannot be selected while a SIM-only plan quantity is greater than one.

### Boundary Scenarios

- [HLD] A service can contain up to five wearables; adding more than five is rejected.
- [HLD] A service can contain up to ten accessories; adding more than ten is rejected.
- [HLD] A quote can contain up to ten services; adding more than ten is rejected.
- [HLD] A SIM-only plan quantity greater than one prevents device selection.

### Business Rules

- [HLD] The default device-and-plan view lists distinct Voice mobile phones and distinct mobile rate plans and SIM-only plans.
- [HLD] Selecting a device first changes the compatible rate plans shown; selecting a rate plan first changes the compatible devices shown.
- [HLD] A selected device and rate plan are added to the cart only when Add to cart is selected.
- [HLD] Each selected rate plan is added under a separate service when multiple rate plans are selected.
- [HLD] Mobile phones are filtered by Plan Type = Voice; Tablets & MBB are filtered by Plan Type = MBB.

### Restrictions

- [HLD] More than five wearables per service, more than ten accessories per service, or more than ten services per quote are not allowed.
- [HLD] The HLD describes only the accessory-search toggle-off scenario for this phase.

### Limits

- [HLD] Maximum five wearables per service.
- [HLD] Maximum ten accessories per service.
- [HLD] Maximum ten services per quote.

### Eligibility Rules

- [HLD] Mobile-phone and Tablets & MBB listings are filtered by their respective Voice and MBB plan types.
- [HLD] Visa-expiry eligibility is evaluated against each newly purchased product and rate-plan term at Add to cart/Update cart.

### Compatibility Rules

- [HLD] After a device is selected, show compatible rate plans.
- [HLD] After a rate plan is selected, show compatible devices.

### RTSA Rules

- [HLD] Refresh and display device stock status when the shipping postcode is entered, the device carousel is moved, device capacity or colour changes, or a device is searched.
- [HLD] A store-stock check requires a selected device and uses the device and postcode to retrieve store-stock availability.

### Stock Rules

- [HLD] Display the returned stock status for the device options shown in the listing.
- [HLD] When the stock check has a non-null error code other than 1001, show the stock-check warning below the relevant product category.

### Warning Messages

- [HLD] "Stock availability and/or Estimated Shipment Date (ESD) check failed. Please check stock and/or ESD manually and raise a Siebel Support ticket if you continue to receive this error."

### Success Messages

- [Figma] "Service added to cart."
- [Figma] "Cart updated. Changes have been made to your order successfully. Select a new item below, edit another service or click Create quote or Create order to continue."
- [Figma] "Bundle and save calculation is completed."

## Missing Requirements

- [Missing] [Figma] The visible Bundles tab has no clearly scoped listing details or behavior in the Mobile PLP source.
- [Missing] [Figma] The source shows the cart-updated and Service added to cart states, but does not define the destination after Save quote and exit.
- [Missing] [Figma] The precise timing and dismissal behavior of the Service added to cart notification are not specified.
- [Missing] [HLD] The sort description repeats Price (High) for both high-to-low and low-to-high ordering; the intended Price (Low) behavior is ambiguous.
- [Missing] [HLD] The implementation rules for Most Popular and Latest Release sorting were still under discussion.
- [Missing] [HLD] The Wearables UI includes model/product name, colour, case size, band, and band size, while the HLD says these attributes were not then available in the matrix; the required data source and resolution are unspecified.
- [Missing] [HLD] The scoped sources do not specify validation behavior for empty or unmatched product searches, invalid postcodes, or selection of a rate plan without a device.
- [Missing] [HLD] The VISA error-message source contains a longer "Customer can purchase only month on month plan..." message, but its complete condition and intended use are not fully established in the scoped new-customer flow.

## Traceability Notes

- Figma-derived requirements:
  - [Figma] `Siebel-reference/Figma/SSJ-New Customer.md` - New-customer quote context, Mobile PLP listing, tabs, product-card labels, filters, controls, actions, selection states, and visible messages.
- HLD-derived requirements:
  - [HLD] `Siebel-reference/HLD/MIAP-Siebel High Level Design - SSJ-210726-064100.pdf` - Section 4.1.2, Mobile Phones and device/rate-plan selection, shipping postcode, stock, Wearables, and Accessories content (PDF pages 26-33 and 46-47).
  - [HLD] The same HLD - Section 4.1.4 new-customer validations and warning messages (PDF pages 89-91).
- Missing requirements:
  - [Missing] Items listed under Missing Requirements identify unclear, absent, or conflicting scoped-source details; no behavior has been inferred for them.
