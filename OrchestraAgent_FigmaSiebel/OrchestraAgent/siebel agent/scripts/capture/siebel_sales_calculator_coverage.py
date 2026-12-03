from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import dotenv_values
from playwright.sync_api import sync_playwright

from core.ui_visual_capture import capture_page_snapshot
from core.workbook_config import load_runtime_data, required_runtime_value


OUTPUT_DIR = ROOT / "output"
OUTPUT_DIR.mkdir(exist_ok=True)


def capture_input_style(page, field_name: str, selector, entered_value: str) -> dict:
    return selector.evaluate(
        """
        (el, args) => {
            const s = getComputedStyle(el)
            const r = el.getBoundingClientRect()
            return {
                field: args["field"],
                enteredValue: args["enteredValue"],
                width: Math.round(r.width) + "px",
                height: Math.round(r.height) + "px",
                color: s.color,
                backgroundColor: s.backgroundColor,
                borderColor: s.borderColor,
                borderWidth: s.borderWidth,
                borderRadius: s.borderRadius,
                fontSize: s.fontSize,
                fontFamily: s.fontFamily,
                padding: s.padding,
                x: Math.round(r.x) + "px",
                y: Math.round(r.y) + "px",
                capturedAt: new Date().toISOString(),
            }
        }
        """,
        {"field": field_name, "enteredValue": entered_value},
    )


def save_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def capture_add_new_service(page, heading_text: str = "ADD NEW SERVICE") -> dict:
    heading = page.get_by_text(heading_text, exact=False).first
    heading.wait_for(timeout=20000)
    return {
        "page": heading_text,
        "heading": heading.text_content().strip(),
        "url": page.url,
        "capturedAt": datetime.now(timezone.utc).isoformat(),
    }


def main() -> None:
    env = dotenv_values(ROOT / ".env")
    url = env.get("SIEBEL_URL")
    username = env.get("SIEBEL_USER")
    password = env.get("SIEBEL_PASSWORD")

    if not url or not username or not password:
        raise RuntimeError("Missing SIEBEL_URL, SIEBEL_USER, or SIEBEL_PASSWORD in .env")
    runtime_data = load_runtime_data(ROOT)
    first_name_value = required_runtime_value(runtime_data, "CUSTOMER_FIRST_NAME")
    last_name_value = required_runtime_value(runtime_data, "CUSTOMER_LAST_NAME")
    address_search_value = required_runtime_value(runtime_data, "ADDRESS_SEARCH")
    address_result_text = required_runtime_value(runtime_data, "ADDRESS_RESULT_TEXT")
    screen_list_selector = required_runtime_value(runtime_data, "SCREEN_LIST")
    screen_name = required_runtime_value(runtime_data, "SCREEN_NAME")
    target_heading = required_runtime_value(runtime_data, "TARGET_HEADING_TEXT")
    login_user_selector = required_runtime_value(runtime_data, "LOGIN_USERNAME_SELECTOR")
    login_password_selector = required_runtime_value(runtime_data, "LOGIN_PASSWORD_SELECTOR")
    login_button_selector = required_runtime_value(runtime_data, "LOGIN_BUTTON_SELECTOR")
    first_name_selector = required_runtime_value(runtime_data, "FIRST_NAME_INPUT_SELECTOR")
    last_name_selector = required_runtime_value(runtime_data, "LAST_NAME_INPUT_SELECTOR")
    coverage_search_role_name = required_runtime_value(runtime_data, "COVERAGE_SEARCH_ROLE_NAME")
    next_button_name = required_runtime_value(runtime_data, "NEXT_BUTTON_NAME")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        page.goto(url, wait_until="domcontentloaded")

        page.locator(login_user_selector).fill(username)
        page.locator(login_password_selector).fill(password)
        page.locator(login_button_selector).click()
        page.wait_for_timeout(7000)

        combo = page.locator(screen_list_selector)
        combo.focus()
        for _ in range(60):
            page.keyboard.press("ArrowDown")
            page.wait_for_timeout(200)
            selected = combo.locator("option:checked").inner_text().strip()
            if selected.lower() == screen_name.lower():
                page.keyboard.press("Enter")
                break

        page.wait_for_timeout(6000)
        page.get_by_text(target_heading, exact=False).first.wait_for()

        first_name = page.locator(first_name_selector).first
        last_name = page.locator(last_name_selector).first
        first_name.fill(first_name_value)
        last_name.fill(last_name_value)

        first_style = capture_input_style(page, "First name", first_name, first_name_value)
        last_style = capture_input_style(page, "Last name", last_name, last_name_value)

        save_json(OUTPUT_DIR / "first-name-box.json", {
            "field": first_style["field"],
            "enteredValue": first_style["enteredValue"],
            "width": first_style["width"],
            "height": first_style["height"],
            "color": first_style["color"],
            "backgroundColor": first_style["backgroundColor"],
            "borderColor": first_style["borderColor"],
            "fontSize": first_style["fontSize"],
            "capturedAt": first_style["capturedAt"],
        })

        save_json(OUTPUT_DIR / "last-name-box.json", {
            "field": last_style["field"],
            "enteredValue": last_style["enteredValue"],
            "width": last_style["width"],
            "height": last_style["height"],
            "color": last_style["color"],
            "backgroundColor": last_style["backgroundColor"],
            "borderColor": last_style["borderColor"],
            "fontSize": last_style["fontSize"],
            "capturedAt": last_style["capturedAt"],
        })

        page.get_by_role("button", name=re.compile(re.escape(next_button_name), re.I)).first.click()
        page.wait_for_timeout(8000)

        page_snapshot = capture_page_snapshot(page, "navigated")
        save_json(OUTPUT_DIR / "sales-calculator-page.json", page_snapshot)

        search_box = page.get_by_role("textbox", name=re.compile(re.escape(coverage_search_role_name), re.I)).first
        search_box.fill(address_search_value)
        page.wait_for_timeout(2000)

        address_search_style = capture_input_style(page, "Address lookup search", search_box, address_search_value)
        save_json(OUTPUT_DIR / "coverage-address-search-box.json", {
            "field": address_search_style["field"],
            "enteredValue": address_search_style["enteredValue"],
            "width": address_search_style["width"],
            "height": address_search_style["height"],
            "color": address_search_style["color"],
            "backgroundColor": address_search_style["backgroundColor"],
            "borderColor": address_search_style["borderColor"],
            "borderWidth": address_search_style["borderWidth"],
            "borderRadius": address_search_style["borderRadius"],
            "fontSize": address_search_style["fontSize"],
            "fontFamily": address_search_style["fontFamily"],
            "padding": address_search_style["padding"],
            "capturedAt": address_search_style["capturedAt"],
        })

        candidate = page.get_by_text(address_result_text, exact=True).first
        if candidate.count():
            candidate.click()
        else:
            page.get_by_text(address_result_text.split(",")[0], exact=False).first.click()

        page.wait_for_timeout(5000)

        coverage = {
            "addressLookup": address_search_value,
            "selectedAddress": address_result_text,
            "coveragePageText": page.locator("body").inner_text()[:8000],
            "capturedAt": datetime.now(timezone.utc).isoformat(),
        }
        save_json(OUTPUT_DIR / "coverage-address-result.json", coverage)

        next_button = page.get_by_role("button", name=re.compile(re.escape(next_button_name), re.I)).last
        next_button.click()
        page.wait_for_timeout(6000)
        add_new_service_heading = runtime_data.get("ADD_NEW_SERVICE_HEADING", "ADD NEW SERVICE")
        add_new_service = capture_add_new_service(page, add_new_service_heading)
        save_json(OUTPUT_DIR / "add-new-service-page.json", add_new_service)

        print("Flow completed. JSON files saved to:")
        for file_name in [
            "first-name-box.json",
            "last-name-box.json",
            "coverage-address-search-box.json",
            "coverage-address-result.json",
            "add-new-service-page.json",
        ]:
            print((OUTPUT_DIR / file_name).as_posix())

        browser.close()


if __name__ == "__main__":
    main()
