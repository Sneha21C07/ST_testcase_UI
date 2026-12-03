#!/usr/bin/env python3
"""Generate Journey 2 Mobile PLP suite artifacts from the J2 catalog."""
from __future__ import annotations

import csv
import re
from collections import defaultdict
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

import j1_mplp_workbook

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "Output" / "Agent_2_uiux-test-case-generator"
CATALOG = ROOT / "Output" / "Agent_1_uiux-requirements-catalog-generator" / "j2_mobile_plp_flow_from_figma.md"
REFERENCE = ROOT / "Siebel-reference" / "CSV" / "generated_mobile_plp_test_cases_from_ssj_md.csv"
REGISTRY = ROOT / "test_data_tokens_template.csv"
REFERENCE_DATA = ROOT / "New_CSV-Template" / "TOM_Data_globalized.xlsx"
PROFILE = ROOT / "Existing_Customer_Sales_Calculator_Custom_Instruction.md"
CSV_OUT = OUT / "j2_mobile_plp_test_cases_from_requirements.csv"
CASE_BOOK = OUT / "j2_testcases_all.xlsx"
CASE_SHEET = "j2_mobile_plp_test_cases"
DATA_BOOK = OUT / "j2_mobile_plp_TOM_Data.xlsx"
TRACE_OUT = OUT / "j2_traceability_matrix.csv"
REPORT_OUT = OUT / "j2_coverage_report.md"
CSV_COLUMNS = ["TOM_NUM", "User_Journey", "TOM Description", "Order_Steps", "Post_Verification"]
CASE_COLUMNS = ["TOM_NUM", "User_Journey", "TOM Description", "Order_Steps", "Target Page", "Executed", "JSON Fetched", "JSON Output Files"]
SETUP = [
    "Open {{ENV_URL}}.",
    "Enter {{ENV_USERNAME}} in User ID.",
    "Enter {{ENV_PASSWORD}} in Password.",
    "Click Login.",
    "Open the {{MSISDN_SEARCH_VIEW}} view.",
    "Enter {{EXISTING_POSTPAY_MSISDN}} in the MSISDN search field.",
    "Click the {{EXISTING_POSTPAY_MSISDN}} MSISDN link.",
    "Click Sales Calculator in the Asset section.",
    "Select {{EXISTING_BILLING_ACCOUNT}} in the Billing Account list.",
    "Click Launch Sales Calculator.",
    "Wait for the Coverage check results to finish loading.",
    "Wait for the Primary Address field under Address Information to show {{EXISTING_PRIMARY_ADDRESS}}.",
    "Click Next.",
    "Wait for the Sales calculator page to finish loading.",
]
# Profile Section 3.1 (D/E): only TOM_01 opens edit mode and fills in a new address.
ADDRESS_EDIT_STEPS = [
    "Click Edit beside Address Information.",
    "Wait for the Address Information edit fields to be displayed.",
    "Click Change Address.",
    "Enter {{ADDRESS_SEARCH}} in the PSMA Address search field.",
    "Select {{ADDRESS_RESULT_TEXT}} from the PSMA address suggestions.",
    "Wait for the selected address to be displayed in Primary Address.",
    # Discard keeps the customer's recorded address unchanged for reruns.
    "Click Discard.",
    "Wait for the Address Information edit fields to close.",
]
ADDRESS_CHECKS = [
    "Coverage check: under Address Information, the Primary Address field is displayed.",
    "Coverage check: the Primary Address field shows {{EXISTING_PRIMARY_ADDRESS}}.",
    "Coverage check: a Shipping Address label is displayed beside Primary Address.",
    "Coverage check: the text under Shipping Address is \"Same as primary address\".",
    "Coverage check: an Edit button is displayed beside Address Information.",
    "Coverage check (after Edit): Primary Address, PSMA Address search field, Change Address button, Manual Address check box, Shipping Address, and Same as primary address check box are displayed.",
    "Coverage check (after Edit): Discard and Save buttons are displayed.",
    "Coverage check (edit mode): after Change Address and the PSMA search, the selected {{ADDRESS_SEARCH}} address is filled in Primary Address.",
    "Coverage check (after Discard): Primary Address shows {{EXISTING_PRIMARY_ADDRESS}}.",
]
EDIT_TOMS = {4, 5, 33, 34, 35, 36, 45, 47, 54, 55, 57, 58, 59, 60, 70, 71}
MSG_MAX_SERVICES = "Adding more than 10 services into a quote is not allowed."
MSG_MAX_WEARABLES = "Maximum of 5 wearables only allowed. Please select less wearables."
MSG_MAX_ACCESSORIES = "Please select less Accessories and refer the customer to a store to purchase any additional accessories outright."
BANNED_LEADING = re.compile(r"^\d+\.\s*(Observe|Verify|Check|Confirm|Ensure|Validate|Inspect|Note|See|Make sure|Attempt|Try)\b", re.I)
BANNED_TERMS = re.compile(r"\b(compatible|available|eligible|valid|supported|offered|suitable|appropriate|any|some|a device|a plan|a service|an item|if applicable|as needed|when offered|etc\.)\b", re.I)

# The reference supplies inventory only. These actions use controls and outcomes
# present in the J2 catalog/HLD; test data and behavior gaps are recorded below.
SCENARIOS = {
    1: ([], ["The Sales calculator screen shows the Session Id, Customer Id, and Customer name applet details, with a white background for these fields."]),
    2: (["Open the Mobile phones tab."], ["Search, Sort by, Filter by brand, product options, Check store stock, and plan details are shown where specified in the catalog."]),
    3: (["Open the Mobile phones tab.", "Click the next arrow on the device carousel.", "Click the previous arrow on the device carousel."], ["The listing shows its item range and total count."]),
    4: (["Leave all device cards unselected.", "Leave all plan tiles unselected.", "Click Update cart."], ["Message shown: \"Please select plan or device.\"", "No cart update is shown for the rejected selection."]),
    5: (["Select a mobile device card.", "Leave all plan tiles unselected.", "Click Update cart."], ["Message shown: \"Please select plan.\""]),
    6: (["Select a mobile rate plan tile.", "Click Clear selection."], ["The selected plan shows Selected before Clear selection is used."]),
    7: (["Select a mobile device card.", "Select a mobile rate plan tile."], ["The selected device and rate plan show Selected; the available list refreshes to compatible choices."]),
    8: (["Click Add new service.", "Open the Mobile phones tab.", "Select a mobile device card.", "Select a mobile rate plan tile.", "Click Add to cart.", "Wait for New service 1 to be displayed in New services."], ["The selected products are shown under New services after Add to cart."]),
    9: (["Click Add new service.", "Open the Mobile phones tab.", "Select a mobile device card.", "Select a mobile rate plan tile.", "Click Add to cart.", "Wait for New service 1 to be displayed in New services."], ["Message shown: \"Cart updated. Changes have been made to your order successfully. Select a new item below, edit another service or click Create quote or Create order to continue.\""]),
    10: (["Click Add new service.", "Open the Mobile phones tab.", "Select a mobile device card.", "Select a mobile rate plan tile.", "Click Add to cart.", "Wait for New service 1 to be displayed in New services.", "Click Add new service.", "Open the Mobile phones tab.", "Select a mobile device card.", "Select a mobile rate plan tile.", "Click Add to cart.", "Wait for New service 2 to be displayed in New services."], ["New services shows the added service entries."]),
    11: (["Click Add new service.", "Select a mobile device card.", "Select a mobile rate plan tile.", "Click Add to cart.", "Wait for New service 1 to be displayed in New services.", "Click Add new service.", "Select a mobile device card.", "Select a mobile rate plan tile.", "Click Add to cart.", "Wait for New service 2 to be displayed in New services.", "Click Remove service on the New service 2 row.", "Click {{REMOVE_CONFIRM_BUTTON}} in the removal confirmation dialog.", "Wait for New services to finish refreshing."], ["The removed service is no longer shown in New services."]),
    12: (["Click Add new service.", "Select a mobile device card.", "Select a mobile rate plan tile.", "Click Add to cart.", "Wait for New service 1 to be displayed in New services.", "Click Add new service.", "Select a mobile device card.", "Select a mobile rate plan tile.", "Click Add to cart.", "Wait for New service 2 to be displayed in New services.", "Click Remove all new services.", "Click {{REMOVE_CONFIRM_BUTTON}} in the removal confirmation dialog.", "Wait for New services to finish refreshing."], ["New services is empty after Remove all new services."]),
    13: (["Select a mobile device card.", "Select a mobile rate plan tile.", "Click Clear selection."], ["Selected state is cleared from the product and plan selections."]),
    14: (["Click Add new service.", "Open the Mobile phones tab."], ["Same as coverage check is disabled if a service qualification check has not been performed."]),
    15: (["Click Add new service.", "Open the Mobile phones tab.", "Tick the Same as coverage check checkbox.", "Select a mobile device and rate plan.", "Click Add to cart."], ["Suburb, postcode, and state are populated from the coverage-check address when Same as coverage check is selected."]),
    16: (["Open the Mobile phones tab.", "Enter a search term in Search.", "Click Search."], ["The catalog does not define the expected search-result behavior."]),
    17: (["Open the Mobile phones tab.", "Open the Sort by drop-down.", "Select Most Popular."], ["Most Popular is a listed sort option; its ordering behavior is not specified."]),
    18: (["Open the Mobile phones tab.", "Open the Sort by drop-down.", "Select Price (High)."], ["Price (High) is a listed sort option."]),
    19: (["Open the Mobile phones tab.", "Open the Sort by drop-down.", "Select Price (Low)."], ["Price (Low) is a listed sort option; the HLD sorting description is ambiguous."]),
    20: (["Open the Mobile phones tab.", "Open the Filter by brand drop-down.", "Select a brand option."], ["The brand filter control and listed brand options are shown."]),
    21: (["Open the Mobile phones tab.", "Select a mobile device card.", "Click Check store stock on the selected device."], ["The store-stock check is available for a selected device."]),
    22: (["Open the Mobile phones tab."], ["The product listing shows the returned In stock state where applicable."]),
    23: (["Open the Mobile phones tab.", "Enter a shipping postcode.", "Click Search.", "Search for a low-stock device.", "Click Search.", "Search for a back-order device.", "Click Search.", "Search for a non-orderable device.", "Click Search."], ["The listing displays the returned Low Stock, Back-order, and Out of Stock states for the specified device cards."]),
    24: (["Open the Mobile phones tab.", "Enter a shipping postcode.", "Click Search.", "Search for a device with an RTSA error.", "Click Search."], ["Message shown: \"Stock availability and/or Estimated Shipment Date (ESD) check failed. Please check stock and/or ESD manually and raise a Siebel Support ticket if you continue to receive this error.\""]),
    25: (["Open the Mobile phones tab."], ["Plan cards show Plan name, Contract type, National calls, National SMS, IDD Zone 1, IDD Zone 2, Critical information summary, and Rates and charges."]),
    26: (["Open the Mobile phones tab.", "Click Critical information summary on a plan card.", "Navigate back.", "Click Rates and charges on the plan card."], ["The catalog names Critical information summary and Rates and charges controls but does not define their destinations."]),
    27: (["Add ten mobile services, then attempt to add an eleventh service."], ["Message shown: \"Adding more than 10 services into a quote is not allowed.\""]),
    28: (["Click View purchase & offer details."], ["Purchase & offer details shows service and offer information, with offer impacts highlighted in yellow."]),
    29: (["Click View purchase & offer details.", "Click Close."], ["The Purchase & offer details panel closes and returns to the Sales Calculator."]),
    30: (["Click Calculate Bundle & Save."], ["The bundle-and-save result is shown."]),
    31: (["Click Calculate Bundle & Save.", "Open the Wearables tab.", "Open the Mobile phones tab."], ["Message shown: \"Bundle and save calculation is completed.\""]),
    32: (["Add the required non-eligible products to the cart.", "Click Calculate Bundle & Save."], ["Message shown: \"The items in your cart are not eligible for bundle and save.\""]),
    33: (["Select an alternate device storage option.", "Click Update cart.", "Click Create quote."], ["Message shown: \"Values not updated. Some items in your cart need final values to be calculated before proceeding. Please click Calculate Bundle & Save to update pricing and proceed.\""]),
    34: (["Select an alternate device storage option.", "Click Update cart.", "Click Create quote.", "Click Calculate Bundle & Save in the Values not updated prompt.", "Wait for the message \"Bundle and save calculation is completed.\" to be displayed.", "Click Create quote."], ["Message shown: \"Bundle and save calculation is completed.\""]),
    35: (["Wait for the Edit service page to finish loading."], ["The Edit service header identifies the selected existing mobile service."]),
    36: (["Wait for the Edit service page to finish loading.", "Click Cancel editing."], ["The existing service remains unchanged after editing is cancelled."]),
    37: (["Click Create quote."], ["The quote summary page is shown, where the order is created from."]),
    38: (["Click Create order."], ["The order is created from the quote summary page."]),
    39: (["Click Save quote and exit."], ["Save quote and exit is shown; the destination and resume flow are not specified in the catalog."]),
    40: (["Open the Tablets & MBB tab."], ["The Tablets & MBB tab is visible; listing and selection details are not fully specified in the J2 catalog."]),
    41: (["Open the Tablets & MBB tab.", "Select a plan tile.", "Select a product card.", "Click Clear selection."], ["Selected state is cleared."]),
    42: (["Open the Bundles tab."], ["The Bundles tab is visible; listing and selection behavior are not specified in the catalog."]),
    43: (["Open the Bundles tab.", "Select a bundle card.", "Click Clear selection."], ["Bundle selection behavior is not specified in the catalog."]),
    44: (["Open the Wearables tab."], ["Wearable IMEI / serial # and EID are editable table cells.", "If Next is clicked without entering the wearable input, table cell error validation is shown."]),
    45: (["Open the Wearables tab.", "Select six wearable cards.", "Click Update cart."], ["Message shown: \"Maximum 5 wearables only allowed\""]),
    46: (["Open the Accessories tab."], ["Accessories and wearables show the payment plan, product details, and text fields.", "Accessory IMEI / serial # and EID show \"N/A\" when not supplied. The APP payment-term control is not covered by the attached reference."]),
    47: (["Open the Accessories tab.", "Select eleven accessory cards.", "Click Update cart."], ["Message shown: \"Please select less Accessories and refer the customer to a store to purchase any additional accessories outright.\""]),
    48: (["Open the Accessories tab.", "Enter a delivery postcode in Check delivery estimate.", "Click Search."], ["The catalog does not specify accessory delivery-estimate behavior for J2."]),
    49: (["Open the Tablets & MBB tab.", "Open the Bundles tab.", "Open the Wearables tab.", "Open the Accessories tab.", "Open the Mobile phones tab."], ["The category tabs are visible in the Sales Calculator journey."]),
    50: (["Open the Mobile phones tab.", "Open the Tablets & MBB tab.", "Open the Bundles tab.", "Open the Wearables tab.", "Open the Accessories tab.", "Open the Mobile phones tab."], ["The catalog shows the Sales Calculator action area and category tabs."]),
    51: (["Open the Mobile phones tab.", "Select a SIM-only plan.", "Click + on the SIM-only plan quantity control.", "Select a mobile device card.", "Click - on the SIM-only plan quantity control.", "Select a mobile device card."], ["A device cannot be selected while a SIM-only plan quantity is greater than one."]),
    52: (["Open the Mobile phones tab.", "Select a mobile rate plan tile."], ["The selected plan shows Selected and the device list refreshes to compatible choices."]),
    53: (["Open the Mobile phones tab.", "Select a mobile rate plan tile.", "Select a device outside the compatible choices."], ["The catalog does not supply an incompatible-device fixture for this J2 scenario."]),
    54: (["Open the Mobile phones tab.", "Enter a shipping postcode.", "Select a device storage option.", "Select an alternate device storage option."], ["The HLD specifies stock refresh when device capacity changes."]),
    55: (["Open the Mobile phones tab.", "Enter a shipping postcode.", "Select a device colour option.", "Select an alternate device colour option."], ["The HLD specifies stock refresh when device colour changes."]),
    56: (["Open the Mobile phones tab.", "Enter a shipping postcode.", "Enter the second device name in Search.", "Click Search.", "Open the second device card."], ["The HLD specifies stock refresh when a device is searched."]),
    57: (["Open the Wearables tab.", "Select a wearable.", "Select a wearable colour option."], ["J2 wearable colour details and test data are not specified in the catalog."]),
    58: (["Open the Wearables tab.", "Select a wearable.", "Select a wearable case-size option."], ["J2 wearable case-size details and test data are not specified in the catalog."]),
    59: (["Open the Wearables tab.", "Select a wearable.", "Select a wearable band option."], ["J2 wearable band details and test data are not specified in the catalog."]),
    60: (["Open the Wearables tab.", "Select a wearable.", "Select a wearable band-size option."], ["J2 wearable band-size details and test data are not specified in the catalog."]),
    61: (["Open the Mobile phones tab.", "Enter a shipping postcode.", "Click Search.", "Search for a low-stock device.", "Click Search."], ["The {{SKU_LOW_STOCK}} device card shows Low Stock."]),
    62: (["Open the Mobile phones tab.", "Enter a shipping postcode.", "Click Search.", "Search for a back-order device.", "Click Search."], ["The {{SKU_BACKORDER}} device card shows Back-order and its replenishment date."]),
    63: (["Open the Mobile phones tab.", "Enter a shipping postcode.", "Click Search.", "Search for a non-orderable device.", "Click Search."], ["The {{SKU_NON_ORDERABLE}} device card shows Out of Stock."]),
    64: (["Open the Mobile phones tab.", "Click Check store stock before selecting a device.", "Select a mobile device card.", "Click Check store stock on the selected device."], ["A store-stock check requires a selected device and uses the selected device and postcode."]),
    65: (["Open the Mobile phones tab.", "Select a mobile device and rate plan.", "Click the next arrow on the device carousel.", "Click the previous arrow on the device carousel."], ["The listing shows its item range and total count; selection persistence is not specified."]),
    66: (["Open the Mobile phones tab.", "Select a brand in Filter by brand.", "Click the next arrow on the device carousel.", "Click the previous arrow on the device carousel."], ["The brand filter control and item range are shown; filter persistence is not specified."]),
    67: (["Open the Mobile phones tab.", "Select two mobile rate plan tiles.", "Click Add to cart."], ["Each selected rate plan is added under a separate service."]),
    68: (["Open the Wearables tab.", "Select a wearable before selecting a device or rate plan."], ["Device or rate-plan selection is required before wearable selection, as stated in the HLD."]),
    69: (["Open the Accessories tab.", "Select an accessory before selecting a device or rate plan."], ["Device or rate-plan selection is required before accessory selection, as stated in the HLD."]),
    70: (["Open the Mobile phones tab.", "Select a rate plan.", "Select Device care before selecting a device."], ["Device-care prerequisite behavior is not specified in the J2 catalog."]),
    71: (["Open the Wearables tab.", "Select a wearable.", "Open the Accessories tab.", "Select an accessory.", "Click Update cart.", "Click Save quote and exit."], ["The catalog does not specify save/resume persistence for these selections."]),
}

CART_UPDATED = "Cart updated. Changes have been made to your order successfully. Select a new item below, edit another service or click Create quote or Create order to continue."
BUNDLE_DONE = "Bundle and save calculation is completed."
FOOTER = "Calculate Bundle & Save, View purchase & offer details, Create quote, and Create order"

# Post_Verification limited to J2 catalog/HLD evidence; open behaviour stays in CASE_GAPS.
SCENARIOS.update({
    1: ([], ADDRESS_CHECKS + [
        "Sales calculator is shown with Customer details: customer name, Active services, Approved services, Equipment limit remaining, and Credit check status.",
        "Existing services lists {{EXISTING_POSTPAY_MSISDN}} with its plan, product, service status, View EEF, and Edit.",
        "Coverage check results show the searched address and the Mobile coverage results.",
        "Tabs Mobile phones, Tablets & MBB, Bundles, Wearables, and Accessories are shown.",
        f"The price summary shows {FOOTER}.",
    ]),
    2: (["Open the Mobile phones tab."], [
        "Mobile phones tab shows Search, Sort by (Most popular), Filter by brand (Apple, Samsung, Google, Other), and Suburb or postcode with Same as coverage check.",
        "Mobile product cards show Brand name, Product name, In stock, From, Storage, Colour, Payment term, Device care, and Check store stock.",
        "Plan cards show Plan name, Contract type, National calls, National SMS, IDD Zone 1, IDD Zone 2, Critical information summary, and Rates and charges.",
    ]),
    3: (["Open the Mobile phones tab.", "Click the next arrow on the device carousel.", "Click the previous arrow on the device carousel."], ["Pagination shows the displayed item range and total number of items after each carousel move.", "The Mobile phones tab remains selected."]),
    4: (["Leave all device cards unselected.", "Leave all plan tiles unselected.", "Click Update cart."], ["Message shown: \"Please select plan or device.\"", "Cart updated is not shown.", "The {{EXISTING_POSTPAY_MSISDN}} row remains marked Currently editing."]),
    5: (["Select a mobile device card.", "Leave all plan tiles unselected.", "Click Update cart."], ["Message shown: \"Please select plan.\"", "Cart updated is not shown.", "The {{EXISTING_POSTPAY_MSISDN}} row remains marked Currently editing."]),
    6: (["Open the Mobile phones tab.", "Select a mobile rate plan tile.", "Click Clear selection."], ["The {{PLAN_1}} plan tile shows Selected before Clear selection.", "After selecting {{PLAN_1}}, the device list refreshes to devices compatible with {{PLAN_1}} (HLD).", "After Clear selection, {{PLAN_1}} no longer shows Selected."]),
    7: (["Open the Mobile phones tab.", "Select a mobile device card.", "Select a mobile rate plan tile."], ["After selecting {{DEVICE_1}}, the rate-plan list refreshes to plans compatible with {{DEVICE_1}} (HLD).", "The {{DEVICE_1}} device card and the {{PLAN_1}} plan tile show Selected.", "New services is unchanged until Add to cart is clicked (HLD)."]),
    8: ([], ["New services shows New service 1 with {{PLAN_1}} and {{DEVICE_1}}, with Edit and Remove actions.", "The price summary shows Recurring charges, One time charges, Due today, and Next expected monthly bill."]),
    9: ([], [f"Message shown: \"{CART_UPDATED}\"", "New services shows New service 1."]),
    10: ([], ["New services shows New service 1 with {{PLAN_1}} and {{DEVICE_1}}.", "New services shows New service 2 with {{PLAN_2}} and {{DEVICE_2}}."]),
    11: ([], ["New service 2 is no longer shown in New services.", "New service 1 with {{PLAN_1}} and {{DEVICE_1}} remains in New services."]),
    12: ([], ["New services shows \"No new services added\".", "Existing services still lists {{EXISTING_POSTPAY_MSISDN}}."]),
    13: (["Open the Mobile phones tab.", "Select a mobile device card.", "Select a mobile rate plan tile.", "Click Clear selection."], ["{{DEVICE_1}} and {{PLAN_1}} show Selected before Clear selection.", "After Clear selection, neither {{DEVICE_1}} nor {{PLAN_1}} shows Selected.", "New services is unchanged."]),
    14: (["Open the Mobile phones tab."], ["Same as coverage check is disabled when a service qualification check has not been performed (HLD)."]),
    15: (["Open the Mobile phones tab.", "Tick the Same as coverage check checkbox."], ["Suburb, postcode, and state are populated from the coverage-check address (HLD).", "The Same as coverage check checkbox is ticked."]),
    16: (["Open the Mobile phones tab.", "Enter a search term in Search.", "Click Search."], ["{{SEARCH_KEYWORD}} remains entered in Search.", "Device stock status is refreshed for the searched device (HLD RTSA refresh trigger)."]),
    17: (["Open the Mobile phones tab.", "Open the Sort by drop-down.", "Select Most Popular."], ["Sort by shows Most Popular.", "The Mobile phones tab remains selected."]),
    18: (["Open the Mobile phones tab.", "Open the Sort by drop-down.", "Select Price (High)."], ["Sort by shows Price (High).", "The Mobile phones tab remains selected."]),
    19: (["Open the Mobile phones tab.", "Open the Sort by drop-down.", "Select Price (Low)."], ["Sort by shows Price (Low).", "The Mobile phones tab remains selected."]),
    20: (["Open the Mobile phones tab.", "Open the Filter by brand drop-down.", "Select a brand option."], ["Filter by brand lists Apple, Samsung, Google, and Other.", "Filter by brand shows {{BRAND_FILTER}} selected.", "The Mobile phones tab remains selected."]),
    21: (["Open the Mobile phones tab.", "Select a mobile device card.", "Click Check store stock on the selected device."], ["Check store stock is shown on the {{DEVICE_1}} device card.", "The store-stock check uses the selected {{DEVICE_1}} and the entered postcode (HLD)."]),
    22: (["Open the Mobile phones tab."], ["Each displayed mobile device card shows its returned stock status, including In stock where returned (HLD)."]),
    25: (["Open the Mobile phones tab."], ["Plan cards show Plan name, Contract type, National calls, National SMS, IDD Zone 1, IDD Zone 2, Critical information summary, and Rates and charges."]),
    26: (["Open the Mobile phones tab.", "Click Critical information summary on the {{PLAN_1}} plan card.", "Navigate back.", "Click Rates and charges on the {{PLAN_1}} plan card."], ["Critical information summary and Rates and charges are clickable on the {{PLAN_1}} plan card."]),
    27: (["Add ten mobile services, then attempt to add an eleventh service."], [f"Message shown: \"{MSG_MAX_SERVICES}\"", "New services shows New service 1 to New service 10 only."]),
    28: (["Click View purchase & offer details."], [
        "Purchase & offer details is shown over the Sales calculator with the Gaining / Losing offers and Cost information tabs.",
        "Account level products and Existing services are shown, including {{EXISTING_POSTPAY_MSISDN}} with its service status.",
        "Message shown: \"Offer impacts are highlighted in yellow.\"",
        "Close is shown.",
    ]),
    29: (["Click View purchase & offer details.", "Click Close."], ["The Purchase & offer details panel is closed.", "The Sales calculator page is shown with Existing services unchanged."]),
    30: ([], [f"One bundle-and-save result is shown: \"{BUNDLE_DONE}\" or \"The items in your cart are not eligible for bundle and save.\"", "New service 1 remains in New services."]),
    31: ([], [f"Message shown: \"{BUNDLE_DONE}\"", "New service 1 remains in New services after switching tabs."]),
    32: (["Add the required non-eligible products to the cart.", "Click Calculate Bundle & Save."], ["Message shown: \"The items in your cart are not eligible for bundle and save.\""]),
    33: (["Select a mobile rate plan tile.", "Select a mobile device card.", "Select an alternate device storage option.", "Click Update cart.", f"Wait for the message \"{CART_UPDATED}\" to be displayed.", "Click Create quote."], ["Message shown: \"Values not updated. Some items in your cart need final values to be calculated before proceeding. Please click Calculate Bundle & Save to update pricing and proceed.\"", "The Sales calculator page remains displayed."]),
    34: (["Select a mobile rate plan tile.", "Select a mobile device card.", "Select an alternate device storage option.", "Click Update cart.", f"Wait for the message \"{CART_UPDATED}\" to be displayed.", "Click Create quote.", "Click Calculate Bundle & Save.", f"Wait for the message \"{BUNDLE_DONE}\" to be displayed.", "Click Create quote."], ["Message shown: \"Values not updated. Some items in your cart need final values to be calculated before proceeding. Please click Calculate Bundle & Save to update pricing and proceed.\" after the first Create quote.", f"Message shown: \"{BUNDLE_DONE}\"", "Values not updated is not shown after the second Create quote."]),
    35: ([], ["The header shows Edit service and identifies {{EXISTING_POSTPAY_MSISDN}} and its plan.", "Cancel editing is shown.", "Existing services marks {{EXISTING_POSTPAY_MSISDN}} as Currently editing; other existing services show Unchanged.", "Show current mobiles, Show current plan, and Update cart are shown."]),
    36: (["Click Cancel editing."], ["The Edit service header is no longer shown.", "The {{EXISTING_POSTPAY_MSISDN}} row in Existing services is not marked Edited."]),
    39: ([], ["Save quote and exit is accepted from the Sales calculator page.", "The page shown after Save quote and exit is recorded; the destination is pending source clarification."]),
    40: (["Open the Tablets & MBB tab."], ["The Tablets & MBB tab is selected.", "Tablets & MBB lists products for MBB plans (HLD)."]),
    41: (["Open the Tablets & MBB tab.", "Select a plan tile.", "Select a product card.", "Click Clear selection."], ["{{TABLET_PLAN_1}} and {{TABLET_1}} show Selected before Clear selection.", "After Clear selection, neither shows Selected."]),
    42: (["Open the Bundles tab."], ["The Bundles tab is selected and its listing is displayed."]),
    43: (["Open the Bundles tab.", "Select a bundle card.", "Click Clear selection."], ["{{BUNDLE_1}} shows Selected before Clear selection.", "After Clear selection, {{BUNDLE_1}} no longer shows Selected."]),
    44: (["Open the Wearables tab."], ["The Wearables tab is selected and its listing is displayed."]),
    45: (["Open the Wearables tab.", "Select six wearable cards.", "Click Update cart."], [f"Message shown: \"{MSG_MAX_WEARABLES}\" (HLD limit: five wearables per service).", "Cart updated is not shown."]),
    46: (["Open the Accessories tab."], ["The Accessories tab is selected and its listing is displayed."]),
    47: (["Open the Accessories tab.", "Select eleven accessory cards.", "Click Update cart."], [f"Message shown: \"{MSG_MAX_ACCESSORIES}\" (HLD limit: ten accessories per service).", "Cart updated is not shown."]),
    48: (["Open the Accessories tab.", "Enter a delivery postcode in Check delivery estimate.", "Click Search."], ["{{DELIVERY_POSTCODE}} remains entered in Check delivery estimate."]),
    49: (["Open the Tablets & MBB tab.", "Open the Bundles tab.", "Open the Wearables tab.", "Open the Accessories tab.", "Open the Mobile phones tab."], ["Each category tab opens when clicked and is shown as selected.", "The Mobile phones tab is selected at the end."]),
    50: (["Open the Mobile phones tab.", "Open the Tablets & MBB tab.", "Open the Bundles tab.", "Open the Wearables tab.", "Open the Accessories tab.", "Open the Mobile phones tab."], [f"The price summary shows {FOOTER} after returning to the Mobile phones tab."]),
    51: (["Open the Mobile phones tab.", "Select a SIM-only plan.", "Click + on the SIM-only plan quantity control.", "Select a mobile device card.", "Click - on the SIM-only plan quantity control.", "Select a mobile device card."], ["With {{PLAN_SIMO}} quantity greater than one, {{DEVICE_1}} cannot be selected (HLD).", "With {{PLAN_SIMO}} quantity reduced to one, the {{DEVICE_1}} selection outcome is recorded."]),
    52: (["Open the Mobile phones tab.", "Select a mobile rate plan tile."], ["The {{PLAN_1}} plan tile shows Selected.", "The device list refreshes to devices compatible with {{PLAN_1}} (HLD)."]),
    53: (["Open the Mobile phones tab.", "Select a mobile rate plan tile.", "Select a device outside the compatible choices."], ["After selecting {{PLAN_1}}, the device list refreshes to devices compatible with {{PLAN_1}} (HLD).", "{{DEVICE_INCOMPATIBLE_WITH_PLAN_1}} does not show Selected together with {{PLAN_1}}."]),
    54: (["Enter a shipping postcode.", "Select a mobile device card.", "Select a device storage option.", "Select an alternate device storage option."], ["Stock status for {{DEVICE_1}} is refreshed after the storage changes to {{DEVICE_1_STORAGE_ALT}} (HLD)."]),
    55: (["Enter a shipping postcode.", "Select a mobile device card.", "Select a device colour option.", "Select an alternate device colour option."], ["Stock status for {{DEVICE_1}} is refreshed after the colour changes to {{DEVICE_1_COLOUR_ALT}} (HLD)."]),
    56: (["Open the Mobile phones tab.", "Enter a shipping postcode.", "Enter the second device name in Search.", "Click Search."], ["Stock status for {{DEVICE_2}} is refreshed after the search (HLD)."]),
    57: (["Open the Wearables tab.", "Select a wearable.", "Select a wearable colour option."], ["{{WEARABLE_1}} shows {{WEARABLE_1_COLOUR_ALT}} selected."]),
    58: (["Open the Wearables tab.", "Select a wearable.", "Select a wearable case-size option."], ["{{WEARABLE_1}} shows {{WEARABLE_1_CASE_SIZE_ALT}} selected."]),
    59: (["Open the Wearables tab.", "Select a wearable.", "Select a wearable band option."], ["{{WEARABLE_1}} shows {{WEARABLE_1_BAND_ALT}} selected."]),
    60: (["Open the Wearables tab.", "Select a wearable.", "Select a wearable band-size option."], ["{{WEARABLE_1}} shows {{WEARABLE_1_BAND_SIZE_ALT}} selected."]),
    64: (["Open the Mobile phones tab.", "Click Check store stock before selecting a device.", "Select a mobile device card.", "Click Check store stock on the selected device."], ["A store-stock check requires a selected device; it uses the selected {{DEVICE_1}} and postcode (HLD)."]),
    65: (["Open the Mobile phones tab.", "Select a mobile device and rate plan.", "Click the next arrow on the device carousel.", "Click the previous arrow on the device carousel."], ["Pagination shows the item range and total count after each carousel move."]),
    66: (["Open the Mobile phones tab.", "Select a brand in Filter by brand.", "Click the next arrow on the device carousel.", "Click the previous arrow on the device carousel."], ["Filter by brand shows {{BRAND_FILTER}} selected.", "Pagination shows the item range and total count after each carousel move."]),
    67: (["Open the Mobile phones tab.", "Select two mobile rate plan tiles.", "Click Add to cart."], ["The outcome of selecting {{PLAN_1}} and {{PLAN_2}} before Add to cart is recorded."]),
    68: (["Open the Wearables tab.", "Select a wearable."], ["The outcome of selecting {{WEARABLE_1}} with no device or rate plan selected is recorded."]),
    69: (["Open the Accessories tab.", "Select an accessory."], ["The outcome of selecting {{ACCESSORY_1}} with no device or rate plan selected is recorded."]),
    70: (["Open the Mobile phones tab.", "Select a mobile rate plan tile.", "Select Device care before selecting a device."], ["The outcome of selecting {{DEVICE_1_ADDON}} in Device care before a device is selected is recorded."]),
    71: (["Open the Wearables tab.", "Select a wearable.", "Open the Accessories tab.", "Select an accessory.", "Click Update cart.", f"Wait for the message \"{CART_UPDATED}\" to be displayed.", "Click Save quote and exit."], [f"Message shown: \"{CART_UPDATED}\"", "Save quote and exit is accepted after Update cart."]),
})


def quote_journey(create_order: bool) -> list[str]:
    """Existing Customer instruction steps 7-15: PLP selections through Create quote / Create order."""
    steps = [
        "Open the Mobile phones tab.",
        "Select the {{PLAN_1}} plan tile.",
        "Click Select on the {{DEVICE_1}} device card.",
        "Select the {{DEVICE_1_STORAGE}} storage option.",
        "Select the {{DEVICE_1_COLOUR}} colour option.",
        "Select the {{DEVICE_1_TERM}} payment term.",
        "Select {{DEVICE_1_ADDON}} in Device care.",
        "Open the Accessories tab.",
        "Click Select on the {{ACCESSORY_1}} accessory card.",
        "Open the Wearables tab.",
        "Click Select on the {{WEARABLE_1}} wearable card.",
        "Click Add to cart.",
        "Wait for New service 1 to be displayed in New services.",
        "Click Calculate Bundle & Save.",
        f"Wait for the message \"{BUNDLE_DONE}\" to be displayed.",
        "Click View purchase & offer details.",
        "Wait for the Purchase & offer details panel to finish loading.",
        "Click Close.",
        "Click Create quote.",
        "Wait for the Quote and Summary page to finish loading.",
    ]
    if create_order:
        steps += ["Click Create order.", "Wait for the page displayed after Create order to finish loading."]
    return steps


QUOTE_CHECKS = [
    f"Message shown: \"{CART_UPDATED}\"",
    "New services shows New service 1 with {{PLAN_1}} and {{DEVICE_1}}.",
    f"Message shown: \"{BUNDLE_DONE}\"",
    "Purchase & offer details shows Existing services for {{EXISTING_POSTPAY_MSISDN}} and New services with recurring cost, one-time cost, and total one-time charges.",
    "Message shown: \"Offer impacts are highlighted in yellow.\"",
    "The Quote and Summary page is displayed after Create quote (Existing Customer instruction step 14).",
]
SCENARIOS[37] = ([], QUOTE_CHECKS)
SCENARIOS[38] = ([], QUOTE_CHECKS + [
    "Create order is clickable on the Quote and Summary page.",
    "The page shown after Create order is recorded; its expected content is pending source clarification.",
])

# Data and behavior gaps layered over every TOM's unconfirmed launch context.
CASE_GAPS = {
    3: "Pagination interaction and selection persistence are not fully specified.",
    9: "A separate Service added toast is not established by the J2 catalog.",
    11: "Removal confirmation control/value is not specified.",
    12: "Removal confirmation control/value is not specified.",
    14: "A no-qualification existing-customer setup is not supplied.",
    16: "Search term and expected results are not supplied.",
    17: "Most Popular ordering behavior is not specified.",
    18: "Price (High) ordering behavior is not fully specified.",
    19: "Price (Low) ordering behavior is ambiguous in the HLD.",
    20: "Brand-filter result expectations are not specified.",
    23: "Forced stock-state product fixture is not supplied.",
    24: "Forced RTSA-error product fixture is not supplied.",
    26: "The destinations of plan information links are not specified.",
    27: "Eleven distinct existing-customer service fixtures are not supplied.",
    32: "A cart/product combination that yields Not eligible is not supplied.",
    33: "The steps that produce Values not updated are not fully specified.",
    34: "The Values not updated prompt trigger is not specified.",
    37: "Quote and Summary page content is not specified in the catalog; only its display is asserted.",
    38: "The destination and completion behavior of Create order are not specified.",
    39: "Save/exit destination and resume route are not specified.",
    40: "J2 Tablets & MBB product fixtures and selection behavior are not specified.",
    42: "Bundle listing and selection behavior are not specified.",
    43: "Bundle selection reset behavior is not specified.",
    44: "J2 wearable-card details and selection behavior are not specified.",
    45: "Six wearable fixtures are not supplied.",
    46: "J2 accessory-card details and APP payment-term options are not specified.",
    47: "Eleven accessory fixtures are not supplied.",
    48: "Accessory delivery-estimate behavior and postcode fixture are not specified.",
    49: "Cross-category selection and filter behavior are not specified.",
    50: "Footer-action persistence across category tabs is not specified.",
    51: "A SIM-only plan fixture and quantity-control label are not supplied.",
    53: "An incompatible device fixture is not supplied.",
    54: "A J2 shipping postcode and device-capacity fixture are not supplied.",
    55: "A J2 shipping postcode and alternate-colour fixture are not supplied.",
    56: "A J2 shipping postcode and device-search fixture are not supplied.",
    57: "J2 wearable colour data is not supplied.",
    58: "J2 wearable case-size data is not supplied.",
    59: "J2 wearable band data is not supplied.",
    60: "J2 wearable band-size data is not supplied.",
    61: "A Low Stock product fixture is not supplied.",
    62: "A Back-order product fixture is not supplied.",
    63: "A Non-Orderable product fixture is not supplied.",
    64: "A device and store-stock postcode fixture are not supplied.",
    65: "Selection persistence during pagination is not specified.",
    66: "Brand-filter persistence during pagination is not specified.",
    67: "Multi-plan selection outcome is not specified in the J2 catalog.",
    68: "The wearable prerequisite rule is not in the J2 catalog.",
    69: "The accessory prerequisite rule is not in the J2 catalog.",
    70: "Device-care prerequisite behavior is not specified.",
    71: "Save/resume destination and selection persistence are not specified.",
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def read_registry() -> dict[str, dict[str, str]]:
    return {row["Token"]: row for row in read_csv(REGISTRY)}


def parse_catalog() -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    requirements, missing = [], []
    screen = section = ""
    counters = {"Figma": 0, "HLD": 0, "Missing": 0}
    for raw in CATALOG.read_text(encoding="utf-8").splitlines():
        if raw.startswith("## "):
            screen, section = raw[3:].strip(), ""
        elif raw.startswith("### "):
            section = raw[4:].strip()
        match = re.match(r"^- \[(Figma|HLD)\] (.+)$", raw)
        miss = re.match(r"^- \[Missing\] \[(Figma|HLD)\] (.+)$", raw)
        if match and screen in {"Overview", "Journey Flow", "Screen 1 - Existing Customer Mobile PLP", "Screen 2 - Purchase & Offer Details", "HLD Enrichments"}:
            tag, text = match.groups()
            counters[tag] += 1
            requirements.append({"Requirement_ID": f"{tag[0]}-{counters[tag]:03d}", "Requirement_Section": f"{screen} / {section}".strip(" /"), "Requirement_Text": text, "Source_Tag": tag, "Coverage_Type": section or "Journey"})
        elif miss:
            tag, text = miss.groups()
            counters["Missing"] += 1
            missing.append({"Requirement_ID": f"M-{counters['Missing']:03d}", "Requirement_Section": "Missing Requirements", "Requirement_Text": text, "Source_Tag": tag, "Coverage_Type": "Gap"})
    return requirements, missing


def map_requirement(requirement: dict[str, str]) -> list[int]:
    text = requirement["Requirement_Text"].lower()
    section = requirement["Requirement_Section"].lower()
    if requirement["Source_Tag"] == "HLD":
        if "visa" in text or "equipment limit" in text or "prepayment" in text:
            return []
        if any(x in text for x in ("five wearables", "wearables per service")): return [45]
        if any(x in text for x in ("ten accessories", "accessories per service")): return [47]
        if any(x in text for x in ("ten services", "services per quote")): return [27]
        if "visa" in text: return [4, 5, 15]
        if "store-stock" in text or "store stock" in text: return [21, 64]
        if "stock" in text or "rtsa" in text or "shipment" in text: return [21, 23, 24, 54, 55, 56, 61, 62, 63]
        if "same as coverage" in text or "coverage-check address" in text: return [14, 15]
        if "sim-only" in text or "quantity" in text: return [51]
        if "compatible" in text: return [6, 7, 52, 53]
        if "please select plan" in text or "device and" in text: return [4, 5, 68, 69]
        if "voice" in text or "mbb plan" in text: return [2, 40, 41]
        return [4, 5, 8, 10, 27, 45, 47]
    if "purchase & offer details" in text or "offer" in text: return [28, 29]
    if "existing service" in text or "currently editing" in text or "edit service" in text: return [1, 35, 36]
    if "same as coverage" in text or "coverage" in text: return [14, 15]
    if "sort" in text: return [17, 18, 19]
    if "filter" in text or "brand" in text: return [20, 66]
    if "search" in text: return [16, 56]
    if "wearable" in text: return [44, 45, 57, 58, 59, 60, 68]
    if "accessor" in text: return [46, 47, 48, 69]
    if "bundle" in text: return [30, 31, 32]
    if "plan" in text or "rate plan" in text: return [5, 6, 7, 25, 26, 51, 52, 53, 67]
    if "cart" in text or "service" in text or "new services" in text: return [8, 10, 11, 12, 27, 35, 36, 67]
    if "tab" in text: return [1, 2, 40, 42, 44, 46, 49, 50]
    if "product" in text or "device" in text: return [2, 3, 7, 8, 21, 22, 54, 55, 56]
    if "message" in text or "values not updated" in text: return [4, 5, 9, 24, 31, 32, 33, 34]
    return [1, 2]


def tokens_for_rows(rows: list[dict[str, str]]) -> dict[str, list[str]]:
    output = {}
    for row in rows:
        seen = []
        for token in re.findall(r"\{\{[A-Z0-9_]+\}\}", row["Order_Steps"] + "\n" + row["Post_Verification"]):
            if token not in seen:
                seen.append(token)
        output[row["TOM_NUM"]] = seen
    return output


def format_steps(actions: list[str], tom: int = 0) -> str:
    setup = list(SETUP)
    if tom == 1:
        next_at = setup.index("Click Next.")
        setup[next_at:next_at] = ADDRESS_EDIT_STEPS
    return "\n".join(f"{index}. {step}" for index, step in enumerate(setup + actions, 1))


def create_mobile_service(service_number: int) -> list[str]:
    plan = "PLAN_1" if service_number == 1 else "PLAN_2"
    device = "DEVICE_1" if service_number == 1 else "DEVICE_2"
    return [
        "Click Add new service.",
        "Select Mobile as the service type.",
        "Open the Mobile phones tab.",
        f"Select the {{{{{plan}}}}} plan tile.",
        f"Click Select on the {{{{{device}}}}} device card.",
        f"Select the {{{{{device}_STORAGE}}}} storage option.",
        f"Select the {{{{{device}_COLOUR}}}} colour option.",
        f"Select the {{{{{device}_TERM}}}} payment term.",
        f"Select {{{{{device}_ADDON}}}} in Device care.",
        "Click Add to cart.",
        f"Wait for New service {service_number} to be displayed in New services.",
    ]


def expand_actions(tom: int, actions: list[str]) -> list[str]:
    expanded: list[str] = []
    for action in actions:
        if tom == 27 and action.startswith("Add ten mobile services"):
            for service in range(1, 12):
                expanded.append("Click Add new service.")
                expanded.append("Select Mobile as the service type.")
                expanded.append("Select the {{PLAN_1}} plan tile.")
                expanded.append("Click Select on the {{DEVICE_1}} device card.")
                expanded.append("Click Add to cart.")
                if service < 11:
                    expanded.append(f"Wait for New service {service} to be displayed in New services.")
            continue
        if action == "Select six wearable cards.":
            expanded.extend(f"Click Select on the {{{{WEARABLE_{index}}}}} wearable card." for index in range(1, 7))
            continue
        if action == "Select eleven accessory cards.":
            expanded.extend(f"Click Select on the {{{{ACCESSORY_{index}}}}} accessory card." for index in range(1, 12))
            continue
        if action == "Select a mobile device and rate plan.":
            expanded.extend(["Click Select on the {{DEVICE_1}} device card.", "Select the {{PLAN_1}} plan tile."])
            continue
        if action == "Select two mobile rate plan tiles.":
            expanded.extend(["Select the {{PLAN_1}} plan tile.", "Select the {{PLAN_2}} plan tile."])
            continue
        if action == "Select a brand in Filter by brand.":
            expanded.extend(["Open the Filter by brand drop-down.", "Select the {{BRAND_FILTER}} option."])
            continue
        if action == "Add the required non-eligible products to the cart.":
            expanded.extend([
                "Select the {{PLAN_NON_BUNDLE}} plan tile.",
                "Click Select on the {{DEVICE_NON_BUNDLE}} device card.",
                "Select the {{DEVICE_NON_BUNDLE_STORAGE}} storage option.",
                "Select the {{DEVICE_NON_BUNDLE_TERM}} payment term.",
                "Click Add to cart.",
                "Wait for New service 1 to be displayed in New services.",
            ])
            continue
        replacements = {
            "Select a mobile device card.": "Click Select on the {{DEVICE_1}} device card.",
            "Select a mobile rate plan tile.": "Select the {{PLAN_1}} plan tile.",
            "Select a device card.": "Click Select on the {{DEVICE_1}} device card.",
            "Select a plan tile.": "Select the {{PLAN_1}} plan tile.",
            "Select a plan tile.": "Select the {{TABLET_PLAN_1}} plan tile." if tom == 41 else "Select the {{PLAN_1}} plan tile.",
            "Select a product card.": "Click Select on the {{DEVICE_1}} device card.",
            "Select a product card.": "Click Select on the {{TABLET_1}} device card." if tom == 41 else "Click Select on the {{DEVICE_1}} device card.",
            "Select a bundle card.": "Click Select on the {{BUNDLE_1}} bundle card.",
            "Select a brand option.": "Select the {{BRAND_FILTER}} option.",
            "Select a SIM-only plan.": "Select the {{PLAN_SIMO}} plan tile.",
            "Increase its quantity to two.": "Click + on the {{PLAN_SIMO}} quantity control.",
            "Click + on the SIM-only plan quantity control.": "Click + on the {{PLAN_SIMO}} quantity control.",
            "Click - on the SIM-only plan quantity control.": "Click - on the {{PLAN_SIMO}} quantity control.",
            "Select APP payment term.": "Select the {{APP_PAYMENT_TERM}} option in the APP payment term drop-down.",
            "Click {{REMOVE_CONFIRM_BUTTON}} in the removal confirmation dialog.": "Click {{REMOVE_CONFIRM_BUTTON}} in the removal confirmation dialog.",
            "Enter a delivery postcode in Check delivery estimate.": "Enter {{DELIVERY_POSTCODE}} in Check delivery estimate.",
            "Enter a shipping postcode.": "Enter {{DELIVERY_POSTCODE}} in Check delivery estimate.",
            "Select a device storage option.": "Select the {{DEVICE_1_STORAGE}} storage option.",
            "Select an alternate device storage option.": "Select the {{DEVICE_1_STORAGE_ALT}} storage option.",
            "Select a device colour option.": "Select the {{DEVICE_1_COLOUR}} colour option.",
            "Select an alternate device colour option.": "Select the {{DEVICE_1_COLOUR_ALT}} colour option.",
            "Select a wearable colour option.": "Select the {{WEARABLE_1_COLOUR_ALT}} colour option.",
            "Select a wearable case-size option.": "Select the {{WEARABLE_1_CASE_SIZE_ALT}} case size option.",
            "Select a wearable band option.": "Select the {{WEARABLE_1_BAND_ALT}} band option.",
            "Select a wearable band-size option.": "Select the {{WEARABLE_1_BAND_SIZE_ALT}} band size option.",
            "Select a device outside the compatible choices.": "Click Select on the {{DEVICE_INCOMPATIBLE_WITH_PLAN_1}} device card.",
            "Search for a low-stock device.": "Enter {{SKU_LOW_STOCK}} in Search.",
            "Search for a back-order device.": "Enter {{SKU_BACKORDER}} in Search.",
            "Search for a non-orderable device.": "Enter {{SKU_NON_ORDERABLE}} in Search.",
            "Search for a device with an RTSA error.": "Enter {{SKU_RTSA_ERROR}} in Search.",
            "Enter the second device name in Search.": "Enter {{DEVICE_2}} in Search.",
            "Open the second device card.": "Open the {{DEVICE_2}} device card.",
            "Click Check store stock on the selected device.": "Click Check store stock on the {{DEVICE_1}} device card.",
            "Click Check store stock before selecting a device.": "Click Check store stock on the {{DEVICE_1}} device card.",
            "Enter a shipping postcode.": "Enter {{DELIVERY_POSTCODE}} in Check delivery estimate.",
            "Select a wearable.": "Click Select on the {{WEARABLE_1}} wearable card.",
            "Select an accessory.": "Click Select on the {{ACCESSORY_1}} accessory card.",
            "Select Device care before selecting a device.": "Select {{DEVICE_1_ADDON}} in Device care.",
            "Enter a search term in Search.": "Enter {{SEARCH_KEYWORD}} in Search.",
            "Search for a mobile device.": "Enter {{SEARCH_KEYWORD}} in Search.",
        }
        expanded.append(replacements.get(action, action))
    return expanded


def build_rows(reference: list[dict[str, str]]) -> list[dict[str, str]]:
    rows = []
    for ref in reference:
        tom = int(ref["TOM_NUM"].split("_")[1])
        actions, assertions = SCENARIOS[tom]
        if tom in {8, 9}:
            actions = create_mobile_service(1)
        elif tom == 10:
            actions = create_mobile_service(1) + create_mobile_service(2)
        elif tom == 11:
            actions = create_mobile_service(1) + create_mobile_service(2) + ["Click Remove service on the New service 2 row.", "Click {{REMOVE_CONFIRM_BUTTON}} in the removal confirmation dialog.", "Wait for New services to finish refreshing."]
        elif tom == 12:
            actions = create_mobile_service(1) + create_mobile_service(2) + ["Click Remove all new services.", "Click {{REMOVE_CONFIRM_BUTTON}} in the removal confirmation dialog.", "Wait for New services to finish refreshing."]
        elif tom in {30, 31}:
            actions = create_mobile_service(1) + ["Click Calculate Bundle & Save.", "Wait for the message \"Bundle and save calculation is completed.\" to be displayed."]
            if tom == 31:
                actions.extend(["Open the Wearables tab.", "Open the Mobile phones tab."])
        elif tom in {37, 38}:
            actions = quote_journey(tom == 38)
        elif tom == 39:
            actions = create_mobile_service(1) + ["Click Calculate Bundle & Save.", "Wait for the message \"Bundle and save calculation is completed.\" to be displayed.", "Click Save quote and exit."]
        elif tom in {28, 29}:
            actions = create_mobile_service(1) + SCENARIOS[tom][0]
        if tom == 1:
            route = []
        elif tom in EDIT_TOMS:
            route = ["Click Edit on the {{EXISTING_POSTPAY_MSISDN}} row in Existing services.", "Select Mobile in What service type was selected for editing?", "Wait for the Edit service page to finish loading."]
        else:
            route = ["Click Add new service.", "Select Mobile as the service type.", "Wait for the Add new service page to finish loading."]
        actions = expand_actions(tom, actions)
        for step in route[:2]:
            if actions and actions[0] == step:
                actions = actions[1:]
        if route:
            actions = [step for step in actions if step != route[-1]]
        actions = route + actions
        rows.append({
            "TOM_NUM": ref["TOM_NUM"],
            "User_Journey": ref["User_Journey"],
            "TOM Description": ref["TOM Description"],
            "Order_Steps": format_steps(actions, tom),
            "Post_Verification": "\n".join(f"- {assertion}" for assertion in assertions),
        })
    return rows


def write_case_csv(rows: list[dict[str, str]]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with CSV_OUT.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS, quoting=csv.QUOTE_ALL, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def page_segments(steps: list[str]) -> list[tuple[int, str]]:
    """Return (last_step, page) for each Figma page visited, in order."""
    next_at = next(i for i, s in enumerate(steps, 1) if re.sub(r"^\d+\.\s*", "", s) == "Click Next.")
    segments: list[tuple[int, str]] = [(next_at - 1, "Coverage check")]
    page, previous = "Sales calculator", "Sales calculator"
    for index in range(next_at + 2, len(steps) + 1):
        plain = re.sub(r"^\d+\.\s*", "", steps[index - 1])
        target = None
        if plain == "Click Add new service.":
            target = "Add new service"
        elif plain.startswith("Click Edit on the ") and "Existing services" in plain:
            target = "Edit service"
        elif plain == "Click View purchase & offer details.":
            target, previous = "Purchase & offer details", page
        elif plain == "Click Close." and page == "Purchase & offer details":
            target = previous
        elif plain == "Wait for the Quote and Summary page to finish loading.":
            segments.append((index - 1, page))
            page = "Quote and Summary"
            continue
        if target:
            segments.append((index, page))
            page = target
    segments.append((len(steps), page))
    return [seg for i, seg in enumerate(segments) if i == 0 or seg[0] > segments[i - 1][0]]


def split_pages(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    children = []
    for row in rows:
        steps = row["Order_Steps"].splitlines()
        for child_index, (end, page) in enumerate(page_segments(steps), 1):
            children.append({
                "TOM_NUM": f"{row['TOM_NUM']}_{child_index:02d}",
                "User_Journey": f"J2 Existing Customer {row['User_Journey']} - {page}",
                "TOM Description": f"{row['TOM Description']} - checkpoint on the {page} page",
                "Order_Steps": "\n".join(steps[:end]),
                "Target Page": page,
                "Executed": "",
                "JSON Fetched": "",
                "JSON Output Files": "",
            })
    return children


def write_case_workbook(rows: list[dict[str, str]]) -> int:
    wb = Workbook()
    ws = wb.active
    ws.title = CASE_SHEET
    ws.append(CASE_COLUMNS)
    children = split_pages(rows)
    for child in children:
        ws.append([child[column] for column in CASE_COLUMNS])
    style_sheet(ws, [16, 34, 72, 100, 28, 14, 16, 64])
    wb.save(CASE_BOOK)
    return len(children)


def style_sheet(ws, widths: list[int]) -> None:
    fill = PatternFill("solid", fgColor="245848")
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = fill
        cell.alignment = Alignment(vertical="center", wrap_text=True)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    for column, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(column)].width = width
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)


PROFILE_REQUIREMENTS = [
    ("P-001", "Primary Address field is displayed and shows the initial address.", list(range(1, 72))),
    ("P-002", "Shipping Address label beside Primary Address shows \"Same as primary address\".", [1]),
    ("P-003", "Shipping Address does not show \"Same as primary address\" when data was created without the check box (negative).", []),
    ("P-004", "Edit beside Address Information shows Primary Address, PSMA Address search field, Change Address, Manual Address check box, Shipping Address, Same as primary address check box.", [1]),
    ("P-005", "Address Information edit mode shows Discard and Save buttons.", [1]),
    ("P-006", "In Address Information edit mode a new address can be filled in (Change Address, PSMA Address search).", [1]),
]


def write_trace(rows: list[dict[str, str]], requirements: list[dict[str, str]], missing: list[dict[str, str]]) -> tuple[set[str], dict[str, list[str]]]:
    covered, mappings = set(), defaultdict(list)
    output = []
    for requirement in requirements:
        tom_numbers = map_requirement(requirement)
        if tom_numbers:
            covered.add(requirement["Requirement_ID"])
        for tom in tom_numbers:
            mappings[requirement["Requirement_ID"]].append(f"TOM_{tom:02d}")
            output.append({"TOM_NUM": f"TOM_{tom:02d}", **requirement, "Mapping_Note": "Mapped by scenario intent and requirement section; J1 reference steps were not used as product evidence."})
    for gap in missing:
        relevant = map_requirement(gap)
        for tom in relevant:
            output.append({"TOM_NUM": f"TOM_{tom:02d}", **gap, "Mapping_Note": "Source gap, not an asserted product behavior."})
    for req_id, text, toms in PROFILE_REQUIREMENTS:
        for tom in toms or [None]:
            output.append({"TOM_NUM": f"TOM_{tom:02d}" if tom else "UNCOVERED", "Requirement_ID": req_id, "Requirement_Section": "Profile 3.1 Coverage Check - Address Information", "Requirement_Text": text, "Source_Tag": "Profile", "Coverage_Type": "Negative" if req_id == "P-003" else "UI", "Mapping_Note": "Journey profile requirement; labels not present in Figma text." if tom else "Needs a new TOM outside the 71-case inventory."})
    columns = ["TOM_NUM", "Requirement_ID", "Requirement_Section", "Requirement_Text", "Source_Tag", "Coverage_Type", "Mapping_Note"]
    with TRACE_OUT.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, quoting=csv.QUOTE_ALL, lineterminator="\n")
        writer.writeheader()
        writer.writerows(output)
    return covered, mappings


def requirement_category(requirement: dict[str, str]) -> str:
    return requirement["Coverage_Type"] or "Journey"


LAUNCH_GAPS = [
    ("EXISTING_POSTPAY_MSISDN / EXISTING_BILLING_ACCOUNT", "No existing Postpay MSISDN or associated billing account is bound in the registry."),
    ("MSISDN_SEARCH_VIEW", "The Siebel view and field used to find and drill down into the MSISDN are not specified by the instruction, Figma or catalog."),
    ("Coverage check inputs", "The Existing Customer instruction says to perform Coverage check, but its inputs/controls are not specified; steps wait for the results and click Next."),
    ("Address Information labels", "Profile Section 3.1 labels (Address Information, Primary Address, Shipping Address, PSMA Address search, Change Address, Manual Address, Same as primary address, Edit, Discard, Save) are not present in the Existing Customer Figma text; exact text/capitalisation must be confirmed in the UI."),
    ("Address edit exit", "Profile Section 3.1 does not document Discard or Save behaviour. Only TOM_01 fills in a new address and clicks Discard so customer data is not changed. The Change Address/PSMA search order and the address suggestion control need UI confirmation."),
    ("Address negative case (3.1 C)", "Requires a separate customer whose shipping address was created without Same as primary address. Not added because the 71-case inventory must stay unchanged; tokens EXISTING_POSTPAY_MSISDN_SEPARATE_SHIPPING / EXISTING_BILLING_ACCOUNT_SEPARATE_SHIPPING are also not registered."),
    ("Accessory / wearable add control", "The control used to add an accessory or wearable is not named in the catalog; steps use Click Select on the card, matching the mobile device card."),
]
HOW_OVERRIDES = {
    "EXISTING_POSTPAY_MSISDN": "Request an active existing Postpay MSISDN from the test data owner for the target environment; record it in the registry.",
    "EXISTING_BILLING_ACCOUNT": "Request the billing account associated with EXISTING_POSTPAY_MSISDN from the test data owner; record it in the registry.",
    "EXISTING_PRIMARY_ADDRESS": "Request the primary address recorded for EXISTING_POSTPAY_MSISDN's customer from the test data owner (or read it from the customer record); record it in the registry.",
    "MSISDN_SEARCH_VIEW": "Record the exact Siebel view (and MSISDN field) used to search for and drill down into the MSISDN in the target environment. Not guessed.",
}


def write_data_workbook(rows, registry, tokens_by_tom):
    journeys = {row["TOM_NUM"]: row["User_Journey"] for row in rows}
    return j1_mplp_workbook.build(DATA_BOOK, rows, tokens_by_tom, journeys, registry, lambda reg, token: reg.get(token), REFERENCE_DATA, HOW_OVERRIDES)


def wording_violations(rows):
    issues = []
    for row in rows:
        for line in row["Order_Steps"].splitlines():
            plain = re.sub(r"\{\{[A-Z0-9_]+\}\}", "", line)
            if BANNED_LEADING.match(line) or BANNED_TERMS.search(plain):
                issues.append((row["TOM_NUM"], line))
    return issues


def write_report(rows, reference, requirements, missing, covered, resolved, readiness, child_count, wording):
    generated_ids = [row["TOM_NUM"] for row in rows]
    reference_ids = [row["TOM_NUM"] for row in reference]
    missing_ids = [case for case in reference_ids if case not in generated_ids]
    extra_ids = [case for case in generated_ids if case not in reference_ids]
    blocked = [tom for tom, item in readiness.items() if item["pending"]]
    conflicts = [(token, item) for token, item in resolved.items() if item["status"] == "CONFLICT"]
    pending = [(token, item) for token, item in resolved.items() if item["status"] in ("PENDING", "UNCONFIRMED")]
    uncovered = [req for req in requirements if req["Requirement_ID"] not in covered]
    pct = 100 * len(covered) / max(1, len(requirements))
    lines = [
        "# Journey 2 Existing Customer Mobile PLP Coverage Report", "",
        "## Inputs", "",
        "| Role | Selected input | Treatment |", "|---|---|---|",
        "| Requirements Catalog | `Output/Agent_1_uiux-requirements-catalog-generator/j2_mobile_plp_flow_from_figma.md` | UI and business-rule evidence |",
        "| Journey profile | `Existing_Customer_Sales_Calculator_Custom_Instruction.md` | Launch path (MSISDN, Asset, Sales Calculator, Billing Account, Coverage check) and the quote-to-order sequence for TOM_37/TOM_38 |",
        "| Token registry | `test_data_tokens_template.csv` | Authoritative token values; four J2 tokens added as Unbound |",
        "| Reference inventory | `Siebel-reference/CSV/generated_mobile_plp_test_cases_from_ssj_md.csv` | 71 IDs, User_Journey and TOM Description only; its steps are not product evidence |",
        "| Reference data workbook | `New_CSV-Template/TOM_Data_globalized.xlsx` | J1 workbook; used only for conflict detection and data-request wording |",
        "| Not used | `Siebel-reference/CSV/SSJ FULLFILLMENT_TESTCASES.xlsx` | Covers post-order fulfillment pages, not the Mobile PLP; earlier IMEI/EID assertions from it were removed |",
        "", "## Results", "",
        f"- CSV: {len(rows)} rows, columns `{', '.join(CSV_COLUMNS)}`.",
        f"- Page workbook `{CASE_BOOK.name}` / sheet `{CASE_SHEET}`: {child_count} page-specific child rows; Executed, JSON Fetched and JSON Output Files left blank.",
        f"- Missing reference IDs: {', '.join(missing_ids) or 'none'}. Extra IDs: {', '.join(extra_ids) or 'none'}.",
        f"- Requirements discovered: {len(requirements)}; covered (mapped to at least one TOM): {len(covered)}; coverage {pct:.1f}%.",
        f"- Data readiness: {len(rows) - len(blocked)} Ready, {len(blocked)} Blocked - test data.",
        f"- Order_Steps wording gate (banned leading verbs / ambiguous terms): {'PASS' if not wording else 'FAIL (' + str(len(wording)) + ' lines)'}.",
        f"- Quality gate: **{'PASS' if not uncovered and not blocked and not wording else 'FAIL'}** - "
        + "; ".join(x for x in [f"{len(uncovered)} uncovered requirements" if uncovered else "", f"{len(blocked)} TOMs blocked by test data" if blocked else "", "wording violations" if wording else ""] if x) + ".",
        "", "## Coverage by Category", "",
        "| Category | Requirements | Covered | Uncovered | Coverage |", "|---|---:|---:|---:|---:|",
    ]
    totals = defaultdict(lambda: [0, 0])
    for req in requirements:
        totals[req["Coverage_Type"] or "Journey"][0] += 1
        totals[req["Coverage_Type"] or "Journey"][1] += req["Requirement_ID"] in covered
    lines += [f"| {cat} | {t} | {c} | {t - c} | {100 * c / t:.1f}% |" for cat, (t, c) in sorted(totals.items())]
    lines += ["", "## Uncovered Requirements", ""]
    lines += [f"- {r['Requirement_ID']} [{r['Source_Tag']}] {r['Requirement_Section']}: {r['Requirement_Text']}" for r in uncovered] or ["- None."]
    lines += [
        "", "Visa-expiry and equipment-limit rules have no TOM in the 71-case reference inventory; adding cases would change the requested inventory, so they are reported here instead.",
        "", "## Material Scenario Differences vs Reference", "",
        "| TOMs | Difference |", "|---|---|",
        "| ALL | Setup replaced: J1 new-customer Site Map/address path -> Existing Customer MSISDN -> Asset -> Sales Calculator -> Billing Account -> Launch Sales Calculator -> Coverage check -> Next. |",
        "| TOM_01 | Adds profile Section 3.1 Address Information checks (Primary/Shipping Address, Edit fields, new address fill-in via Change Address/PSMA search, Discard/Save) on Coverage check before Next. |",
        "| ALL | Coverage check setup includes an Order_Steps wait for Primary Address to show `{{EXISTING_PRIMARY_ADDRESS}}`; address modification steps appear only in TOM_01, which alone asserts address details in Post_Verification. |",
        "| TOM_04, 05, 33-36, 45, 47, 54, 55, 57-60, 70, 71 | Run in Edit service mode on `{{EXISTING_POSTPAY_MSISDN}}` and use Update cart (catalog edit flow) instead of Add to cart. |",
        "| TOM_09 | Reference expects a Service added toast; J2 catalog documents only the Cart updated message, which is asserted. |",
        "| TOM_37, TOM_38 | Rebuilt from the Existing Customer instruction: plan, device, accessory, wearable, Add to cart, Calculate Bundle & Save, Purchase & offer details, Create quote, Quote and Summary, Create order. |",
        "| TOM_44, TOM_46 | Reference fulfillment IMEI/EID assertions removed; only tab listing is asserted. |",
        "| TOM_45, TOM_47, TOM_27 | Limit messages are HLD literals (also used by J1); the J2 catalog states the limits but not the text. |",
        "| TOM_67-TOM_70 | Prerequisite/multi-plan rules are not in the J2 catalog; outcome is recorded, not asserted. |",
        "", "## Profile Requirements (Section 3.1 Address Information)", "",
        "| ID | Requirement | TOMs |", "|---|---|---|",
    ]
    lines += [f"| {rid} | {text} | {'ALL (TOM_01-TOM_71)' if len(toms) == 71 else ', '.join(f'TOM_{t:02d}' for t in toms) or 'UNCOVERED'} |" for rid, text, toms in PROFILE_REQUIREMENTS]
    lines += [
        "", "## Source Clarification Needed", "",
    ]
    lines += [f"- {name}: {why}" for name, why in LAUNCH_GAPS]
    lines += [f"- TOM_{tom:02d}: {gap}" for tom, gap in sorted(CASE_GAPS.items())]
    lines += ["", "## Data Readiness", "", f"Blocked - test data ({len(blocked)}): {', '.join(blocked) or 'none'}.", "",
              "| Parameter | Status | Value | Used by TOMs |", "|---|---|---|---|"]
    used_by = defaultdict(list)
    for tom, item in readiness.items():
        for name in item["pending"]:
            used_by[name].append(tom)
    lines += [f"| {t.strip('{}')} | {i['status']} | {i['value']} | {len(used_by[t.strip('{}')])} TOMs |" for t, i in pending]
    lines += ["", "Product values come from the registry (J1-recorded). Their eligibility for the existing customer and billing account must be confirmed before execution.",
              "", "## Registry vs Reference Workbook Conflicts", ""]
    lines += [f"- `{t}`: registry `{i['value']}` used; reference workbook `{i['ref']}`." for t, i in conflicts] or ["- None."]
    if wording:
        lines += ["", "## Wording Violations", ""] + [f"- {tom}: {line}" for tom, line in wording]
    lines += ["", "## Missing Source Requirements (from catalog)", ""] + [f"- [{g['Source_Tag']}] {g['Requirement_Text']}" for g in missing]
    lines += ["", "## Outputs", "", f"- `{CSV_OUT.name}`", f"- `{CASE_BOOK.name}`", f"- `{DATA_BOOK.name}`", f"- `{TRACE_OUT.name}`", f"- `{REPORT_OUT.name}`", ""]
    REPORT_OUT.write_text("\n".join(lines), encoding="utf-8")
    return blocked, uncovered


def main() -> None:
    reference = read_csv(REFERENCE)
    if len(reference) != 71:
        raise SystemExit(f"Expected 71 reference rows; found {len(reference)}")
    rows = build_rows(reference)
    registry = read_registry()
    tokens_by_tom = tokens_for_rows(rows)
    for tom, tokens in tokens_by_tom.items():
        for token in tokens:
            if token not in registry:
                raise SystemExit(f"Undeclared token {token} in {tom}")
    for row in rows:
        if list(row) != CSV_COLUMNS:
            raise SystemExit(f"Schema mismatch in {row['TOM_NUM']}")
    wording = wording_violations(rows)
    write_case_csv(rows)
    child_count = write_case_workbook(rows)
    resolved, readiness, _ = write_data_workbook(rows, registry, tokens_by_tom)
    requirements, missing = parse_catalog()
    covered, _ = write_trace(rows, requirements, missing)
    blocked, uncovered = write_report(rows, reference, requirements, missing, covered, resolved, readiness, child_count, wording)
    print(f"rows={len(rows)} children={child_count} blocked={len(blocked)} uncovered={len(uncovered)} wording={len(wording)}")
    for tom, line in wording[:20]:
        print("WORDING", tom, line)


if __name__ == "__main__":
    main()
