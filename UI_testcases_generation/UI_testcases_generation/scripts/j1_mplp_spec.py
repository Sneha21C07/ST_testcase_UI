"""Journey 1 (Mobile PLP) specification: setup, macros, TOM sequences, Post_Verification and
requirement mapping. Source of truth: J1_MPLP_Custom_Instruction_v2.md (sections 4-7),
Output/Agent_1.../mobile_plp_flow_from_figma.md (catalog) and the HLD for exact message text.

Placeholders are written as <<TOKEN>> and converted to {{TOKEN}} when the CSV is built.
"""

SETUP = [
    "Open <<ENV_URL>>.",
    "Enter <<ENV_USERNAME>> in User ID.",
    "Enter <<ENV_PASSWORD>> in Password.",
    "Click Login.",
    "Open Application Menu and click Site Map.",
    "Enter <<SITEMAP_FILTER>> in the Site Map filter.",
    "Click the Sales calculator link.",
    "Enter <<CUSTOMER_FIRST_NAME>> in First name.",
    "Enter <<CUSTOMER_LAST_NAME>> in Last name.",
    "Click Enter new customer details.",
    "Enter <<ADDRESS_SEARCH>> in Address lookup Search.",
    "Click the address result whose text matches <<ADDRESS_RESULT_TEXT>>.",
    "Wait for the Coverage check page to finish loading.",
    "Click Next.",
]
SETUP_NO_COVERAGE = SETUP[:10]

MSG_CART_UPDATED = "Cart updated"
MSG_CART_SUCCESS = "Changes have been made to your order successfully."
MSG_SERVICE_ADDED = "Service added to cart."
MSG_BUNDLE_DONE = "Bundle and save calculation is completed."
MSG_BUNDLE_NOT_ELIGIBLE = "The items in your cart are not eligible for bundle and save."
MSG_MAX_SERVICES = "Adding more than 10 services into a quote is not allowed."
MSG_SELECT_OTHER_VARIANT = "Please select another colour/storage option"
MSG_RTSA_ERROR = ("Stock availability and/or Estimated Shipment Date (ESD) check failed. Please check stock "
                  "and/or ESD manually and raise a Siebel Support ticket if you continue to receive this error.")
MSG_PLAN_OR_DEVICE = "Please select plan or device."
MSG_PLAN_ONLY = "Please select plan."
MSG_MAX_WEARABLES = "Maximum of 5 wearables only allowed. Please select less wearables."
MSG_MAX_ACCESSORIES = ("Please select less Accessories and refer the customer to a store to purchase any "
                       "additional accessories outright.")
MSG_BACKORDER = "Device will ship from (replenishment date)"
MSG_VALUES_TITLE = "Values not updated"
MSG_VALUES_BODY = ("Some items in your cart need final values to be calculated before proceeding. Please click "
                   "Calculate Bundle & Save to update pricing and proceed.")


# ---------------------------------------------------------------- atomic step helpers
def tab(name):
    return ["Open the %s tab." % name]


MP = tab("Mobile phones")


def sel_plan(t):
    return ["Select the <<%s>> plan tile." % t]


def open_device(t):
    return ["Open the <<%s>> device card." % t]


def click_select(t, kind="device"):
    return ["Click Select on the <<%s>> %s card." % (t, kind)]


def brand(tok):
    return ["Open the Filter by brand drop-down.", "Select the <<%s>> option." % tok]


def sort_by(option):
    return ["Open the Sort by drop-down.", "Select the %s option." % option]


def delivery():
    return ["Enter <<DELIVERY_POSTCODE>> in Check delivery estimate.", "Click Search in Check delivery estimate."]


NEXT = ["Click the next arrow on the device carousel."]
PREV = ["Click the previous arrow on the device carousel."]
CLEAR = ["Click Clear selection."]
ADD_TO_CART = ["Click Add to cart."]


def wait_service(n):
    return ["Wait for New service %d to be displayed in New services." % n]


# ---------------------------------------------------------------- business action macros (section 6)
def cs1(wait=True):
    s = (sel_plan("PLAN_1") + open_device("DEVICE_1")
         + ["Select the <<DEVICE_1_STORAGE>> storage option.",
            "Select the <<DEVICE_1_COLOUR>> colour option.",
            "Select the <<DEVICE_1_TERM>> payment term.",
            "Add <<DEVICE_1_ADDON>>."]
         + ADD_TO_CART)
    return s + (wait_service(1) if wait else [])


def cs2():
    return (["Click Add new service."] + sel_plan("PLAN_2") + open_device("DEVICE_2")
            + ["Select the <<DEVICE_2_STORAGE>> storage option.",
               "Select the <<DEVICE_2_COLOUR>> colour option.",
               "Select the <<DEVICE_2_TERM>> payment term.",
               "Select <<DEVICE_2_ADDON>> in Device care."]
            + ADD_TO_CART + wait_service(2))


def rs(n):
    return ["Click Remove service on the New service %d row." % n,
            "Click <<REMOVE_CONFIRM_BUTTON>> in the removal confirmation dialog.",
            "Wait for New services to finish refreshing."]


def rsa():
    return ["Click Remove all new services.",
            "Click <<REMOVE_CONFIRM_BUTTON>> in the removal confirmation dialog.",
            "Wait for New services to finish refreshing."]


WAIT_BUNDLE = ['Wait for the message "%s" to be displayed.' % MSG_BUNDLE_DONE]


def calc():
    return ["Click Calculate Bundle & Save."] + WAIT_BUNDLE


def cq():
    return ["Click Create quote.", "Wait for the quote page to finish loading."]


def co():
    return ["Click Create order.", "Wait for the order page to finish loading."]


def edit(n):
    return ["Click Edit on the New service %d row." % n,
            'Wait for the edit page header "You are editing New service %d" to be displayed.' % n,
            "Select the <<DEVICE_1_STORAGE_ALT>> storage option.",
            "Click Save and add to cart."] + wait_service(n)


def pick(n, wait=True):
    s = ["Click Add new service.",
         "Read the names of all plan tiles displayed on the Mobile phones tab and store them as <<RUNTIME_PLAN_LIST>>.",
         "Pick a random entry from <<RUNTIME_PLAN_LIST>> and store it as <<RUNTIME_PLAN_%d>>." % n,
         "Select the <<RUNTIME_PLAN_%d>> plan tile." % n,
         "Read the names of all device cards that show In stock and an enabled Select button, and store them as <<RUNTIME_DEVICE_LIST>>.",
         "Pick a random entry from <<RUNTIME_DEVICE_LIST>> and store it as <<RUNTIME_DEVICE_%d>>." % n,
         "Open the <<RUNTIME_DEVICE_%d>> device card." % n,
         "Pick the first storage option displayed on <<RUNTIME_DEVICE_%d>>, select it and store it as <<RUNTIME_DEVICE_%d_STORAGE>>." % (n, n),
         "Pick the first payment term displayed, select it and store it as <<RUNTIME_DEVICE_%d_TERM>>." % n,
         "Click Add to cart."]
    return s + (wait_service(n) if wait else [])


def save_resume(open_wait_tab="Mobile phones"):
    return (["Click Save quote and exit.", "Wait for the quote search page to finish loading.",
             "Click Search all quotes.",
             "Enter <<CUSTOMER_LAST_NAME>> in the quote search.",
             "Click Search.",
             "Click Resume Quote on the latest quote row for <<CUSTOMER_FIRST_NAME>> <<CUSTOMER_LAST_NAME>>.",
             "Wait for the %s tab to finish loading." % open_wait_tab])


def wearable_variant(alt_token, label):
    return (MP + cs1() + tab("Wearables") + delivery() + ["Open the <<WEARABLE_1>> wearable card.",
                                                          "Select the <<%s>> %s option." % (alt_token, label)])


def stock_state_add(sku):
    return MP + delivery() + sel_plan("PLAN_1") + open_device(sku) + ADD_TO_CART


# ---------------------------------------------------------------- section 7 sequences (after SETUP)
SEQ = {
    1: lambda: MP + cs1() + calc() + cq() + co(),
    2: lambda: MP + brand("BRAND_FILTER"),
    3: lambda: MP + click_select("DEVICE_1") + NEXT + PREV,
    4: lambda: MP + ["Leave all device cards unselected.", "Leave all plan tiles unselected."] + ADD_TO_CART,
    5: lambda: MP + open_device("DEVICE_1") + ["Select the <<DEVICE_1_STORAGE>> storage option.",
                                               "Select the <<DEVICE_1_COLOUR>> colour option.",
                                               "Select the <<DEVICE_1_TERM>> payment term.",
                                               "Leave all plan tiles unselected."] + ADD_TO_CART,
    6: lambda: MP + sel_plan("PLAN_1") + CLEAR,
    7: lambda: MP + open_device("DEVICE_1") + ["Select the <<DEVICE_1_STORAGE>> storage option.",
                                               "Select the <<DEVICE_1_COLOUR>> colour option.",
                                               "Select the <<DEVICE_1_TERM>> payment term."] + sel_plan("PLAN_1"),
    8: lambda: MP + cs1(),
    9: lambda: MP + cs1(wait=False),
    10: lambda: MP + cs1() + cs2(),
    11: lambda: MP + cs1() + cs2() + rs(2),
    12: lambda: MP + cs1() + cs2() + rsa(),
    13: lambda: MP + sel_plan("PLAN_1") + open_device("DEVICE_1") + ["Select the <<DEVICE_1_STORAGE>> storage option."] + CLEAR,
    14: lambda: ["Open the Mobile phones tab.", "Click the Same as coverage check checkbox."],
    15: lambda: MP + ["Tick the Same as coverage check checkbox."] + cs1(),
    16: lambda: MP + ["Enter <<SEARCH_KEYWORD>> in Search.", "Click Search.", "Clear the Search field.", "Click Search."],
    17: lambda: MP + sort_by("Most popular") + cs1(),
    18: lambda: MP + sort_by("Price High") + sort_by("Most popular") + sort_by("Price High"),
    19: lambda: MP + sort_by("Price Low") + click_select("DEVICE_1") + NEXT + PREV,
    20: lambda: MP + brand("BRAND_FILTER") + brand("BRAND_FILTER_2") + ["Open the Filter by brand drop-down.", "Select the Other option."],
    21: lambda: MP + click_select("DEVICE_1") + ["Click Check store stock on the <<DEVICE_1>> device card.",
                                                 "Click Close on the store stock panel."],
    22: lambda: MP + cs1(),
    23: lambda: MP + delivery() + open_device("SKU_NON_ORDERABLE") + sel_plan("PLAN_1") + ADD_TO_CART,
    24: lambda: MP + delivery() + open_device("SKU_RTSA_ERROR") + CLEAR + cs1(),
    25: lambda: MP + sel_plan("PLAN_1"),
    26: lambda: MP + ["Click Critical information summary on the <<PLAN_1>> plan tile.", "Navigate back.",
                      "Click Rates and charges on the <<PLAN_1>> plan tile.", "Navigate back."],
    27: lambda: MP + cs1() + cs2() + sum([pick(n) for n in range(3, 11)], []) + pick(11, wait=False),
    28: lambda: MP + cs1() + ["Click View purchase & offer details."],
    29: lambda: MP + cs1() + ["Click View purchase & offer details.", "Click Close on the purchase & offer details view."],
    30: lambda: MP + cs1() + cs2() + calc(),
    31: lambda: MP + cs1() + cs2() + calc() + tab("Wearables") + MP,
    32: lambda: MP + sel_plan("PLAN_NON_BUNDLE") + open_device("DEVICE_NON_BUNDLE")
    + ["Select the <<DEVICE_NON_BUNDLE_STORAGE>> storage option.", "Select the <<DEVICE_NON_BUNDLE_TERM>> payment term."]
    + ADD_TO_CART + wait_service(1) + ["Click Calculate Bundle & Save."],
    33: lambda: MP + cs1() + calc() + edit(1) + ["Click Create quote.", "Click Go back in the Values not updated popup."],
    34: lambda: MP + cs1() + calc() + edit(1) + ["Click Create quote.",
                                                 "Click Calculate Bundle & Save in the Values not updated popup."]
    + WAIT_BUNDLE + ["Click Create quote."],
    35: lambda: MP + cs1() + ["Click Edit on the New service 1 row.", "Click Go back."],
    36: lambda: MP + cs1() + ["Click Edit on the New service 1 row.", "Select the <<DEVICE_1_STORAGE_ALT>> storage option.",
                              "Click Cancel editing."],
    37: lambda: MP + cs1() + calc() + cq(),
    38: lambda: MP + cs1() + calc() + co(),
    39: lambda: MP + cs1() + save_resume(),
    40: lambda: tab("Tablets & MBB") + sel_plan("TABLET_PLAN_1") + open_device("TABLET_1") + ADD_TO_CART + wait_service(1),
    41: lambda: tab("Tablets & MBB") + sel_plan("TABLET_PLAN_1") + open_device("TABLET_1") + CLEAR,
    42: lambda: tab("Bundles") + click_select("BUNDLE_1", "bundle") + ADD_TO_CART + wait_service(1),
    43: lambda: tab("Bundles") + click_select("BUNDLE_1", "bundle") + CLEAR,
    44: lambda: MP + cs1() + tab("Wearables") + click_select("WEARABLE_1", "wearable"),
    45: lambda: MP + cs1() + tab("Wearables")
    + sum([click_select("WEARABLE_%d" % i, "wearable") for i in range(1, 7)], []) + ["Click <<CART_UPDATE_BUTTON>>."],
    46: lambda: MP + cs1() + tab("Accessories") + ["Select <<APP_PAYMENT_TERM>> in the APP payment term drop-down."]
    + click_select("ACCESSORY_1", "accessory"),
    47: lambda: MP + cs1() + tab("Accessories")
    + sum([click_select("ACCESSORY_%d" % i, "accessory") for i in range(1, 12)], []) + ["Click <<CART_UPDATE_BUTTON>>."],
    48: lambda: MP + cs1() + tab("Accessories") + delivery() + click_select("ACCESSORY_1", "accessory")
    + ["Click <<CART_UPDATE_BUTTON>>.", "Click Edit on the New service 1 row."],
    49: lambda: MP + cs1() + tab("Tablets & MBB") + brand("BRAND_FILTER") + tab("Bundles") + tab("Wearables")
    + brand("BRAND_FILTER") + tab("Accessories") + brand("BRAND_FILTER") + MP,
    50: lambda: MP + tab("Tablets & MBB") + tab("Bundles") + tab("Wearables") + tab("Accessories") + MP + brand("BRAND_FILTER"),
    51: lambda: MP + sel_plan("PLAN_SIMO") + ["Click + on the <<PLAN_SIMO>> quantity control."] + click_select("DEVICE_1")
    + ["Click \u2212 on the <<PLAN_SIMO>> quantity control."] + click_select("DEVICE_1"),
    52: lambda: MP + sel_plan("PLAN_1"),
    53: lambda: MP + sel_plan("PLAN_1") + click_select("DEVICE_INCOMPATIBLE_WITH_PLAN_1"),
    54: lambda: MP + delivery() + open_device("DEVICE_1") + ["Select the <<DEVICE_1_STORAGE>> storage option.",
                                                              "Select the <<DEVICE_1_STORAGE_ALT>> storage option."],
    55: lambda: MP + delivery() + open_device("DEVICE_1") + ["Select the <<DEVICE_1_COLOUR>> colour option.",
                                                              "Select the <<DEVICE_1_COLOUR_ALT>> colour option."],
    56: lambda: MP + delivery() + open_device("DEVICE_1") + ["Enter <<DEVICE_2>> in Search.", "Click Search."] + open_device("DEVICE_2"),
    57: lambda: wearable_variant("WEARABLE_1_COLOUR_ALT", "colour"),
    58: lambda: wearable_variant("WEARABLE_1_CASE_SIZE_ALT", "case size"),
    59: lambda: wearable_variant("WEARABLE_1_BAND_ALT", "band"),
    60: lambda: wearable_variant("WEARABLE_1_BAND_SIZE_ALT", "band size"),
    61: lambda: stock_state_add("SKU_LOW_STOCK"),
    62: lambda: stock_state_add("SKU_BACKORDER"),
    63: lambda: stock_state_add("SKU_NON_ORDERABLE"),
    64: lambda: MP + ["Click Check store stock on the <<DEVICE_1>> device card."] + click_select("DEVICE_1")
    + ["Click Check store stock on the <<DEVICE_1>> device card."],
    65: lambda: MP + sel_plan("PLAN_1") + click_select("DEVICE_1") + NEXT + PREV,
    66: lambda: MP + brand("BRAND_FILTER") + NEXT + PREV + open_device("DEVICE_1") + ["Navigate back."],
    67: lambda: MP + sel_plan("PLAN_1") + sel_plan("PLAN_2") + ADD_TO_CART + wait_service(2),
    68: lambda: MP + tab("Wearables") + click_select("WEARABLE_1", "wearable") + MP + cs1() + tab("Wearables")
    + click_select("WEARABLE_1", "wearable"),
    69: lambda: MP + tab("Accessories") + click_select("ACCESSORY_1", "accessory") + MP + cs1() + tab("Accessories")
    + click_select("ACCESSORY_1", "accessory"),
    70: lambda: MP + sel_plan("PLAN_1") + ["Add <<DEVICE_1_ADDON>>."] + open_device("DEVICE_1")
    + ["Select the <<DEVICE_1_STORAGE>> storage option.", "Add <<DEVICE_1_ADDON>>."],
    71: lambda: MP + cs1() + tab("Wearables") + click_select("WEARABLE_1", "wearable") + tab("Accessories")
    + click_select("ACCESSORY_1", "accessory") + ["Click <<CART_UPDATE_BUTTON>>."] + save_resume(),
}

# ---------------------------------------------------------------- Post_Verification (UI -> state -> continuity)
S1 = "<<PLAN_1>> / <<DEVICE_1>> <<DEVICE_1_STORAGE>> <<DEVICE_1_COLOUR>>"
S2 = "<<PLAN_2>> / <<DEVICE_2>> <<DEVICE_2_STORAGE>> <<DEVICE_2_COLOUR>>"
STAY = "User remains on the Mobile phones tab and is not redirected to Fixed PLP."


def msg(text, suffix=""):
    if suffix:
        return 'Message shown: "%s" %s.' % (text, suffix)
    return 'Message shown: "%s".' % text


PV = {
    1: [msg(MSG_CART_UPDATED), msg(MSG_BUNDLE_DONE),
        "Before Create quote, tabs Mobile phones, Tablets & MBB, Bundles, Wearables and Accessories are displayed with Mobile phones active.",
        "Before Create quote, the Quote details panel shows the customer name <<CUSTOMER_FIRST_NAME>> <<CUSTOMER_LAST_NAME>> and the totals Recurring charges, One time charges and Total.",
        "New service 1 shows %s with an Edit button on the row." % S1,
        "Quote page loads after Create quote and order page loads after Create order.",
        "User is not redirected to Fixed PLP at any step."],
    2: ["Search, Sort by, Filter by brand, Check delivery estimate and Same as coverage check controls are displayed.",
        "Before filtering, Sort by shows Most popular and Filter by brand lists Apple, Samsung, Google and Other.",
        "With <<BRAND_FILTER>> selected, every displayed device card is a <<BRAND_FILTER>> device and shows stock state, price, attribute details and a Select button.",
        "The Plans section shows the Proposition selector and each plan tile shows Contract type, National calls, National SMS, IDD Zone 1, IDD Zone 2 and a Select button.",
        STAY],
    3: ["Item counter is displayed in the n - m of total items format.",
        "Next arrow changes the displayed card set and the counter range.",
        "Previous arrow restores the prior card set and the counter range.",
        "Each device card displayed after the next arrow shows a stock status.",
        "The <<DEVICE_1>> device card still shows Selected.",
        STAY],
    4: [msg(MSG_PLAN_OR_DEVICE, "above the listing tabs"),
        "No row is added to New services and New services still shows No new services added.",
        STAY],
    5: [msg(MSG_PLAN_ONLY, "above the listing tabs"),
        "The <<DEVICE_1>> device card shows Selected with <<DEVICE_1_STORAGE>>, <<DEVICE_1_COLOUR>> and <<DEVICE_1_TERM>>.",
        'Message "%s" is not displayed.' % MSG_CART_SUCCESS,
        "No row is added to New services.",
        STAY],
    6: ["After plan selection only the <<PLAN_1>> plan tile shows Selected.",
        "Device cards compatible with <<PLAN_1>> keep a displayed Select button.",
        "After Clear selection no plan tile or device card shows Selected.",
        "No row is added to New services.",
        STAY],
    7: ["Only the <<DEVICE_1>> device card shows Selected.",
        "Plan list refreshes and only plans compatible with <<DEVICE_1>> remain selectable.",
        "The <<PLAN_1>> plan tile shows Selected in the same service context.",
        "No row is added to New services.",
        STAY],
    8: [msg(MSG_CART_UPDATED), msg(MSG_CART_SUCCESS),
        "New service 1 is displayed in New services showing %s and <<DEVICE_1_ADDON>>." % S1,
        "The <<PLAN_1>> plan tile and the <<DEVICE_1>> device card no longer show Selected.",
        STAY],
    9: [msg(MSG_SERVICE_ADDED, "in the top message area before the steady state"),
        msg(MSG_CART_UPDATED),
        "New service 1 is added to New services.",
        "Plan tiles and device cards are displayed and selectable.",
        STAY],
    10: [msg(MSG_CART_UPDATED, "after the second Add to cart"), msg(MSG_CART_SUCCESS),
         "New service 1 shows %s." % S1,
         "New service 2 shows %s." % S2,
         STAY],
    11: ["New service 2 (%s) is no longer displayed in New services." % S2,
         "New service 1 still shows %s." % S1,
         "Recurring charges, One time charges and Total are recalculated to exclude New service 2.",
         STAY],
    12: ["No New service row is displayed in New services and New services shows No new services added.",
         "Recurring charges, One time charges and Total return to the empty-cart baseline.",
         STAY],
    13: ["No plan tile or device card shows Selected after Clear selection.",
         "No row is added to New services.",
         STAY],
    14: ["Same as coverage check checkbox is displayed and disabled.",
         "Clicking the checkbox does not tick it.",
         "Suburb, postcode and state fields remain empty.",
         "User remains on the Mobile phones tab."],
    15: ["Same as coverage check checkbox is ticked.",
         "Shipping suburb, postcode and state are populated from the coverage check address selected with <<ADDRESS_SEARCH>>.",
         msg(MSG_CART_UPDATED),
         "Populated shipping values remain after New service 1 is created.",
         STAY],
    16: ["After the first Search only device cards matching <<SEARCH_KEYWORD>> are displayed.",
         "Device cards not matching <<SEARCH_KEYWORD>> are not displayed while the term is active.",
         "After clearing Search the default unfiltered listing and item counter range are restored.",
         STAY],
    17: ["Sort by shows Most popular after the list refreshes.",
         msg(MSG_CART_UPDATED),
         "New service 1 shows %s." % S1,
         STAY],
    18: ["With Price High the highest priced device card is displayed first and prices descend across the listing.",
         "After Most popular and a second Price High selection, the same descending order is displayed again.",
         STAY],
    19: ["With Price Low the lowest priced device card is displayed first and prices ascend across the listing.",
         "Price Low ordering stays applied after the next and previous arrows.",
         "The <<DEVICE_1>> device card still shows Selected.",
         STAY],
    20: ["Filter by brand lists Apple, Samsung, Google and Other.",
         "With <<BRAND_FILTER>> selected, every displayed device card is a <<BRAND_FILTER>> device.",
         "With <<BRAND_FILTER_2>> selected, every displayed device card is a <<BRAND_FILTER_2>> device.",
         "With Other selected, Filter by brand shows Other and the device card list is refreshed for it.",
         STAY],
    21: ["Store stock panel opens for the <<DEVICE_1>> device.",
         "After Close the store stock panel is no longer displayed and the <<DEVICE_1>> device card still shows Selected.",
         "Active filters are unchanged.",
         STAY],
    22: ["Before Add to cart, the <<DEVICE_1>> device card shows In stock with a green check mark and no stock warning.",
         msg(MSG_CART_UPDATED),
         "New service 1 shows %s." % S1,
         STAY],
    23: ["The <<SKU_NON_ORDERABLE>> device card shows Out of Stock with a red exclamation mark.",
         msg(MSG_SELECT_OTHER_VARIANT),
         "No row is added to New services.",
         STAY],
    24: [msg(MSG_RTSA_ERROR, "below the device tiles"),
         "After Clear selection no plan tile or device card shows Selected.",
         msg(MSG_CART_UPDATED),
         "New service 1 shows %s." % S1,
         STAY],
    25: ["Each plan tile shows Contract type, National calls, National SMS, IDD Zone 1 and IDD Zone 2 values.",
         "Each plan tile shows the data allowance, the price per month and a Select button, and the Proposition selector is displayed.",
         "Critical information summary and Rates and charges links are displayed on each plan tile.",
         "Only the <<PLAN_1>> plan tile shows Selected.",
         STAY],
    26: ["Critical information summary opens its destination page.",
         "Rates and charges opens its destination page.",
         "After each Navigate back the Mobile phones tab is displayed again."],
    27: [msg(MSG_MAX_SERVICES),
         "New service 11 is not added to New services.",
         "New service 1 to New service 10 remain unchanged.",
         STAY],
    28: ["Purchase & offer details view is displayed with Account level products, Existing services and New services sections.",
         "Recurring charges, One time charges and Total are displayed.",
         "New service 1 in the details view shows %s." % S1],
    29: ["Purchase & offer details view is no longer displayed.",
         "New service 1 still shows %s." % S1,
         "Recurring charges, One time charges and Total are unchanged.",
         STAY],
    30: [msg(MSG_BUNDLE_DONE),
         "Recurring charges, One time charges and Total are updated for New service 1 and New service 2.",
         "New service 1 and New service 2 each show an Edit button.",
         STAY],
    31: [msg(MSG_BUNDLE_DONE),
         "The message is still displayed after returning to the Mobile phones tab.",
         "New service 1 and New service 2 show the same Recurring charges, One time charges and Total as immediately after calculation.",
         STAY],
    32: [msg(MSG_BUNDLE_NOT_ELIGIBLE),
         "New service 1 shows <<PLAN_NON_BUNDLE>> / <<DEVICE_NON_BUNDLE>> <<DEVICE_NON_BUNDLE_STORAGE>> with an Edit button on the row.",
         STAY],
    33: ['Popup shown with title "%s" and message "%s".' % (MSG_VALUES_TITLE, MSG_VALUES_BODY),
         "Go back and Calculate Bundle & Save buttons are displayed in the popup.",
         "Quote page does not load while values are not updated.",
         "After Go back New service 1 shows <<DEVICE_1_STORAGE_ALT>>.",
         STAY],
    34: ['Popup shown with title "%s" and message "%s".' % (MSG_VALUES_TITLE, MSG_VALUES_BODY),
         msg(MSG_BUNDLE_DONE),
         "Quote page loads after the second Create quote.",
         "New service 1 shows <<DEVICE_1_STORAGE_ALT>> in the quote."],
    35: ['Edit page header shows "You are editing New service 1".',
         "Cancel editing and Save and add to cart buttons are displayed.",
         "After Go back New service 1 still shows %s." % S1,
         STAY],
    36: ["Edit view is no longer displayed after Cancel editing.",
         "New service 1 still shows %s and not <<DEVICE_1_STORAGE_ALT>>." % S1,
         STAY],
    37: [msg(MSG_BUNDLE_DONE),
         "Quote page loads after Create quote.",
         "Quote shows New service 1 with %s." % S1,
         "User is not redirected to Fixed PLP."],
    38: [msg(MSG_BUNDLE_DONE),
         "Order page loads after Create order.",
         "Order shows New service 1 with %s." % S1,
         "User is not redirected to Fixed PLP."],
    39: ["Quote search page loads after Save quote and exit.",
         "The saved quote for <<CUSTOMER_FIRST_NAME>> <<CUSTOMER_LAST_NAME>> is listed after the search.",
         "After Resume Quote the Mobile phones tab is displayed.",
         "New service 1 shows %s after Resume Quote." % S1,
         "User is not redirected to Fixed PLP."],
    40: ["Tablets & MBB tab shows the Search, Sort by, Filter by brand and Check delivery estimate controls.",
         msg(MSG_CART_UPDATED),
         "New service 1 shows <<TABLET_PLAN_1>> / <<TABLET_1>>.",
         "User remains on the Tablets & MBB tab."],
    41: ["Before Clear selection the <<TABLET_PLAN_1>> plan tile and the <<TABLET_1>> device card show Selected.",
         "After Clear selection neither tile shows Selected.",
         "No row is added to New services.",
         "User remains on the Tablets & MBB tab."],
    42: ["The <<BUNDLE_1>> bundle card shows Selected before Add to cart.",
         msg(MSG_CART_UPDATED),
         "New service 1 shows <<BUNDLE_1>>.",
         "User remains on the Bundles tab."],
    43: ["Before Clear selection the <<BUNDLE_1>> bundle card shows Selected.",
         "After Clear selection the <<BUNDLE_1>> bundle card does not show Selected.",
         "No row is added to New services.",
         "User remains on the Bundles tab."],
    44: ["Wearables tab shows the Search, Sort by, Filter by vendor and Filter by brand controls.",
         "The <<WEARABLE_1>> wearable card shows Colour, Case size, Band, Band size and Payment term fields.",
         "Only the <<WEARABLE_1>> wearable card shows Selected.",
         "User remains on the Wearables tab."],
    45: [msg(MSG_MAX_WEARABLES),
         "New service 1 shows 5 wearables (<<WEARABLE_1>> to <<WEARABLE_5>>).",
         "<<WEARABLE_6>> is not added to New service 1.",
         "User remains on the Wearables tab."],
    46: ["Accessories tab shows 0 item selected before <<ACCESSORY_1>> is selected.",
         "APP payment term drop-down shows <<APP_PAYMENT_TERM>>.",
         "The <<ACCESSORY_1>> accessory card shows Model, Product code, Vendor and Estimated delivery date.",
         "Only the <<ACCESSORY_1>> accessory card shows Selected.",
         "User remains on the Accessories tab."],
    47: [msg(MSG_MAX_ACCESSORIES),
         "New service 1 shows 10 accessories (<<ACCESSORY_1>> to <<ACCESSORY_10>>).",
         "<<ACCESSORY_11>> is not added to New service 1.",
         "User remains on the Accessories tab."],
    48: ["Estimated delivery date on the <<ACCESSORY_1>> accessory card is refreshed for <<DELIVERY_POSTCODE>>.",
         "<<ACCESSORY_1>> is added to New service 1.",
         "Edit view of New service 1 shows <<DELIVERY_POSTCODE>> in Check delivery estimate."],
    49: ["Each tab opens within the Mobile PLP journey.",
         "After returning to the Mobile phones tab the same quote reference is displayed.",
         "New service 1 still shows %s." % S1,
         "No tab redirects to Fixed PLP."],
    50: ["Calculate Bundle & Save, View purchase & offer details, Create quote and Create order are displayed on every tab opened.",
         "Save quote and exit, Clear selection and Add to cart are displayed on every tab opened.",
         "No footer action disappears when switching tabs.",
         "Device cards displayed after the filter are <<BRAND_FILTER>> devices.",
         STAY],
    51: ["With <<PLAN_SIMO>> quantity 2 the <<DEVICE_1>> device card does not show Selected.",
         "No device line is added while quantity is greater than 1.",
         "With <<PLAN_SIMO>> quantity 1 the <<DEVICE_1>> device card shows Selected.",
         STAY],
    52: ["The <<PLAN_1>> plan tile shows Selected.",
         "Device carousel refreshes after plan selection.",
         "Only device cards compatible with <<PLAN_1>> are listed.",
         STAY],
    53: ["The <<DEVICE_INCOMPATIBLE_WITH_PLAN_1>> device card does not show Selected.",
         "The <<PLAN_1>> plan tile still shows Selected.",
         "No device is added to the current service context.",
         STAY],
    54: ["The <<DEVICE_1>> device card stock status is refreshed after <<DEVICE_1_STORAGE_ALT>> is selected.",
         "The device card shows the returned stock status: In Stock, Out of Stock, Back-order or Low Stock.",
         'If the card shows Out of Stock, message shown: "%s".' % MSG_SELECT_OTHER_VARIANT,
         STAY],
    55: ["The <<DEVICE_1>> device card stock status is refreshed after <<DEVICE_1_COLOUR_ALT>> is selected.",
         "The device card shows the returned stock status: In Stock, Out of Stock, Back-order or Low Stock.",
         'If the card shows Out of Stock, message shown: "%s".' % MSG_SELECT_OTHER_VARIANT,
         STAY],
    56: ["The <<DEVICE_2>> device card shows the stock status returned after it is opened from Search.",
         "Any stock warning for <<DEVICE_2>> is displayed with its stock status.",
         STAY],
    57: ["The <<WEARABLE_1>> wearable card stock status is refreshed after <<WEARABLE_1_COLOUR_ALT>> is selected.",
         "The wearable card shows the returned stock status: In Stock, Out of Stock, Back-order or Low Stock.",
         "User remains on the Wearables tab."],
    58: ["The <<WEARABLE_1>> wearable card stock status is refreshed after <<WEARABLE_1_CASE_SIZE_ALT>> is selected.",
         "The wearable card shows the returned stock status: In Stock, Out of Stock, Back-order or Low Stock.",
         "User remains on the Wearables tab."],
    59: ["The <<WEARABLE_1>> wearable card stock status is refreshed after <<WEARABLE_1_BAND_ALT>> is selected.",
         "The wearable card shows the returned stock status: In Stock, Out of Stock, Back-order or Low Stock.",
         "User remains on the Wearables tab."],
    60: ["The <<WEARABLE_1>> wearable card stock status is refreshed after <<WEARABLE_1_BAND_SIZE_ALT>> is selected.",
         "The wearable card shows the returned stock status: In Stock, Out of Stock, Back-order or Low Stock.",
         "User remains on the Wearables tab."],
    61: ['The <<SKU_LOW_STOCK>> device card shows "Low Stock" with a yellow circle.',
         "The visible Add to cart outcome for <<SKU_LOW_STOCK>> is recorded: New service 1 is added to New services or a warning is displayed.",
         STAY],
    62: ['The <<SKU_BACKORDER>> device card shows "Back-order" with a green check mark.',
         msg(MSG_BACKORDER) + " The replenishment date is displayed.",
         "The visible Add to cart outcome for <<SKU_BACKORDER>> is recorded: New service 1 is added to New services or a warning is displayed.",
         STAY],
    63: ["The <<SKU_NON_ORDERABLE>> device card shows Out of Stock with a red exclamation mark.",
         msg(MSG_SELECT_OTHER_VARIANT),
         "No row is added to New services.",
         STAY],
    64: ["Before device selection Check store stock does not open a store stock panel.",
         "After selecting <<DEVICE_1>> Check store stock opens the store stock panel for <<DEVICE_1>>.",
         STAY],
    65: ["The <<PLAN_1>> plan tile and the <<DEVICE_1>> device card still show Selected after the next and previous arrows.",
         "Item counter range changes after the next arrow and returns after the previous arrow.",
         "No row is added to New services.",
         STAY],
    66: ["<<BRAND_FILTER>> filter stays active after the next and previous arrows.",
         "<<BRAND_FILTER>> filter stays active after Navigate back from the <<DEVICE_1>> device card.",
         "Only <<BRAND_FILTER>> device cards are displayed.",
         STAY],
    67: [msg(MSG_CART_UPDATED),
         "New service 1 shows <<PLAN_1>> and New service 2 shows <<PLAN_2>>.",
         "New service 1 and New service 2 each show an Edit button.",
         STAY],
    68: [msg(MSG_PLAN_OR_DEVICE, "above the listing tabs after the Wearables tab is opened with no device or plan selected"),
         "<<WEARABLE_1>> is not added before New service 1 exists.",
         "After New service 1 is created the <<WEARABLE_1>> wearable card shows Selected.",
         "User remains on the Wearables tab."],
    69: [msg(MSG_PLAN_OR_DEVICE, "above the listing tabs after the Accessories tab is opened with no device or plan selected"),
         "<<ACCESSORY_1>> is not added before New service 1 exists.",
         "After New service 1 is created the <<ACCESSORY_1>> accessory card shows Selected.",
         "User remains on the Accessories tab."],
    70: ["Adding <<DEVICE_1_ADDON>> with only <<PLAN_1>> selected is blocked.",
         "No <<DEVICE_1_ADDON>> line is created before a device is selected.",
         "After <<DEVICE_1>> <<DEVICE_1_STORAGE>> is selected <<DEVICE_1_ADDON>> is added to the service.",
         STAY],
    71: ["Quote search page loads after Save quote and exit.",
         "The saved quote for <<CUSTOMER_FIRST_NAME>> <<CUSTOMER_LAST_NAME>> is listed after the search.",
         "After Resume Quote the Mobile phones tab is displayed.",
         "After Resume Quote New service 1 shows %s with <<DEVICE_1_ADDON>>." % S1,
         "New service 1 still holds <<WEARABLE_1>> and <<ACCESSORY_1>>.",
         "User is not redirected to Fixed PLP."],
}

# ---------------------------------------------------------------- requirement mapping  "ID/Coverage_Type"
REQS = {
    1: "F-S1-005/UI F-S1-020/UI F-S1-040/UI F-S1-041/UI F-S1-055/Navigation F-S1-067/Action F-S1-074/State F-S1-081/Message F-S1-082/Message H-01/Navigation H-03/UI H-44/Positive H-80/Navigation",
    2: "F-S1-030/UI F-S1-031/UI F-S1-032/UI F-S1-033/UI F-S1-042/UI F-S1-043/UI F-S1-045/UI F-S1-046/UI F-S1-050/UI F-S1-051/UI F-S1-052/UI F-S1-053/UI F-S1-070/State H-13/UI H-103/Eligibility H-111/RTSA",
    3: "F-S1-044/UI F-S1-063/State F-S1-066/Navigation H-16/UX H-112/RTSA M-05/Gap",
    4: "F-S1-054/Action F-S1-072/State H-60/Validation H-62/Validation H-65/Negative M-15/Gap",
    5: "F-S1-054/Action F-S1-072/State H-61/Validation H-64/Restriction H-66/Negative",
    6: "F-S1-063/State F-S1-067/Action F-S1-070/State F-S1-071/State H-43/Eligibility H-102/Eligibility M-18/Gap",
    7: "F-S1-063/State F-S1-071/State H-37/UX H-41/Positive H-101/Eligibility H-104/Compatibility",
    8: "F-S1-054/Action F-S1-067/Action F-S1-074/State F-S1-081/Message H-44/Positive",
    9: "F-S1-081/Message H-44/Positive",
    10: "F-S1-005/Multi-Service F-S1-074/State F-S1-081/Message H-44/Multi-Service H-47/Multi-Service",
    11: "F-S1-041/State F-S1-074/Multi-Service M-26/Gap",
    12: "F-S1-041/State F-S1-072/State F-S1-074/Multi-Service",
    13: "F-S1-054/Action F-S1-063/State F-S1-067/Action F-S1-071/State M-18/Gap",
    14: "F-S1-051/UI F-S1-061/Action H-72/Negative H-93/Restriction",
    15: "F-S1-051/UI F-S1-061/Action F-S1-081/Message H-17/UX H-18/Positive",
    16: "F-S1-032/UI F-S1-062/Action H-14/Positive M-21/Gap",
    17: "F-S1-030/UI F-S1-062/Action F-S1-081/Message H-15/UX M-10/Gap",
    18: "F-S1-030/UI H-15/UX H-79/Boundary M-10/Gap",
    19: "F-S1-063/State F-S1-066/Navigation H-15/UX H-16/UX H-79/Boundary",
    20: "F-S1-031/UI F-S1-062/Action H-13/UI",
    21: "F-S1-043/UI F-S1-064/Action H-22/UX H-94/Restriction M-14/Gap",
    22: "F-S1-073/State F-S1-081/Message H-117/Stock_State H-118/Stock_State",
    23: "H-110/RTSA H-113/RTSA H-117/Stock_State H-119/Stock_State M-16/Gap",
    24: "F-S1-081/Message H-67/Negative H-110/RTSA H-113/RTSA H-130/Validation",
    25: "F-S1-045/UI F-S1-046/UI F-S1-065/UI F-S1-071/State H-30/UI H-33/UI H-34/UI H-35/UI",
    26: "F-S1-065/Navigation H-39/Navigation M-11/Gap",
    27: "H-71/Negative H-75/Boundary H-82/Limit H-98/Limit",
    28: "F-S1-055/Navigation F-S1-068/Action F-S1-074/State M-20/Gap",
    29: "F-S1-055/Navigation F-S1-068/Action F-S1-074/State M-20/Gap",
    30: "F-S1-055/Action F-S1-068/Action F-S1-082/Message M-20/Gap",
    31: "F-S1-068/Action F-S1-082/Message",
    32: "F-S1-068/Action F-S1-083/Message",
    33: "F-S1-055/Action F-S1-068/Action F-S1-074/Edit_Flow F-S1-084/Message",
    34: "F-S1-055/Action F-S1-068/Action F-S1-074/Edit_Flow F-S1-082/Message F-S1-084/Message H-80/Navigation",
    35: "F-S1-074/Edit_Flow",
    36: "F-S1-074/Edit_Flow",
    37: "F-S1-055/Action F-S1-068/Action F-S1-082/Message H-80/Navigation",
    38: "F-S1-055/Action F-S1-068/Action H-80/Navigation M-06/Gap",
    39: "F-S1-054/Action F-S1-067/Action H-81/Save-Resume M-19/Gap",
    40: "F-S2-001/Navigation F-S2-020/UI F-S2-030/UI F-S2-040/UI F-S2-041/UI F-S2-042/UI F-S2-060/Action F-S2-070/State F-S2-071/State H-27/Eligibility H-28/Positive H-29/Positive",
    41: "F-S2-060/Action F-S2-070/State F-S2-071/State H-27/Eligibility",
    42: "F-S3-001/Navigation F-S3-020/UI F-S3-040/UI F-S3-050/UI F-S3-060/Action F-S3-071/State M-01/Gap",
    43: "F-S3-050/UI F-S3-070/State F-S3-071/State M-01/Gap",
    44: "F-S4-001/Navigation F-S4-020/UI F-S4-030/UI F-S4-040/UI F-S4-041/UI F-S4-071/State H-49/UI H-50/UI H-52/UI M-02/Gap M-24/Gap",
    45: "H-69/Negative H-73/Boundary H-96/Limit",
    46: "F-S5-001/Navigation F-S5-011/UI F-S5-020/UI F-S5-030/UI F-S5-041/UI F-S5-070/State F-S5-071/State H-55/UI M-22/Gap",
    47: "H-70/Negative H-74/Boundary H-97/Limit",
    48: "F-S5-040/UI F-S5-060/Action F-S5-072/State H-58/Restriction H-113/RTSA",
    49: "F-S1-020/Navigation F-S1-060/Navigation F-S2-001/Navigation F-S3-001/Navigation F-S4-001/Navigation F-S5-001/Navigation H-01/Navigation",
    50: "F-S1-054/UI F-S1-055/UI F-S1-060/Navigation F-S2-050/UI F-S3-050/UI F-S4-050/UI F-S5-050/UI",
    51: "F-S1-053/UI H-42/Restriction H-68/Negative H-76/Boundary H-90/Restriction M-12/Gap",
    52: "F-S1-063/State H-43/Eligibility H-102/Eligibility",
    53: "F-S1-063/State H-102/Eligibility H-104/Compatibility",
    54: "F-S1-073/State H-115/RTSA H-117/Stock_State H-119/Stock_State",
    55: "F-S1-073/State H-115/RTSA H-117/Stock_State H-119/Stock_State",
    56: "H-14/Positive H-114/RTSA H-117/Stock_State",
    57: "H-50/UI H-116/RTSA H-117/Stock_State",
    58: "H-50/UI H-116/RTSA H-117/Stock_State",
    59: "H-50/UI H-116/RTSA H-117/Stock_State",
    60: "H-50/UI H-116/RTSA H-117/Stock_State",
    61: "H-113/RTSA H-117/Stock_State H-121/Stock_State M-16/Gap",
    62: "H-113/RTSA H-117/Stock_State H-120/Stock_State M-16/Gap",
    63: "H-113/RTSA H-117/Stock_State H-119/Stock_State",
    64: "F-S1-064/Action H-22/Restriction H-94/Restriction M-14/Gap",
    65: "F-S1-063/State F-S1-066/Navigation H-16/UX H-38/UX",
    66: "F-S1-062/Action F-S1-066/Navigation H-13/UI",
    67: "H-44/Multi-Service H-47/Multi-Service",
    68: "H-51/Restriction H-60/Validation H-63/Restriction H-91/Restriction H-105/Compatibility M-23/Gap",
    69: "H-58/Restriction H-60/Validation H-63/Restriction H-91/Restriction H-105/Compatibility M-23/Gap",
    70: "H-63/Restriction H-92/Restriction",
    71: "F-S4-001/Navigation F-S5-001/Navigation H-45/Positive H-81/Save-Resume H-105/Compatibility M-19/Gap",
}

# Basis note per TOM for assertions that rest on the journey profile/benchmark intent rather than explicit catalog text.
PROFILE_ONLY = {
    9: 'Message "Service added to cart." comes from the profile literal catalogue; the supplied catalog does not associate it with the Mobile PLP action.',
    11: "Totals recalculation after removal comes from the profile worked example; the supplied catalog does not define cart recalculation after removal.",
    13: "Clear selection behavior comes from profile/reference intent; the supplied catalog does not define all Clear selection side effects.",
    23: "'No row is added' for a Non-Orderable device is benchmark intent; the HLD defines status and message without specifying the cart result.",
    32: "Sequence omits colour and add-on steps exactly as the profile defines (no non-bundle colour/add-on tokens exist).",
    48: "Delivery location persistence in the Edit view is benchmark intent; the supplied catalog says the postcode is used for delivery-estimate behavior but does not state edit persistence.",
    61: "Low Stock Add to cart outcome is not defined in the supplied catalog/HLD; no cart result is asserted.",
    62: "Back-order Add to cart outcome is not defined in the supplied catalog/HLD; no cart result is asserted.",
    63: "'No row is added' for a Non-Orderable device is benchmark intent; HLD describes the status and message without specifying the cart result.",
    45: "Exact message text taken from HLD Section 4.1.4 row 4; the supplied catalog describes a wearable-count limit but not its message.",
    47: "Exact message text taken from HLD Section 4.1.4 row 5; the supplied catalog describes an accessory-count limit but not its message.",
}
