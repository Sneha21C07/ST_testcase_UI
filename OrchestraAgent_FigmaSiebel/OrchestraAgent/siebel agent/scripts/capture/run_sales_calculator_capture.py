import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
  sys.path.insert(0, str(ROOT))

from dotenv import dotenv_values
from playwright.sync_api import sync_playwright

from core.workbook_config import load_runtime_data, required_runtime_value

OUTPUT_DIR = ROOT / "output"
OUTPUT_DIR.mkdir(exist_ok=True)


def save_json(path: Path, payload):
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def capture_style(locator, field_name, entered_value):
    return locator.evaluate(
        """
        (el, args) => {
          const s = getComputedStyle(el);
          const r = el.getBoundingClientRect();
          const toPx = (v) => {
            if (!v || v === 'auto') return 0;
            const n = Number.parseFloat(v);
            return Number.isFinite(n) ? n : 0;
          };
          return {
            field: args.field,
            enteredValue: args.enteredValue,
            width: Math.round(r.width) + 'px',
            height: Math.round(r.height) + 'px',
            x: Math.round(r.x) + 'px',
            y: Math.round(r.y) + 'px',
            color: s.color,
            backgroundColor: s.backgroundColor,
            borderColor: s.borderColor,
            borderWidth: s.borderWidth,
            borderRadius: s.borderRadius,
            fontSize: s.fontSize,
            fontFamily: s.fontFamily,
            padding: s.padding,
            layout: {
              mode: (s.display && s.display.includes('flex') && s.flexDirection && s.flexDirection.includes('column')) ? 'VERTICAL' : 'HORIZONTAL',
              wrap: 'NO_WRAP',
              primaryAxisAlign: s.justifyContent || 'MIN',
              counterAxisAlign: s.alignItems || 'CENTER',
              primaryAxisSizingMode: 'FIXED',
              counterAxisSizingMode: 'FIXED'
            },
            background: s.backgroundColor && s.backgroundColor !== 'rgba(0, 0, 0, 0)' ? [{ type: 'SOLID', color: s.backgroundColor }] : [],
            border: (() => {
              const weight = toPx(s.borderTopWidth || s.borderWidth || '0');
              return weight > 0 ? { weight: Math.round(weight), strokes: [{ type: 'SOLID', color: s.borderTopColor || s.borderColor || '#000000' }] } : { weight: 0, strokes: [] };
            })(),
            cornerRadius: toPx(s.borderRadius),
            effects: s.boxShadow && s.boxShadow !== 'none' ? [{ type: 'DROP_SHADOW', color: s.boxShadow.match(/rgba?\\([^)]*\\)|#(?:[0-9a-fA-F]{3,8})/)?.[0] || '#00000014', radius: 0, offset: { x: 0, y: 0 } }] : [],
            typography: {
              fontFamily: s.fontFamily,
              fontSize: toPx(s.fontSize) || 0,
              fontWeight: Number.parseInt(s.fontWeight || '400', 10) || 400,
              lineHeightPx: toPx(s.lineHeight || s.fontSize || '0') || 0,
              lineHeightPercent: 100,
              lineHeightUnit: 'PIXELS',
              letterSpacing: toPx(s.letterSpacing) || 0,
              color: s.color,
              textAlignHorizontal: s.textAlign || 'LEFT',
              textAlignVertical: 'TOP'
            },
            capturedAt: new Date().toISOString()
          };
        }
        """,
        {"field": field_name, "enteredValue": entered_value},
    )


def capture_page(page, target_heading, navigation_status='current'):
    visible_text = page.locator('body').inner_text()
    heading = page.get_by_text(target_heading, exact=False).first
    heading_text = heading.text_content().strip() if heading.count() else ''
    controls = page.locator('input, select, textarea, button, a').evaluate_all(
        """
        (els) => {
          const visible = [];
          for (const el of els) {
            const style = window.getComputedStyle(el);
            const rect = el.getBoundingClientRect();
            const isVisible = !!(rect.width || rect.height || rect.top || rect.left) && style.visibility !== 'hidden' && style.display !== 'none';
            if (!isVisible) continue;
            const label = (() => {
              const id = el.id;
              if (!id) return '';
              const target = document.querySelector('label[for="' + id + '"]');
              return target ? (target.textContent || '').trim() : '';
            })();
            const text = (el.textContent || el.value || el.getAttribute('aria-label') || '').toString().trim();
            visible.push({
              tag: el.tagName,
              type: el.type || '',
              id: el.id || '',
              name: el.name || '',
              label: label || (el.getAttribute('aria-label') || ''),
              value: el.value || '',
              text: text,
              x: Math.round(rect.x),
              y: Math.round(rect.y),
              width: Math.round(rect.width),
              height: Math.round(rect.height),
              color: style.color,
              backgroundColor: style.backgroundColor,
              borderColor: style.borderColor,
              borderWidth: style.borderWidth,
              borderRadius: style.borderRadius,
              fontSize: style.fontSize,
              fontFamily: style.fontFamily,
              padding: style.padding,
              layout: {
                mode: (style.display && style.display.includes('flex') && style.flexDirection && style.flexDirection.includes('column')) ? 'VERTICAL' : 'HORIZONTAL',
                wrap: 'NO_WRAP',
                primaryAxisAlign: style.justifyContent || 'MIN',
                counterAxisAlign: style.alignItems || 'CENTER',
                primaryAxisSizingMode: 'FIXED',
                counterAxisSizingMode: 'FIXED'
              },
              background: style.backgroundColor && style.backgroundColor !== 'rgba(0, 0, 0, 0)' ? [{ type: 'SOLID', color: style.backgroundColor }] : [],
              border: (() => {
                const weight = Number.parseFloat(style.borderTopWidth || style.borderWidth || '0');
                return weight > 0 ? { weight, strokes: [{ type: 'SOLID', color: style.borderTopColor || style.borderColor || '#000000' }] } : { weight: 0, strokes: [] };
              })(),
              cornerRadius: Number.parseFloat(style.borderRadius || '0') || 0,
              effects: style.boxShadow && style.boxShadow !== 'none' ? [{ type: 'DROP_SHADOW', color: (style.boxShadow.match(/rgba?\\([^)]*\\)|#(?:[0-9a-fA-F]{3,8})/) || ['#00000014'])[0], radius: 0, offset: { x:0, y:0 } }] : [],
              typography: {
                fontFamily: style.fontFamily,
                fontSize: Number.parseFloat(style.fontSize || '0') || 0,
                fontWeight: Number.parseInt(style.fontWeight || '400', 10) || 400,
                lineHeightPx: Number.parseFloat(style.lineHeight || style.fontSize || '0') || 0,
                lineHeightPercent: 100,
                lineHeightUnit: 'PIXELS',
                letterSpacing: Number.parseFloat(style.letterSpacing || '0') || 0,
                color: style.color,
                textAlignHorizontal: style.textAlign || 'LEFT',
                textAlignVertical: 'TOP'
              }
            });
          }
          return visible;
        }
        """
    )
    return {
        'pageTitle': page.title(),
        'url': page.url,
        'navigationStatus': navigation_status,
        'screen': {'width': page.viewport_size['width'] if page.viewport_size else 0, 'height': page.viewport_size['height'] if page.viewport_size else 0},
        'heading': heading_text,
        'visibleText': visible_text[:4000],
        'controls': controls,
        'visualSections': controls,
        'capturedAt': datetime.now(timezone.utc).isoformat(),
    }


def main():
    env = dotenv_values(ROOT / '.env')
    url = env.get('SIEBEL_URL')
    username = env.get('SIEBEL_USER')
    password = env.get('SIEBEL_PASSWORD')
    if not url or not username or not password:
        raise RuntimeError('Missing SIEBEL_URL / SIEBEL_USER / SIEBEL_PASSWORD')
    runtime_data = load_runtime_data(ROOT)
    first_name_value = required_runtime_value(runtime_data, 'CUSTOMER_FIRST_NAME')
    last_name_value = required_runtime_value(runtime_data, 'CUSTOMER_LAST_NAME')
    login_username_selector = required_runtime_value(runtime_data, 'LOGIN_USERNAME_SELECTOR')
    login_password_selector = required_runtime_value(runtime_data, 'LOGIN_PASSWORD_SELECTOR')
    login_button_selector = required_runtime_value(runtime_data, 'LOGIN_BUTTON_SELECTOR')
    screen_list_selector = required_runtime_value(runtime_data, 'SCREEN_LIST')
    screen_name = required_runtime_value(runtime_data, 'SCREEN_NAME')
    target_heading = required_runtime_value(runtime_data, 'TARGET_HEADING_TEXT')
    first_name_selector = required_runtime_value(runtime_data, 'FIRST_NAME_INPUT_SELECTOR')
    last_name_selector = required_runtime_value(runtime_data, 'LAST_NAME_INPUT_SELECTOR')

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, args=['--ignore-certificate-errors'])
        page = browser.new_page(ignore_https_errors=True)
        page.goto(url, wait_until='domcontentloaded', timeout=120000)
        page.fill(login_username_selector, username)
        page.fill(login_password_selector, password)
        page.click(login_button_selector)
        page.wait_for_timeout(8000)

        selector = page.locator(screen_list_selector)
        if selector.count():
          selector.first.focus()
          for _ in range(80):
            page.keyboard.press('ArrowDown')
            page.wait_for_timeout(250)
            selected = selector.first.locator('option:checked').inner_text().strip()
            if screen_name.lower() in selected.lower():
              page.keyboard.press('Enter')
              page.wait_for_timeout(5000)
              break

        page.wait_for_timeout(4000)
        page.get_by_text(target_heading, exact=False).first.wait_for(timeout=30000)

        first_name = page.locator(first_name_selector).first
        last_name = page.locator(last_name_selector).first
        first_name.fill(first_name_value)
        last_name.fill(last_name_value)

        first_style = capture_style(first_name, 'First name', first_name_value)
        last_style = capture_style(last_name, 'Last name', last_name_value)

        save_json(OUTPUT_DIR / 'first-name-box.json', {
            'field': first_style['field'],
            'enteredValue': first_style['enteredValue'],
            'width': first_style['width'],
            'height': first_style['height'],
            'x': first_style['x'],
            'y': first_style['y'],
            'color': first_style['color'],
            'backgroundColor': first_style['backgroundColor'],
            'borderColor': first_style['borderColor'],
            'borderWidth': first_style['borderWidth'],
            'borderRadius': first_style['borderRadius'],
            'fontSize': first_style['fontSize'],
            'fontFamily': first_style['fontFamily'],
            'padding': first_style['padding'],
            'layout': first_style['layout'],
            'background': first_style['background'],
            'border': first_style['border'],
            'cornerRadius': first_style['cornerRadius'],
            'effects': first_style['effects'],
            'typography': first_style['typography'],
            'capturedAt': first_style['capturedAt'],
        })

        save_json(OUTPUT_DIR / 'last-name-box.json', {
            'field': last_style['field'],
            'enteredValue': last_style['enteredValue'],
            'width': last_style['width'],
            'height': last_style['height'],
            'x': last_style['x'],
            'y': last_style['y'],
            'color': last_style['color'],
            'backgroundColor': last_style['backgroundColor'],
            'borderColor': last_style['borderColor'],
            'borderWidth': last_style['borderWidth'],
            'borderRadius': last_style['borderRadius'],
            'fontSize': last_style['fontSize'],
            'fontFamily': last_style['fontFamily'],
            'padding': last_style['padding'],
            'layout': last_style['layout'],
            'background': last_style['background'],
            'border': last_style['border'],
            'cornerRadius': last_style['cornerRadius'],
            'effects': last_style['effects'],
            'typography': last_style['typography'],
            'capturedAt': last_style['capturedAt'],
        })

        page_snapshot = capture_page(page, target_heading, 'navigated')
        page_snapshot['salesCalculatorTargetReached'] = target_heading in page.locator('body').inner_text()
        save_json(OUTPUT_DIR / 'sales-calculator-page.json', page_snapshot)

        print('JSON files regenerated:')
        for p in [OUTPUT_DIR / 'sales-calculator-page.json', OUTPUT_DIR / 'first-name-box.json', OUTPUT_DIR / 'last-name-box.json']:
            print(p)
        browser.close()


if __name__ == '__main__':
    main()
