import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = ROOT.parent if (ROOT.parent / "testcases.xlsx").exists() else ROOT
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import dotenv_values
from openpyxl import load_workbook
from playwright.sync_api import Page, sync_playwright

from core.ui_visual_capture import capture_page_snapshot
from core.workbook_config import apply_env_overrides


TOKEN_PATTERN = re.compile(r"\{\{\s*([A-Z0-9_]+)\s*\}\}")
STEP_PATTERN = re.compile(r"^\s*(\d+)[.)]\s*(.*?)\s*$", re.MULTILINE)
SENSITIVE_FIELD_PATTERN = re.compile(r"password|user.?id|username", re.IGNORECASE)
ACTION_SPLIT_PATTERN = re.compile(r"\s+and\s+(?=(?:open|click|enter|type|fill|wait|select)\b)", re.IGNORECASE)


class IncompleteStep(RuntimeError):
    pass


def _normalize_header(value: Any) -> str:
    return re.sub(r"[^a-z0-9]", "", str(value or "").lower())


def _truthy(value: Any, default: bool = False) -> bool:
    if value is None or value == "":
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"true", "1", "yes", "y"}


def _integer(value: Any, default: int) -> int:
    return default if value is None or value == "" else int(value)


def _sanitize_selector_list(value: Any) -> str:
    # Strip empty entries so trailing commas do not create invalid selectors.
    return ", ".join(part.strip() for part in str(value or "").split(",") if part.strip())


def _load_key_values(path: Path, sheet_name: str) -> dict[str, Any]:
    workbook = load_workbook(path, data_only=True, read_only=True)
    try:
        sheet = workbook[sheet_name]
        values = {}
        for key, value, *_ in sheet.iter_rows(min_row=2, values_only=True):
            if key is not None:
                values[str(key).strip()] = value
        return values
    finally:
        workbook.close()


def _resolve(value: Any, data: dict[str, Any], environment: dict[str, Any]) -> str:
    result = "" if value is None else str(value)
    for _ in range(8):
        matches = list(TOKEN_PATTERN.finditer(result))
        if not matches:
            return result
        for match in reversed(matches):
            key = match.group(1)
            replacement = data.get(key, environment.get(key))
            if replacement is None or replacement == "":
                raise RuntimeError(f"Workbook token has no value: {key}")
            result = result[:match.start()] + str(replacement) + result[match.end():]
    if TOKEN_PATTERN.search(result):
        raise RuntimeError("Workbook token expansion exceeded its safe limit")
    return result


def _load_cases(path: Path, testcase_sheet: str, id_column_key: str, steps_column_key: str):
    workbook = load_workbook(path)
    sheet = workbook[testcase_sheet] if testcase_sheet in workbook.sheetnames else workbook.active
    headers = {
        _normalize_header(sheet.cell(1, column).value): column
        for column in range(1, sheet.max_column + 1)
        if sheet.cell(1, column).value is not None
    }
    required = (_normalize_header(id_column_key), _normalize_header(steps_column_key))
    missing = [key for key in required if key not in headers]
    if missing:
        workbook.close()
        raise RuntimeError(
            f"Testcase workbook is missing required columns: {id_column_key}, {steps_column_key}"
        )

    headers["caseid"] = headers[required[0]]
    headers["steps"] = headers[required[1]]

    tracking = {
        "targetpage": "Target Page",
        "executed": "Executed",
        "jsonfetched": "JSON Fetched",
        "jsonoutputfiles": "JSON Output Files",
        "executiondetails": "Execution Details",
    }
    for key, label in tracking.items():
        if key not in headers and "pagescontained" not in headers:
            column = sheet.max_column + 1
            sheet.cell(1, column, label)
            headers[key] = column
    return workbook, sheet, headers


def _case_steps(value: Any) -> list[tuple[int, str]]:
    return [(int(number), text.strip()) for number, text in STEP_PATTERN.findall(str(value or ""))]


def _visible_text_signature(page: Page) -> tuple[str, str, str]:
    try:
        text = page.locator("body").inner_text(timeout=5000)
    except Exception:
        text = ""
    return page.url, page.title(), re.sub(r"\s+", " ", text).strip()


def _has_filled_password(page: Page) -> bool:
    try:
        return page.locator("input[type='password']").evaluate_all(
            "elements => elements.some(element => element.value && element.getClientRects().length > 0)"
        )
    except Exception:
        return False


def _redact_snapshot(snapshot: dict[str, Any]) -> None:
    for key in ("controls", "formInputs"):
        for control in snapshot.get(key, []):
            identity = " ".join(str(control.get(field) or "") for field in ("id", "name", "label", "placeholder"))
            if control.get("type") == "password" or SENSITIVE_FIELD_PATTERN.search(identity):
                if "value" in control:
                    control["value"] = "[REDACTED]"


def _page_heading(page: Page) -> str:
    # Siebel headings are styled divs, so use the largest visible text as the page heading.
    try:
        return page.evaluate(
            """() => {
                let best = null;
                const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
                let node;
                while ((node = walker.nextNode())) {
                    const text = node.nodeValue.trim();
                    const parent = node.parentElement;
                    if (!text || !parent || text.length > 80 || !/[A-Za-z]{2}/.test(text)) continue;
                    const style = getComputedStyle(parent);
                    if (style.visibility === 'hidden' || style.display === 'none') continue;
                    const rect = parent.getBoundingClientRect();
                    if (!rect.width || !rect.height || rect.top < 0 || rect.top > window.innerHeight) continue;
                    const size = parseFloat(style.fontSize) || 0;
                    if (!best || size > best.size || (size === best.size && rect.top < best.top)) {
                        best = { text, size, top: rect.top };
                    }
                }
                return best ? best.text : '';
            }"""
        ).strip()
    except Exception:
        return ""


def _page_name(page: Page, snapshot: dict[str, Any]) -> str:
    heading = _page_heading(page)
    if heading:
        return heading
    return str(snapshot.get("pageTitle") or "page").strip() or "page"


def _safe_name(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", value.strip()).strip("._-")
    return cleaned[:80] or "page"


def _capture_page(
    page: Page,
    case_id: str,
    step_number: int,
    capture_index: int,
    settings: dict[str, Any],
    root: Path,
) -> dict[str, str] | None:
    if _has_filled_password(page):
        return None

    exclude_nav = _truthy(settings.get("exclude_navigation"), True)
    nav_selectors = _sanitize_selector_list(
        settings.get("siebel_nav_selectors")
        or os.environ.get("SIEBEL_NAV_SELECTORS")
        or 'header, nav, [role="menubar"], [role="navigation"], [role="tablist"], .siebui-nav-tier1, .siebui-nav-tier2, .siebui-nav-tier3, #j_s_sctrl_tabScreen, #srch_toolbar_text_box, #srch_toolbar_option, #tb_0, #tb_1, #tb_2, #tb_3, #tb_4, .siebui-subview-tab'
    )
    snapshot = capture_page_snapshot(page, "navigated", exclude_navigation=exclude_nav, nav_selectors=nav_selectors)
    snapshot["heading"] = _page_heading(page) or snapshot.get("heading", "")
    snapshot["formInputs"] = page.locator("input, select, textarea").evaluate_all(
        """(elements, args) => {
            const excludeNav = args.excludeNav;
            const navSelectors = args.navSelectors;
            let minContentY = 0;
            if (excludeNav) {
                const headingEl = document.querySelector('h1, h2, h3, h4, h5, h6, [role="heading"]');
                if (headingEl) {
                    const hRect = headingEl.getBoundingClientRect();
                    if (hRect.top > 0) minContentY = hRect.top - 20;
                }
            }
            return elements.filter(element => {
                const style = getComputedStyle(element);
                const rect = element.getBoundingClientRect();
                if (rect.width <= 0 || rect.height <= 0 || style.visibility === 'hidden' || style.display === 'none') return false;
                if (excludeNav) {
                    if (element.closest(navSelectors)) return false;
                    if (minContentY > 0 && (rect.top + rect.height) < minContentY) return false;
                    if (rect.top > (window.innerHeight - 80)) return false;
                }
                return true;
            }).map(element => ({
                id: element.id, name: element.name, type: element.type,
                label: element.getAttribute('aria-label') ||
                    Array.from(element.labels || []).map(label => label.innerText).join(' '),
                placeholder: element.getAttribute('placeholder') || '',
                value: element.value, disabled: element.disabled,
                checked: ['checkbox', 'radio'].includes(element.type) ? element.checked : null,
                nativeRequired: 'required' in element ? element.required : null,
                ariaRequired: element.getAttribute('aria-required'),
            }));
        }""",
        arg={"excludeNav": exclude_nav, "navSelectors": nav_selectors}
    )
    _redact_snapshot(snapshot)
    page_name = _page_name(page, snapshot)
    snapshot["page"] = page_name

    screenshot_dir = Path(str(settings.get("screenshots_dir") or "Screenshots"))
    json_dir = Path(str(settings.get("json_output_dir") or "output"))
    if not screenshot_dir.is_absolute():
        screenshot_dir = root / screenshot_dir
    if not json_dir.is_absolute():
        json_dir = root / json_dir

    screenshot_rel = ""
    if _truthy(settings.get("capture_screenshots"), False):
        stem = f"{_safe_name(case_id)}_{_safe_name(page_name)}"
        screenshot_path = screenshot_dir / f"{stem}.png"
        screenshot_path.parent.mkdir(parents=True, exist_ok=True)
        page.screenshot(
            path=str(screenshot_path),
            full_page=_truthy(settings.get("screenshot_full_page"), True),
        )
        screenshot_rel = str(screenshot_path.relative_to(root))

    page_only_json = json_dir / f"{_safe_name(page_name)}.json"
    page_only_json.parent.mkdir(parents=True, exist_ok=True)
    page_only_json.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
    return {"page": page_name, "screenshot": screenshot_rel, "json": str(page_only_json.relative_to(root))}


def _text_locator(page: Page, text: str):
    if not text.strip():
        raise IncompleteStep("Step has no target text")
    return page.get_by_text(re.compile(re.escape(text.strip()), re.IGNORECASE), exact=False).first


def _click_target(page: Page, target: str) -> None:
    address_match = re.search(r"text matches\s+(.+)$", target, re.IGNORECASE)
    if address_match:
        target = address_match.group(1).strip().strip(" .\"'")
    target = re.sub(r"^(?:the|a|an)\s+", "", target.strip(), flags=re.IGNORECASE)
    target = re.sub(r"\s+(?:link|button)$", "", target, flags=re.IGNORECASE).strip()
    name = re.compile(re.escape(target), re.IGNORECASE)

    roles = []
    if re.search(r"\bbutton\b|\blogin\b|\bnext\b", target, re.IGNORECASE):
        roles.append("button")
    roles.extend(("link", "menuitem", "tab"))
    for role in roles:
        locator = page.get_by_role(role, name=name)
        try:
            for index in range(locator.count()):
                candidate = locator.nth(index)
                if candidate.is_visible():
                    candidate.click()
                    return
        except Exception:
            continue

    controls = page.locator("button, input[type='button'], input[type='submit'], input[type='reset'], [role='button'], a, [role='link']")
    for index in range(controls.count()):
        control = controls.nth(index)
        try:
            if not control.is_visible():
                continue
            accessible_text = control.evaluate(
                """element => {
                    const generated = ['::before', '::after'].map(pseudo => {
                        const content = getComputedStyle(element, pseudo).content;
                        return content && content !== 'none' && content !== 'normal'
                            ? content.replace(/^['\"]|['\"]$/g, '') : '';
                    });
                    return [element.getAttribute('aria-label'), element.title,
                        element.innerText, element.value, ...generated].filter(Boolean).join(' ');
                }"""
            )
            if re.search(re.escape(target), accessible_text or "", re.IGNORECASE):
                control.click()
                return
        except Exception:
            continue

    locator = _text_locator(page, target)
    locator.click()


def _fill_target(page: Page, field_name: str, value: str) -> None:
    field_name = re.sub(r"^(?:the|a|an)\s+", "", field_name.strip(), flags=re.IGNORECASE)
    field_name = re.sub(r"\s+(?:field|box)$", "", field_name, flags=re.IGNORECASE)
    name = re.compile(re.escape(field_name), re.IGNORECASE)
    candidates = [
        page.get_by_label(name),
        page.get_by_role("textbox", name=name),
        page.get_by_placeholder(name),
    ]
    words = field_name.split()
    for split in range(len(words) - 1, 0, -1):
        caption, placeholder = " ".join(words[:split]), " ".join(words[split:])
        caption_text = page.get_by_text(re.compile(rf"^\s*{re.escape(caption)}\s*$", re.IGNORECASE))
        candidates.append(caption_text.locator(
            f"xpath=following::input[@placeholder and contains(translate(@placeholder,"
            f"'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'{placeholder.lower()}')]"
        ))
        candidates.append(page.get_by_placeholder(re.compile(re.escape(placeholder), re.IGNORECASE)))
    caption_text = page.get_by_text(re.compile(rf"^\s*{re.escape(field_name)}\s*$", re.IGNORECASE))
    candidates.append(caption_text.locator("xpath=following::input[not(@type='hidden')][1]"))
    for locator in candidates:
        try:
            if locator.count() and locator.first.is_visible():
                locator.first.fill(value)
                return
        except Exception:
            continue
    raise IncompleteStep("No visible input matched the workbook field description")


def _keyboard_select(page: Page, source: str, value: str, data: dict[str, Any], timeout: int) -> None:
    # Siebel's screen list only navigates on keyboard selection; select_option() does not trigger it.
    css_match = re.search(r"([#.\[]\S+)\s*$", source.strip())
    control = page.locator(css_match.group(1)).first if css_match else page.get_by_label(source.strip()).first
    control.wait_for(state="visible", timeout=timeout)
    desired = value.strip().lower()
    key_delay = _integer(data.get("KEYBOARD_STEP_DELAY_MS"), 250)
    max_presses = _integer(data.get("KEYBOARD_MAX_PRESSES"), 120)
    try:
        page.wait_for_load_state("networkidle", timeout=timeout)
    except Exception:
        pass
    for _ in range(max_presses + 1):
        control.focus()
        selected = control.locator("option:checked").inner_text().strip().lower()
        if selected == desired:
            page.keyboard.press("Enter")
            return
        page.keyboard.press("ArrowDown")
        page.wait_for_timeout(key_delay)
    raise IncompleteStep("Keyboard selection did not reach the workbook value")


def _execute_primitive(page: Page, step_text: str, data: dict[str, Any], environment: dict[str, Any], timeout: int) -> None:
    resolved = _resolve(step_text, data, environment).strip()
    if not resolved:
        raise IncompleteStep("Step text is empty")

    navigate_match = re.match(r"^(?:open|navigate to|go to)\s+(.+?)\.?$", resolved, re.IGNORECASE)
    if navigate_match:
        target = navigate_match.group(1).strip()
        if re.match(r"^https?://", target, re.IGNORECASE):
            page.goto(target, wait_until="domcontentloaded", timeout=timeout)
        else:
            _click_target(page, target)
        return

    fill_match = re.match(r"^(?:enter|type|fill)\s+(.+?)\s+in\s+(.+?)\.?$", resolved, re.IGNORECASE)
    if fill_match:
        _fill_target(page, fill_match.group(2), fill_match.group(1))
        return

    select_match = re.match(r"^select\s+(.+?)\s+from\s+(.+?)\.?$", resolved, re.IGNORECASE)
    if select_match:
        _keyboard_select(page, select_match.group(2), select_match.group(1), data, timeout)
        return

    wait_match = re.match(r"^wait for\s+(.+)$", resolved, re.IGNORECASE)
    if wait_match:
        target = wait_match.group(1).strip().rstrip(".")
        target = re.sub(r"\s+(?:page\s+)?(?:to finish loading|to load|to appear)$", "", target, flags=re.IGNORECASE)
        target = re.sub(r"\s+page$", "", target, flags=re.IGNORECASE)
        target = re.sub(r"^(?:the|a|an)\s+", "", target, flags=re.IGNORECASE)
        pattern = re.compile(re.escape(target), re.IGNORECASE)
        page.get_by_text(pattern).filter(visible=True).first.wait_for(state="visible", timeout=timeout)
        return

    click_match = re.match(r"^click\s+(.+?)\.?$", resolved, re.IGNORECASE)
    if click_match:
        _click_target(page, click_match.group(1))
        return

    if re.match(r"^(?:open|navigate to|go to)\s*$", resolved, re.IGNORECASE):
        raise IncompleteStep("Open/navigation step has no target")
    raise IncompleteStep("Step does not match a supported generic action")


def _execute_step(page: Page, context, step_text: str, data: dict[str, Any], environment: dict[str, Any], timeout: int) -> Page:
    parts = ACTION_SPLIT_PATTERN.split(step_text.strip())
    for index, part in enumerate(parts):
        try:
            _execute_primitive(page, part, data, environment, timeout)
        except Exception:
            optional_menu_open = (
                index < len(parts) - 1
                and re.match(r"^open\s+", part.strip(), re.IGNORECASE)
                and re.match(r"^click\s+", parts[index + 1].strip(), re.IGNORECASE)
            )
            if not optional_menu_open:
                raise
        pages = context.pages
        if pages and pages[-1] is not page:
            page = pages[-1]
            try:
                page.wait_for_load_state("domcontentloaded", timeout=timeout)
            except Exception:
                pass
    return page


def _update_case(sheet, headers: dict[str, int], row_number: int, captures: list[dict[str, str]], executed: str, detail: str) -> None:
    pages = list(dict.fromkeys(item["page"] for item in captures))
    if "targetpage" in headers:
        if not sheet.cell(row_number, headers["targetpage"]).value and pages:
            sheet.cell(row_number, headers["targetpage"], ", ".join(pages))
    elif "pagescontained" in headers:
        sheet.cell(row_number, headers["pagescontained"], ", ".join(pages))

    if "executed" in headers:
        sheet.cell(row_number, headers["executed"], executed)
    if "jsonfetched" in headers:
        sheet.cell(row_number, headers["jsonfetched"], "Yes" if captures else "No")
    if "screenshotfiles" in headers:
        sheet.cell(row_number, headers["screenshotfiles"], "\n".join(item["screenshot"] for item in captures if item.get("screenshot")))
    if "jsonoutputfiles" in headers:
        sheet.cell(row_number, headers["jsonoutputfiles"], "\n".join(item["json"] for item in captures if item.get("json")))
    if "executiondetails" in headers:
        sheet.cell(row_number, headers["executiondetails"], detail)


def main() -> int:
    parser = argparse.ArgumentParser(description="Execute testcase rows using a separate Excel data/config workbook.")
    parser.add_argument("--testcases", type=Path, default=WORKSPACE_ROOT / "testcases.xlsx" if (WORKSPACE_ROOT / "testcases.xlsx").exists() else ROOT / "testcases.xlsx")
    parser.add_argument("--data", type=Path, default=WORKSPACE_ROOT / "data.xlsx" if (WORKSPACE_ROOT / "data.xlsx").exists() else ROOT / "data.xlsx")
    parser.add_argument("--config-sheet", default="Config")
    parser.add_argument("--data-sheet", default="Data")
    parser.add_argument("--testcase-sheet", default="")
    parser.add_argument("--workspace-root", type=Path, default=WORKSPACE_ROOT)
    parser.add_argument("--json-dir", type=Path, default=None)
    parser.add_argument("--screenshots-dir", type=Path, default=None)
    arguments = parser.parse_args()
    workspace_root = arguments.workspace_root if arguments.workspace_root.is_absolute() else (Path.cwd() / arguments.workspace_root).resolve()
    testcase_path = arguments.testcases if arguments.testcases.is_absolute() else (workspace_root / arguments.testcases).resolve()
    data_path = arguments.data if arguments.data.is_absolute() else (workspace_root / arguments.data).resolve()

    environment = {
        **dotenv_values(ROOT / ".env"),
        **dotenv_values(workspace_root / ".env"),
        **os.environ,
    }
    config_sheet_name = str(environment.get("CONFIG_SHEET_NAME") or arguments.config_sheet).strip() or "Config"
    data_sheet_name = str(environment.get("DATA_SHEET_NAME") or arguments.data_sheet).strip() or "Data"
    testcase_sheet_name = str(environment.get("TESTCASE_SHEET_NAME") or arguments.testcase_sheet).strip()
    settings = _load_key_values(data_path, config_sheet_name)
    data = _load_key_values(data_path, data_sheet_name)
    settings = apply_env_overrides(settings, environment)
    if arguments.json_dir:
        settings["json_output_dir"] = str(arguments.json_dir)
    if arguments.screenshots_dir:
        settings["screenshots_dir"] = str(arguments.screenshots_dir)
    case_id_column = str(settings.get("testcase_id_column") or "TOMNUM")
    case_steps_column = str(settings.get("testcase_steps_column") or "Order_Steps")
    workbook, sheet, headers = _load_cases(testcase_path, testcase_sheet_name, case_id_column, case_steps_column)
    timeout = _integer(settings.get("default_timeout_ms"), 30000)
    delay = _integer(settings.get("step_delay_ms"), 0)
    browser_args = [item.strip() for item in str(settings.get("browser_args") or "").split(";") if item.strip()]
    viewport = {
        "width": _integer(settings.get("viewport_width"), 1280),
        "height": _integer(settings.get("viewport_height"), 720),
    }
    channels = [str(settings.get(key) or "").strip() for key in ("browser_channel", "fallback_browser_channel")]
    channels = list(dict.fromkeys(channel for channel in channels if channel))
    failures = 0

    try:
        with sync_playwright() as playwright:
            browser = None
            for channel in channels:
                try:
                    browser = playwright.chromium.launch(
                        channel=channel,
                        headless=_truthy(settings.get("headless")),
                        args=browser_args,
                    )
                    print(f"Launched browser channel: {channel}", flush=True)
                    break
                except Exception:
                    print(f"Browser channel unavailable: {channel}", flush=True)
            if browser is None:
                raise RuntimeError("No configured browser channel could be launched")

            try:
                for row_number in range(2, sheet.max_row + 1):
                    case_id = str(sheet.cell(row_number, headers["caseid"]).value or f"case_{row_number}")
                    order_steps = sheet.cell(row_number, headers["steps"]).value
                    steps = _case_steps(order_steps)
                    captures: list[dict[str, str]] = []
                    detail = ""
                    executed = "Running"
                    _update_case(sheet, headers, row_number, captures, executed, detail)
                    workbook.save(testcase_path)

                    context = browser.new_context(
                        ignore_https_errors=_truthy(settings.get("ignore_https_errors"), True),
                        viewport=viewport,
                    )
                    page = context.new_page()
                    capture_start = str(settings.get("capture_start_text") or "").strip()
                    capturing = not capture_start
                    captured_pages: set[str] = set()
                    active_step_number = None

                    def capture_if_new_page(step_number: int) -> None:
                        nonlocal capturing
                        if page.url == "about:blank" or _has_filled_password(page):
                            return
                        try:
                            page.wait_for_load_state("networkidle", timeout=_integer(settings.get("page_settle_timeout_ms"), 10000))
                        except Exception:
                            pass
                        if not capturing:
                            capturing = capture_start in _visible_text_signature(page)[2]
                        heading = _page_heading(page)
                        if capturing and heading and heading not in captured_pages:
                            capture = _capture_page(page, case_id, step_number, len(captures) + 1, settings, workspace_root)
                            if capture:
                                captured_pages.add(heading)
                                captures.append(capture)

                    try:
                        for step_number, step_text in steps:
                            active_step_number = step_number
                            try:
                                page = _execute_step(page, context, step_text, data, environment, timeout)
                                if delay > 0:
                                    page.wait_for_timeout(delay)
                            except Exception:
                                if context.pages:
                                    page = context.pages[-1]
                                capture_if_new_page(step_number)
                                raise

                            capture_if_new_page(step_number)
                            _update_case(sheet, headers, row_number, captures, "Running", f"Completed step {step_number}")
                            workbook.save(testcase_path)

                        if not steps:
                            raise IncompleteStep("No numbered Order_Steps were found")
                        executed = "Yes"
                        detail = f"Completed {len(steps)} ordered steps"
                    except Exception as error:
                        failures += 1
                        step_label = str(active_step_number) if active_step_number is not None else "unknown"
                        executed = f"Failed at step {step_label}"
                        detail = f"{type(error).__name__}: {str(error)}"
                        #print(f"Case {case_id} failed at step {step_label}: {type(error).__name__}", flush=True)
                        print(f"Case {case_id} failed at step {step_label}: {detail}", flush=True)
                    finally:
                        if not captures and page.url != "about:blank" and not _has_filled_password(page):
                            capture = _capture_page(page, case_id, active_step_number or 1, 1, settings, workspace_root)
                            if capture:
                                captures.append(capture)
                        _update_case(sheet, headers, row_number, captures, executed, detail)
                        workbook.save(testcase_path)
                        try:
                            context.close()
                        except Exception:
                            pass
                        workbook.save(testcase_path)
                        page.close()
            finally:
                browser.close()
    finally:
        workbook.save(testcase_path)
        workbook.close()

    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
