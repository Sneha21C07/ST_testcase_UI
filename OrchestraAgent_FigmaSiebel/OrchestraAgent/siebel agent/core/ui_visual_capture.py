import re
from datetime import datetime, timezone


def _to_float(value, default=0.0):
    if value is None:
        return default
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        cleaned = value.replace("px", "").replace("%", "").replace("em", "").strip()
        if not cleaned or cleaned.lower() == "auto":
            return default
        try:
            return float(cleaned)
        except ValueError:
            return default
    return default


def _normalize_color(value):
    if not value or value.lower() in {"transparent", "rgba(0, 0, 0, 0)", "rgba(0,0,0,0)"}:
        return "#00000000"

    if value.startswith("rgb"):
        matches = re.findall(r"rgba?\(([^)]+)\)", value)
        if not matches:
            return value
        parts = [p.strip() for p in matches[0].split(",")]
        if len(parts) == 4:
            r, g, b, a = parts
            try:
                red = int(float(r))
                green = int(float(g))
                blue = int(float(b))
                alpha = max(0, min(255, round(float(a) * 255)))
                return f"#{red:02X}{green:02X}{blue:02X}{alpha:02X}".upper()
            except ValueError:
                pass
        if len(parts) >= 3:
            r, g, b = parts[:3]
            try:
                red = int(float(r))
                green = int(float(g))
                blue = int(float(b))
                return f"#{red:02X}{green:02X}{blue:02X}".upper()
            except ValueError:
                pass
    if value.startswith("#"):
        return value.upper()
    return value


def _parse_padding(value):
    if not value:
        return {"top": 0, "right": 0, "bottom": 0, "left": 0}
    items = [float(part) for part in re.findall(r"\d*\.?\d+", value)]
    if not items:
        return {"top": 0, "right": 0, "bottom": 0, "left": 0}
    if len(items) == 1:
        return {"top": items[0], "right": items[0], "bottom": items[0], "left": items[0]}
    if len(items) == 2:
        return {"top": items[0], "right": items[1], "bottom": items[0], "left": items[1]}
    if len(items) == 3:
        return {"top": items[0], "right": items[1], "bottom": items[2], "left": items[1]}
    return {"top": items[0], "right": items[1], "bottom": items[2], "left": items[3]}


def _parse_border(style):
    weight = _to_float(style.get("borderTopWidth") or style.get("borderWidth"), 0)
    if weight <= 0:
        return {"weight": 0, "strokes": []}
    color = style.get("borderTopColor") or style.get("borderColor") or "#000000"
    return {
        "weight": round(weight),
        "strokes": [{"type": "SOLID", "color": _normalize_color(color)}],
    }


def _fix_font_family(value):
    if not value:
        return "Arial"
    if "," in value:
        value = value.split(",")[0]
    return value.replace('"', "").strip()


def _parse_box_shadow(value):
    if not value or value.lower() == "none":
        return []
    match = re.search(r"rgba?\([^)]*\)|#(?:[0-9a-fA-F]{3,8})", value)
    if not match:
        return []
    shadow_color = _normalize_color(match.group(0))
    offset_x = 0.0
    offset_y = 0.0
    radius = 0.0
    numbers = [float(n) for n in re.findall(r"-?\d*\.?\d+", value)]
    if len(numbers) >= 3:
        offset_x = numbers[0]
        offset_y = numbers[1]
        radius = numbers[2]
    return [{
        "type": "DROP_SHADOW",
        "color": shadow_color,
        "radius": radius,
        "offset": {"x": offset_x, "y": offset_y},
    }]


def build_element_snapshot(label, rect, style, text=""):
    width = round(_to_float(rect.get("width"), 0))
    height = round(_to_float(rect.get("height"), 0))
    background_color = style.get("backgroundColor")
    background = []
    if background_color and background_color.lower() not in {"rgba(0, 0, 0, 0)", "rgba(0,0,0,0)", "transparent"}:
        background.append({"type": "SOLID", "color": _normalize_color(background_color)})

    padding = _parse_padding(style.get("padding") or "0px")
    border = _parse_border(style)
    box_shadow = _parse_box_shadow(style.get("boxShadow") or "")
    font_family = _fix_font_family(style.get("fontFamily"))
    font_size = _to_float(style.get("fontSize"), 0)
    font_weight = style.get("fontWeight")
    try:
        font_weight_int = int(float(font_weight)) if font_weight not in (None, "", "normal", "bold") else 400
    except (TypeError, ValueError):
        font_weight_int = 400

    display = (style.get("display") or "block").lower()
    flex_direction = (style.get("flexDirection") or "").lower()
    if display.startswith("flex"):
        mode = "HORIZONTAL" if flex_direction in {"row", "row-reverse"} else "VERTICAL"
    else:
        mode = "VERTICAL"

    justify_content = (style.get("justifyContent") or "").upper()
    align_items = (style.get("alignItems") or "").upper()
    layout = {
        "mode": mode,
        "wrap": "NO_WRAP",
        "primaryAxisAlign": {
            "CENTER": "CENTER",
            "FLEX_START": "MIN",
            "FLEX_END": "MAX",
            "SPACE_BETWEEN": "SPACE_BETWEEN",
            "SPACE_AROUND": "SPACE_AROUND",
        }.get(justify_content, "MIN"),
        "counterAxisAlign": {
            "CENTER": "CENTER",
            "FLEX_START": "MIN",
            "FLEX_END": "MAX",
            "STRETCH": "STRETCH",
        }.get(align_items, "CENTER"),
        "primaryAxisSizingMode": "FIXED",
        "counterAxisSizingMode": "FIXED",
    }

    typography = {
        "fontFamily": font_family,
        "fontPostScriptName": font_family,
        "fontSize": round(font_size) if font_size else 0,
        "fontWeight": font_weight_int,
        "lineHeightPx": round(font_size) if font_size else 0,
        "lineHeightPercent": 100.0,
        "lineHeightUnit": "PIXELS",
        "letterSpacing": _to_float(style.get("letterSpacing"), 0),
        "color": _normalize_color(style.get("color") or "#000000"),
        "textAlignHorizontal": (style.get("textAlign") or "LEFT").upper(),
        "textAlignVertical": "TOP",
    }

    return {
        "element": label,
        "width": width,
        "height": height,
        "x": round(_to_float(rect.get("x"), 0)),
        "y": round(_to_float(rect.get("y"), 0)),
        "layout": layout,
        "padding": {"top": round(padding["top"]), "right": round(padding["right"]), "bottom": round(padding["bottom"]), "left": round(padding["left"])},
        "spacing": {"itemSpacing": round(_to_float(style.get("columnGap") or style.get("gap"), 0))},
        "background": background,
        "border": border,
        "cornerRadius": round(_to_float(style.get("borderRadius"), 0)),
        "effects": box_shadow,
        "text": text,
        "typography": typography,
        "tag": style.get("tagName") or "",
        "type": style.get("type") or "",
    }


def capture_page_snapshot(page, navigation_status: str = "current", exclude_navigation: bool = True, nav_selectors: str = None) -> dict:
    import os
    raw_nav_selectors = nav_selectors or os.environ.get("SIEBEL_NAV_SELECTORS") or 'header, nav, [role="menubar"], [role="navigation"], [role="tablist"], .siebui-nav-tier1, .siebui-nav-tier2, .siebui-nav-tier3, #j_s_sctrl_tabScreen, #srch_toolbar_text_box, #srch_toolbar_option, #tb_0, #tb_1, #tb_2, #tb_3, #tb_4, .siebui-subview-tab'
    NAV_SELECTORS = ", ".join(part.strip() for part in str(raw_nav_selectors).split(",") if part.strip())

    if exclude_navigation:
        try:
            content_el = page.locator("[role='region'], [role='form'], .siebui-applet, .swe-applet, div[id*='_div']").first
            visible_text = content_el.inner_text(timeout=2000)
        except Exception:
            visible_text = page.locator("body").inner_text()
    else:
        visible_text = page.locator("body").inner_text()

    heading_text = page.locator("h1, h2, h3, h4, h5, h6, [role='heading']").evaluate_all(
        """
        (elements) => {
          const visible = elements.find((element) => {
            const style = getComputedStyle(element);
            const rect = element.getBoundingClientRect();
            return rect.width > 0 && rect.height > 0 &&
              style.visibility !== 'hidden' && style.display !== 'none';
          });
          return visible ? visible.innerText.trim() : '';
        }
        """
    )

    controls = page.locator("input, select, textarea, button, a").evaluate_all(
        """
        (els, args) => {
          const excludeNav = args.excludeNav;
          const navSelectors = args.navSelectors;
          const visible = [];
          let minContentY = 0;
          if (excludeNav) {
            const headingEl = document.querySelector('h1, h2, h3, h4, h5, h6, [role="heading"]');
            if (headingEl) {
              const hRect = headingEl.getBoundingClientRect();
              if (hRect.top > 0) minContentY = hRect.top - 20;
            }
          }
          for (const el of els) {
            const rect = el.getBoundingClientRect();
            if (excludeNav) {
              if (el.closest(navSelectors)) continue;
              if (minContentY > 0 && (rect.top + rect.height) < minContentY) continue;
              if (rect.top > (window.innerHeight - 80)) continue;
            }
            const style = window.getComputedStyle(el);
            const isVisible = !!(rect.width || rect.height || rect.top || rect.left) && style.visibility !== 'hidden' && style.display !== 'none';
            if (!isVisible) continue;

            const label = (() => {
              const id = el.id;
              if (!id) return '';
              const lab = document.querySelector('label[for="' + id + '"]');
              return lab ? (lab.textContent || '').trim() : '';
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
                const weight = parseFloat(style.borderTopWidth || style.borderWidth || '0');
                return weight > 0 ? { weight, strokes: [{ type: 'SOLID', color: style.borderTopColor || style.borderColor || '#000000' }] } : { weight: 0, strokes: [] };
              })(),
              cornerRadius: parseFloat(style.borderRadius || '0') || 0,
              effects: style.boxShadow && style.boxShadow !== 'none' ? [{ type: 'DROP_SHADOW', color: style.boxShadow.match(/rgba?\\([^)]*\\)|#(?:[0-9a-fA-F]{3,8})/)?.[0] || '#00000014', radius: 0, offset: { x: 0, y: 0 } }] : [],
              typography: {
                fontFamily: style.fontFamily,
                fontSize: parseFloat(style.fontSize || '0') || 0,
                fontWeight: parseInt(style.fontWeight || '400', 10) || 400,
                lineHeightPx: parseFloat(style.lineHeight || style.fontSize || '0') || 0,
                lineHeightPercent: 100,
                lineHeightUnit: 'PIXELS',
                letterSpacing: parseFloat(style.letterSpacing || '0') || 0,
                color: style.color,
                textAlignHorizontal: style.textAlign || 'LEFT',
                textAlignVertical: 'TOP'
              }
            });
          }
          return visible;
        }
        """,
        arg={"excludeNav": exclude_navigation, "navSelectors": NAV_SELECTORS}
    )

    text_elements = page.locator("body").evaluate(
                """
                (root, args) => {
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
                    const semanticSelector = 'h1, h2, h3, h4, h5, h6, label, button, a, [role]';
                    const visibleElement = (element) => {
                        for (let current = element; current && current !== root;) {
                            const style = getComputedStyle(current);
                            if (style.visibility === 'hidden' || style.display === 'none') return false;
                            current = current.parentElement || current.getRootNode().host || null;
                        }
                        return true;
                    };
                    const treeRoots = [root];
                    for (let index = 0; index < treeRoots.length; index++) {
                        for (const element of treeRoots[index].querySelectorAll('*')) {
                            if (element.shadowRoot) treeRoots.push(element.shadowRoot);
                        }
                    }
                    const elements = treeRoots.flatMap((treeRoot) => Array.from(treeRoot.querySelectorAll('*')));
                    const box = (rect) => ({
                        x: Math.round(rect.x), y: Math.round(rect.y),
                        width: Math.round(rect.width), height: Math.round(rect.height),
                    });
                    const styleData = (style) => ({
                        fontFamily: style.fontFamily,
                        fontSize: style.fontSize,
                        fontWeight: style.fontWeight,
                        lineHeight: style.lineHeight,
                        color: style.color,
                        textAlign: style.textAlign,
                        letterSpacing: style.letterSpacing,
                        textDecorationLine: style.textDecorationLine,
                    });
                    const records = [];
                    const nodeReferences = [];
                    const textNodes = [];
                    for (const treeRoot of treeRoots) {
                        const textWalker = document.createTreeWalker(treeRoot, NodeFilter.SHOW_TEXT);
                        let node;
                        while ((node = textWalker.nextNode())) textNodes.push(node);
                    }
                    for (const node of textNodes) {
                        const text = node.nodeValue.trim();
                        const parent = node.parentElement;
                        if (!text || !parent || !visibleElement(parent)) continue;

                        const range = document.createRange();
                        range.selectNodeContents(node);
                        const textRect = range.getBoundingClientRect();
                        if (!textRect.width && !textRect.height) continue;
                        if (excludeNav) {
                            if (parent.closest(navSelectors)) continue;
                            if (minContentY > 0 && (textRect.top + textRect.height) < minContentY) continue;
                            if (textRect.top > (window.innerHeight - 80)) continue;
                        }

                        const semantic = parent.closest(semanticSelector);
                        const label = parent.closest('label');
                        let field = label ? label.control : null;
                        if (!field && label && label.htmlFor) field = document.getElementById(label.htmlFor);
                        if (!field && label) field = label.querySelector('input, select, textarea, button');

                        const markerMatches = [];
                        const markerPattern = /[*＊]+/gu;
                        let markerMatch;
                        while ((markerMatch = markerPattern.exec(node.nodeValue))) {
                            const markerRange = document.createRange();
                            markerRange.setStart(node, markerMatch.index);
                            markerRange.setEnd(node, markerMatch.index + markerMatch[0].length);
                            const markerRect = markerRange.getBoundingClientRect();
                            markerMatches.push({
                                text: markerMatch[0],
                                source: 'text',
                                bounds: box(markerRect),
                                color: getComputedStyle(parent).color,
                            });
                        }

                        const labelText = label ? label.innerText.trim() : '';
                        let nearbyControl = null;
                        if (!field) {
                            for (let container = parent; container && container !== root; container = container.parentElement) {
                                const candidates = container.querySelectorAll('input, select, textarea, button');
                                if (candidates.length === 1) {
                                    const candidate = candidates[0];
                                    nearbyControl = {
                                        relation: 'nearest-shared-container',
                                        tag: candidate.tagName,
                                        id: candidate.id || '',
                                        name: candidate.name || '',
                                        type: candidate.type || '',
                                        required: candidate.required || candidate.getAttribute('aria-required') === 'true',
                                    };
                                    break;
                                }
                            }
                        }
                        const associatedRequired = field
                            ? field.required || field.getAttribute('aria-required') === 'true'
                            : null;
                        const semanticRect = semantic ? semantic.getBoundingClientRect() : null;
                        const record = {
                            text,
                            tag: parent.tagName,
                            id: parent.id || '',
                            role: parent.getAttribute('role') || '',
                            bounds: box(textRect),
                            style: styleData(getComputedStyle(parent)),
                            semanticContext: semantic ? {
                                tag: semantic.tagName,
                                id: semantic.id || '',
                                role: semantic.getAttribute('role') || '',
                                bounds: box(semanticRect),
                                style: styleData(getComputedStyle(semantic)),
                            } : null,
                            labelAssociation: label ? {
                                text: labelText,
                                id: label.id || '',
                                for: label.htmlFor || '',
                                control: field ? {
                                    tag: field.tagName,
                                    id: field.id || '',
                                    name: field.name || '',
                                    type: field.type || '',
                                    required: associatedRequired,
                                } : null,
                            } : null,
                            nearbyControl,
                            requiredMarkers: markerMatches,
                            associatedFieldRequired: associatedRequired,
                        };
                        records.push(record);
                        nodeReferences.push({ node, record, rect: textRect });
                    }

                    for (const element of elements) {
                        if (!visibleElement(element)) continue;
                        if (excludeNav && element.closest(navSelectors)) continue;
                        const elementRect = element.getBoundingClientRect();
                        if (!elementRect.width && !elementRect.height) continue;
                        for (const pseudo of ['::before', '::after']) {
                            const pseudoStyle = getComputedStyle(element, pseudo);
                            const content = pseudoStyle.content;
                            if (!content || content === 'none' || content === 'normal') continue;
                            const text = content.replace(/^['"]|['"]$/g, '').trim();
                            if (!text) continue;
                            const markers = [];
                            const markerPattern = /[*＊]+/gu;
                            let markerMatch;
                            while ((markerMatch = markerPattern.exec(text))) {
                                markers.push({
                                    text: markerMatch[0],
                                    source: pseudo,
                                    bounds: box(elementRect),
                                    color: pseudoStyle.color,
                                });
                            }
                            const semantic = element.closest(semanticSelector);
                            const semanticRect = semantic ? semantic.getBoundingClientRect() : null;
                            const record = {
                                text,
                                source: 'generated-content',
                                pseudo,
                                bounds: box(elementRect),
                                boundsSource: 'generated-content-container',
                                tag: element.tagName,
                                id: element.id || '',
                                style: styleData(pseudoStyle),
                                semanticContext: semantic ? {
                                    tag: semantic.tagName,
                                    id: semantic.id || '',
                                    role: semantic.getAttribute('role') || '',
                                    bounds: box(semanticRect),
                                    style: styleData(getComputedStyle(semantic)),
                                } : null,
                                requiredMarkers: markers,
                                associatedFieldRequired: null,
                            };
                            records.push(record);
                            nodeReferences.push({ node: element, record, rect: elementRect });
                        }
                    }

                    const ancestors = (element) => {
                        const result = [];
                        for (let current = element; current && current !== root;) {
                            result.push(current);
                            current = current.parentElement || current.getRootNode().host || null;
                        }
                        return result;
                    };
                    for (const marker of nodeReferences.filter(({ record }) => /^[*＊]+$/u.test(record.text))) {
                        const markerAncestors = ancestors(marker.node.parentElement);
                        const candidates = nodeReferences.filter((candidate) => {
                            if (candidate === marker || /^[*＊]+$/u.test(candidate.record.text)) return false;
                            const candidateAncestors = ancestors(candidate.node.parentElement);
                            const sharedContainer = markerAncestors.find((element) => candidateAncestors.includes(element));
                            if (!sharedContainer) return false;
                            const verticalOverlap = Math.min(
                                marker.rect.bottom, candidate.rect.bottom,
                            ) - Math.max(marker.rect.top, candidate.rect.top);
                            return verticalOverlap > 0;
                        });
                        candidates.sort((left, right) => {
                            const markerCenter = marker.rect.left + marker.rect.width / 2;
                            const leftCenter = left.rect.left + left.rect.width / 2;
                            const rightCenter = right.rect.left + right.rect.width / 2;
                            return Math.abs(markerCenter - leftCenter) - Math.abs(markerCenter - rightCenter);
                        });
                        const associatedText = candidates[0];
                        if (associatedText) {
                            const markerData = {
                                text: marker.record.text,
                                source: 'adjacent-text-node',
                                bounds: marker.record.bounds,
                                color: marker.record.style.color,
                            };
                            marker.record.markerAssociation = {
                                text: associatedText.record.text,
                                bounds: associatedText.record.bounds,
                                relation: 'nearest-visible-text-on-same-line',
                            };
                            associatedText.record.requiredMarkers.push(markerData);
                        }
                    }
                    return records;
                }
                """,
                arg={"excludeNav": exclude_navigation, "navSelectors": NAV_SELECTORS}
        )

    return {
        "pageTitle": page.title(),
        "url": page.url,
        "navigationStatus": navigation_status,
        "screen": {
            "width": page.viewport_size["width"] if page.viewport_size else 0,
            "height": page.viewport_size["height"] if page.viewport_size else 0,
        },
        "heading": heading_text,
        "visibleText": visible_text[:4000],
        "controls": controls,
        "visualSections": controls,
        "textElements": text_elements,
        "capturedAt": datetime.now(timezone.utc).isoformat(),
    }
