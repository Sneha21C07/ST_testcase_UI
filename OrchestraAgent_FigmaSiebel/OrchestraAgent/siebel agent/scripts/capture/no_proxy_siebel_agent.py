import json
import sys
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


def save_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def attempt_sales_calculator_navigation(page, screen_list_selector: str, screen_name: str, target_heading: str) -> str:
    selector = page.locator(screen_list_selector)
    if not selector.count():
        return "not-reached"

    try:
        selector.first.focus()
        for _ in range(80):
            page.keyboard.press("ArrowDown")
            page.wait_for_timeout(250)
            selected_text = selector.first.locator("option:checked").inner_text().strip()
            if screen_name.lower() in selected_text.lower():
                page.keyboard.press("Enter")
                page.wait_for_timeout(5000)
                if target_heading in page.locator("body").inner_text():
                    return "navigated"
                break
    except Exception:
        pass

    return "not-reached"


def main() -> None:
    env = dotenv_values(ROOT / ".env")
    url = env.get("SIEBEL_URL")
    username = env.get("SIEBEL_USER")
    password = env.get("SIEBEL_PASSWORD")
    if not url or not username or not password:
        raise RuntimeError("Missing SIEBEL_URL, SIEBEL_USER, or SIEBEL_PASSWORD")
    runtime_data = load_runtime_data(ROOT)
    first_name_value = required_runtime_value(runtime_data, "CUSTOMER_FIRST_NAME")
    last_name_value = required_runtime_value(runtime_data, "CUSTOMER_LAST_NAME")
    login_username_selector = required_runtime_value(runtime_data, "LOGIN_USERNAME_SELECTOR")
    login_password_selector = required_runtime_value(runtime_data, "LOGIN_PASSWORD_SELECTOR")
    login_button_selector = required_runtime_value(runtime_data, "LOGIN_BUTTON_SELECTOR")
    screen_list_selector = required_runtime_value(runtime_data, "SCREEN_LIST")
    screen_name = required_runtime_value(runtime_data, "SCREEN_NAME")
    target_heading = required_runtime_value(runtime_data, "TARGET_HEADING_TEXT")
    first_name_selector = required_runtime_value(runtime_data, "FIRST_NAME_INPUT_SELECTOR")
    last_name_selector = required_runtime_value(runtime_data, "LAST_NAME_INPUT_SELECTOR")

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=False,
            args=["--ignore-certificate-errors", "--proxy-server=direct://"],
        )
        context = browser.new_context(ignore_https_errors=True)
        page = context.new_page()
        page.goto(url, wait_until="load", timeout=120000)
        print("PAGE_AFTER_GOTO:", page.url)

        page.locator(login_username_selector).fill(username)
        page.locator(login_password_selector).fill(password)
        page.locator(login_button_selector).click()
        page.wait_for_timeout(10000)
        print("AFTER_LOGIN:", page.url)

        navigation_status = attempt_sales_calculator_navigation(page, screen_list_selector, screen_name, target_heading)
        print("NAVIGATION_STATUS:", navigation_status)
        print("AFTER_OPTION:", page.url)

        first_name = page.locator(first_name_selector).first
        last_name = page.locator(last_name_selector).first
        first_name_label = runtime_data.get("CUSTOMER_FIRST_NAME_LABEL", "First name")
        last_name_label = runtime_data.get("CUSTOMER_LAST_NAME_LABEL", "Last name")
        if first_name.count() and last_name.count():
            first_name.fill(first_name_value)
            last_name.fill(last_name_value)

            first_style = first_name.evaluate(
                """
                (el, label) => {
                  const s = getComputedStyle(el);
                  const r = el.getBoundingClientRect();
                  return {
                    field: label,
                    enteredValue: el.value,
                    width: Math.round(r.width) + 'px',
                    height: Math.round(r.height) + 'px',
                    color: s.color,
                    backgroundColor: s.backgroundColor,
                    borderColor: s.borderColor,
                    borderWidth: s.borderWidth,
                    borderRadius: s.borderRadius,
                    fontSize: s.fontSize,
                    fontFamily: s.fontFamily,
                    padding: s.padding,
                    x: Math.round(r.x) + 'px',
                    y: Math.round(r.y) + 'px',
                    capturedAt: new Date().toISOString()
                  };
                }
                """,
                first_name_label,
            )
            last_style = last_name.evaluate(
                """
                (el, label) => {
                  const s = getComputedStyle(el);
                  const r = el.getBoundingClientRect();
                  return {
                    field: label,
                    enteredValue: el.value,
                    width: Math.round(r.width) + 'px',
                    height: Math.round(r.height) + 'px',
                    color: s.color,
                    backgroundColor: s.backgroundColor,
                    borderColor: s.borderColor,
                    borderWidth: s.borderWidth,
                    borderRadius: s.borderRadius,
                    fontSize: s.fontSize,
                    fontFamily: s.fontFamily,
                    padding: s.padding,
                    x: Math.round(r.x) + 'px',
                    y: Math.round(r.y) + 'px',
                    capturedAt: new Date().toISOString()
                  };
                }
                """,
                last_name_label,
            )
                    color: s.color,
                    backgroundColor: s.backgroundColor,
                    borderColor: s.borderColor,
                    borderWidth: s.borderWidth,
                    borderRadius: s.borderRadius,
                    fontSize: s.fontSize,
                    fontFamily: s.fontFamily,
                    padding: s.padding,
                    x: Math.round(r.x) + 'px',
                    y: Math.round(r.y) + 'px',
                    capturedAt: new Date().toISOString()
                  };
                }
                """
            )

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
        else:
            save_json(OUTPUT_DIR / "first-name-box.json", {"field": "First name", "enteredValue": "", "navigationStatus": navigation_status})
            save_json(OUTPUT_DIR / "last-name-box.json", {"field": "Last name", "enteredValue": "", "navigationStatus": navigation_status})

        page_snapshot = capture_page_snapshot(page, navigation_status)
        page_snapshot["salesCalculatorTargetReached"] = target_heading in page.locator("body").inner_text()
        save_json(OUTPUT_DIR / "sales-calculator-page.json", page_snapshot)

        print("FILES_SAVED")
        print(OUTPUT_DIR / "first-name-box.json")
        print(OUTPUT_DIR / "last-name-box.json")
        print(OUTPUT_DIR / "sales-calculator-page.json")

        page.screenshot(path=str(OUTPUT_DIR / "siebel-steps.png"), full_page=True)
        print("SCREENSHOT_SAVED", OUTPUT_DIR / "siebel-steps.png")
        browser.close()


if __name__ == "__main__":
    main()
