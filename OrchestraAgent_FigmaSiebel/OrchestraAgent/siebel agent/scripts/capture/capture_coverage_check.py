import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import dotenv_values
from openpyxl import load_workbook
from playwright.sync_api import Page, sync_playwright

from core.ui_visual_capture import capture_page_snapshot


DEFAULT_WORKBOOK = ROOT / "config" / "siebel-navigation.xlsx"
TOKEN_PATTERN = re.compile(r"\{\{\s*([A-Z0-9_]+)\s*\}\}")


def _as_bool(value: Any, default: bool = False) -> bool:
    if value is None or value == "":
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"true", "1", "yes", "y"}


def _as_int(value: Any, default: int) -> int:
    if value is None or value == "":
        return default
    return int(value)


def _resolve(value: Any, environment: dict[str, Any]) -> str:
    text = "" if value is None else str(value)

    def replace_token(match: re.Match) -> str:
        key = match.group(1)
        resolved = environment.get(key)
        if not resolved:
            raise RuntimeError(f"Missing environment value: {key}")
        return str(resolved)

    return TOKEN_PATTERN.sub(replace_token, text)


def load_workflow(workbook_path: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    workbook = load_workbook(workbook_path, data_only=True, read_only=True)
    try:
        settings_sheet = workbook["Settings"]
        settings = {
            str(key).strip(): value
            for key, value in settings_sheet.iter_rows(min_row=2, max_col=2, values_only=True)
            if key is not None
        }

        steps_sheet = workbook["Steps"]
        headers = [str(value).strip() if value is not None else "" for value in next(steps_sheet.iter_rows(values_only=True))]
        steps = [
            dict(zip(headers, values))
            for values in steps_sheet.iter_rows(min_row=2, values_only=True)
            if values and values[0] is not None
        ]
    finally:
        workbook.close()

    if not steps:
        raise RuntimeError("The workbook Steps sheet has no actions")
    return settings, steps


def _locator(page: Page, row: dict[str, Any], environment: dict[str, Any]):
    locator_type = str(row.get("locator_type") or "").strip().lower()
    selector = _resolve(row.get("locator"), environment)
    name = _resolve(row.get("name"), environment)
    exact = _as_bool(row.get("exact"))

    if locator_type == "css":
        return page.locator(selector)
    if locator_type == "text":
        return page.get_by_text(selector, exact=exact)
    if locator_type == "role":
        return page.get_by_role(selector, name=name or None, exact=exact)
    if locator_type == "label":
        return page.get_by_label(selector, exact=exact)
    if locator_type == "placeholder":
        return page.get_by_placeholder(selector, exact=exact)
    raise RuntimeError(f"Unsupported locator type: {locator_type}")


def _capture(page: Page, row: dict[str, Any], settings: dict[str, Any], environment: dict[str, Any]) -> None:
    capture_name = _resolve(row.get("capture_name"), environment).strip()
    if not capture_name:
        raise RuntimeError("Capture action requires capture_name")

    snapshot = capture_page_snapshot(
        page,
        _resolve(row.get("navigation_status"), environment).strip() or "current",
    )
    heading_type = str(row.get("heading_selector_type") or "").strip()
    heading_selector = row.get("heading_selector")
    if heading_type and heading_selector:
        heading_row = {
            "locator_type": heading_type,
            "locator": heading_selector,
            "name": row.get("heading_name"),
            "exact": row.get("heading_exact"),
        }
        snapshot["heading"] = _locator(page, heading_row, environment).first.inner_text().strip()

    snapshot["formInputs"] = page.locator("input, select, textarea").evaluate_all(
        """elements => elements.filter(element => {
            const style = getComputedStyle(element);
            const rect = element.getBoundingClientRect();
            return rect.width > 0 && rect.height > 0 &&
                style.visibility !== 'hidden' && style.display !== 'none';
        }).map(element => ({
            id: element.id, name: element.name, type: element.type,
            label: element.getAttribute('aria-label') ||
                Array.from(element.labels || []).map(label => label.innerText).join(' '),
            placeholder: element.getAttribute('placeholder') || '',
            value: element.value, disabled: element.disabled,
            checked: ['checkbox', 'radio'].includes(element.type) ? element.checked : null,
            nativeRequired: 'required' in element ? element.required : null,
            ariaRequired: element.getAttribute('aria-required'),
        }))"""
    )

    output_dir_value = _resolve(settings.get("output_dir", "output"), environment)
    output_dir = Path(output_dir_value)
    if not output_dir.is_absolute():
        output_dir = ROOT / output_dir
    base_path = output_dir / capture_name
    base_path.parent.mkdir(parents=True, exist_ok=True)
    page.screenshot(
        path=str(base_path.with_suffix(".png")),
        full_page=_as_bool(settings.get("screenshot_full_page"), True),
    )
    base_path.with_suffix(".json").write_text(
        json.dumps(snapshot, indent=2), encoding="utf-8"
    )
    print(f"Saved {base_path.with_suffix('.json')} and {base_path.with_suffix('.png')}", flush=True)


def _run_step(page: Page, row: dict[str, Any], settings: dict[str, Any], environment: dict[str, Any]) -> None:
    action = str(row.get("action") or "").strip().lower()
    timeout = _as_int(row.get("timeout_ms"), _as_int(settings.get("default_timeout_ms"), 30000))

    if action == "navigate":
        page.goto(
            _resolve(row.get("value"), environment),
            wait_until=str(row.get("wait_until") or "domcontentloaded").strip(),
            timeout=timeout,
        )
    elif action == "fill":
        _locator(page, row, environment).fill(_resolve(row.get("value"), environment), timeout=timeout)
    elif action == "click":
        _locator(page, row, environment).click(timeout=timeout)
    elif action == "wait":
        _locator(page, row, environment).first.wait_for(
            state=str(row.get("state") or "visible").strip(), timeout=timeout
        )
    elif action == "keyboard_select":
        selector = _locator(page, row, environment)
        desired = _resolve(row.get("value"), environment).strip()
        key = str(row.get("keyboard_key") or "ArrowDown").strip()
        confirm_key = str(row.get("confirm_key") or "Enter").strip()
        max_attempts = _as_int(row.get("max_attempts"), 80)
        key_delay = _as_int(row.get("key_delay_ms"), 0)
        selector.focus()
        for _ in range(max_attempts):
            selected = selector.locator("option:checked").inner_text().strip()
            if selected == desired:
                page.keyboard.press(confirm_key)
                break
            page.keyboard.press(key)
            if key_delay > 0:
                page.wait_for_timeout(key_delay)
        else:
            selected = selector.locator("option:checked").inner_text().strip()
            if selected != desired:
                raise RuntimeError("Keyboard selection did not match the workbook value")
            page.keyboard.press(confirm_key)
    elif action == "capture":
        _capture(page, row, settings, environment)
    else:
        raise RuntimeError(f"Unsupported action: {action}")

    delay = _as_int(row.get("delay_ms"), 0)
    if delay > 0:
        page.wait_for_timeout(delay)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a Siebel Playwright workflow from an Excel workbook.")
    parser.add_argument("--workflow", type=Path, default=DEFAULT_WORKBOOK)
    arguments = parser.parse_args()
    workbook_path = arguments.workflow
    if not workbook_path.is_absolute():
        workbook_path = ROOT / workbook_path

    settings, steps = load_workflow(workbook_path)
    environment = {**dotenv_values(ROOT / ".env"), **os.environ}
    browser_args = [
        value.strip()
        for value in str(settings.get("browser_args") or "").split(";")
        if value.strip()
    ]
    viewport = {
        "width": _as_int(settings.get("viewport_width"), 1280),
        "height": _as_int(settings.get("viewport_height"), 720),
    }
    ignore_https_errors = _as_bool(settings.get("ignore_https_errors"), True)
    channels = [
        str(settings.get("browser_channel") or "").strip(),
        str(settings.get("fallback_browser_channel") or "").strip(),
    ]
    channels = list(dict.fromkeys(channel for channel in channels if channel))

    with sync_playwright() as playwright:
        browser = None
        for channel in channels:
            try:
                browser = playwright.chromium.launch(
                    channel=channel,
                    headless=_as_bool(settings.get("headless")),
                    args=browser_args,
                )
                print(f"Launched browser channel: {channel}", flush=True)
                break
            except Exception:
                print(f"Browser channel unavailable: {channel}", flush=True)
        if browser is None:
            raise RuntimeError("No configured browser channel could be launched")

        try:
            context = browser.new_context(
                ignore_https_errors=ignore_https_errors,
                viewport=viewport,
            )
            page = context.new_page()
            for row in steps:
                step_number = row.get("step")
                action = str(row.get("action") or "").strip().lower()
                try:
                    _run_step(page, row, settings, environment)
                except Exception as error:
                    raise RuntimeError(
                        f"Workflow step {step_number} ({action}) failed: {type(error).__name__}"
                    ) from error
                print(f"Completed step {step_number}: {action}", flush=True)
        finally:
            browser.close()


if __name__ == "__main__":
    main()