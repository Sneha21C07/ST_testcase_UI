"""Generate UI/UX TOM CSV from a Requirements Catalog markdown.

This single script is intentionally generic and produces the CSV format required
by the UI/UX agent contract (TOM_NUM, User_Journey, TOM Description, Order_Steps,
Post_Verification). It accepts an optional Figma markdown to extract example
values (address, customer name, quote number, coverage examples) and an
optional HLD JSON (output of extract_hld_rules.py) to enrich post-verification.

Usage:
  python scripts/generate_test_cases.py --requirements <requirements.md> --out <out.csv> [--figma <figma.md>] [--hld-json <hld.json>] [--debug <dir>]

The generator uses heuristics: it turns each meaningful subsection (###) into a
TOM and converts bullet lists into verification points and ordered steps.
Designed to be conservative (no invention of out-of-scope flows).
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
from typing import Dict, List, Optional, Tuple


CSV_HEADERS = ["TOM_NUM", "User_Journey", "TOM Description", "Order_Steps", "Post_Verification"]


DOMAIN_CONFIG = {
    'generic': {
        'name': 'Generic UI',
        'entities': [],
    },
    'mobile_plp': {
        'name': 'Mobile PLP',
        'entities': ['device', 'plan', 'bundle', 'rtsa', 'store stock', 'purchase & offer details'],
    }
}

def read_text(path: str) -> str:
    with open(path, 'r', encoding='utf-8') as fh:
        return fh.read()


def extract_examples_from_text(text: str) -> Dict[str, str]:
    examples: Dict[str, str] = {}
    m = re.search(r"Name\s+([A-Z][A-Za-z0-9 \-']{2,40})", text)
    if m:
        examples['customer_name'] = m.group(1).strip()
    m = re.search(r"Quote number\s*[:\-]?\s*([0-9]{6,20})", text, re.IGNORECASE)
    if m:
        examples['quote_number'] = m.group(1).strip()
    m = re.search(r"Results for\s+([0-9A-Za-z\.,\s\-]+)\s", text)
    if m:
        examples['coverage_address'] = m.group(1).strip()
    m_all = re.findall(r"(4G\s*-\s*Available|5G\s*-\s*Outdoor only|5G NSA\s*-\s*Not available)", text, re.IGNORECASE)
    if m_all:
        examples['coverage_examples'] = ", ".join(m_all)
    return examples


def get_root_scope(md: str) -> str:
    # prefer an H1 or H2 title as the document scope name
    for ln in md.splitlines():
        m = re.match(r"^#\s+(.+)", ln)
        if m:
            return m.group(1).strip()
    for ln in md.splitlines():
        m = re.match(r"^##\s+(.+)", ln)
        if m:
            return m.group(1).strip()
    # fallback to generic filename indicator
    return "UI Flow"


def build_generic_behavior_templates(root_scope: str, examples: Dict[str, str], domain: str = 'generic') -> Dict[str, Dict[str, str]]:
    """Return generic behaviour templates that are domain-agnostic.

    Each template uses `root_scope` and lightly mentions domain entities when
    available via `DOMAIN_CONFIG` but does not hardcode domain concepts.
    """
    cfg = DOMAIN_CONFIG.get(domain, DOMAIN_CONFIG['generic'])
    entities = cfg.get('entities', [])
    entity_label = entities[0] if entities else 'item'

    def base_steps(extra: List[str]) -> str:
        lines = [f"1. Login to the app with appropriate access.", f"2. Navigate to {root_scope}."]
        n = 3
        for e in extra:
            lines.append(f"{n}. {e}")
            n += 1
        if examples:
            ex_text = []
            if 'coverage_address' in examples:
                ex_text.append(f"Coverage address '{examples['coverage_address']}'")
            if 'customer_name' in examples:
                ex_text.append(f"Customer name '{examples['customer_name']}'")
            if ex_text:
                lines.append(f"{n}. Example values from source: {('; '.join(ex_text))}.")
        return "\n".join(lines)

    templates: Dict[str, Dict[str, str]] = {}
    templates['page_shell'] = {
        'title': f"{root_scope} - Page shell",
        'description': f"Validate {root_scope} page shell and primary navigation",
        'steps': base_steps([f"Confirm primary navigation and header are visible.", f"Verify primary actions are present (primary/secondary)."]),
        'verification': "- Page header and primary navigation shown.\n- Primary and secondary actions available."
    }

    templates['search'] = {
        'title': f"{root_scope} - Search",
        'description': f"Validate Search behaviour for {entity_label} list",
        'steps': base_steps([f"Enter a search term in Search and execute.", f"Observe filtered results for {entity_label}s."]),
        'verification': "- Matching items are displayed.\n- Non-matching items are hidden.\n- Clearing search restores default results."
    }

    templates['filter'] = {
        'title': f"{root_scope} - Filter",
        'description': f"Validate Filter behaviour for {entity_label} list",
        'steps': base_steps([f"Apply a filter (e.g., brand) and observe results."]),
        'verification': "- Only selected filter results are displayed.\n- Active filter indicator is visible."
    }

    templates['sort'] = {
        'title': f"{root_scope} - Sort",
        'description': f"Validate Sort behaviour for lists",
        'steps': base_steps([f"Apply sort options and observe ordering."]),
        'verification': "- List is ordered according to selected sort option.\n- Sort selection persists while on the page."
    }

    templates['pagination'] = {
        'title': f"{root_scope} - Pagination",
        'description': "Validate pagination or carousel behaviour",
        'steps': base_steps(["Use next/previous navigation and observe visible items.", "Verify item counter updates accordingly."]),
        'verification': "- Item counter displays visible range and total.\n- Next/previous navigation updates visible items without breaking context."
    }

    templates['primary_action'] = {
        'title': f"{root_scope} - Primary Action",
        'description': "Validate the primary action behaviour (e.g., Add to cart / Create order)",
        'steps': base_steps([f"Perform primary action on a {entity_label} (if applicable)."]),
        'verification': "- Primary action success message displayed.\n- Relevant outcome (e.g., item added) is observed."
    }

    templates['validation_message'] = {
        'title': f"{root_scope} - Validation Message",
        'description': "Validate the validation messaging when required inputs are missing",
        'steps': base_steps(["Trigger validation by leaving required inputs empty and performing the action."]),
        'verification': "- Validation message is displayed and action is blocked."
    }

    templates['modal_open'] = {
        'title': f"{root_scope} - Modal Open",
        'description': "Validate opening modal / details view",
        'steps': base_steps(["Open details modal for an item and inspect content."]),
        'verification': "- Modal opens and expected sections are visible."
    }

    templates['modal_close'] = {
        'title': f"{root_scope} - Modal Close",
        'description': "Validate closing modal and persisting/discarding changes",
        'steps': base_steps(["Change values in modal and Cancel or Save as appropriate."]),
        'verification': "- Cancel discards changes and closes modal.\n- Save applies changes when used."
    }

    return templates


def build_action_templates(root_scope: str, examples: Dict[str, str], domain: str = 'mobile_plp') -> Dict[str, Dict[str, str]]:
    # Build action templates by delegating to the generic behavior engine,
    # then layering any domain-specific templates from DOMAIN_CONFIG.
    templates = build_generic_behavior_templates(root_scope, examples, domain)

    # Mobile PLP domain-specific templates (kept in domain layer)
    if domain == 'mobile_plp':
        def base_steps_mobile(extra: List[str]) -> str:
            lines = [f"1. Login to Siebel assisted UI with Sales Calculator access.", f"2. Navigate to Sales Calculator and open the {root_scope} flow from quote context."]
            n = 3
            for e in extra:
                lines.append(f"{n}. {e}")
                n += 1
            return "\n".join(lines)

        templates['add_to_cart_validation_no_selection'] = {
            'title': f"{root_scope} - Add to cart validation no selection",
            'description': "Validate Add to cart when no device and no plan are selected",
            'steps': base_steps_mobile(["Keep all device tiles unselected.", "Keep all plan tiles unselected.", "Click Add to cart.", "Observe validation region above listing tabs."]),
            'verification': "- Validation message is shown and add blocked.\n- No new service row is created."
        }
        templates['add_to_cart_success'] = {
            'title': f"{root_scope} - Add to cart success",
            'description': "Validate successful add to cart for device plus plan",
            'steps': base_steps_mobile(["Select one compatible device and plan.", "Optionally populate delivery using Same as coverage check when enabled.", "Click Add to cart.", "Verify New service row appears in New services section."]),
            'verification': "- Message shown: \"Cart updated\".\n- New service row created with Edit controls."
        }
        templates['plan_first'] = {
            'title': f"{root_scope} - Plan-first selection",
            'description': "Validate plan-first selection updates Selected state",
            'steps': base_steps_mobile(["Select one plan tile first.", "Verify plan state changes to Selected.", "Verify compatible devices remain selectable.", "Click Clear selection and confirm Selected state resets."]),
            'verification': "- Plan Selected state applied; device list refreshes to compatible options.\n- Clear selection removes Selected state."
        }
        templates['device_first'] = {
            'title': f"{root_scope} - Device-first selection",
            'description': "Validate device-first flow and compatible plan refresh",
            'steps': base_steps_mobile(["Select one device tile first.", "Verify device tile changes to Selected.", "Verify plans list refreshes for compatible plans.", "Select one compatible plan tile."]),
            'verification': "- Device Selected state applied; plan list refreshes for compatible plans."
        }
        templates['calculate_bundle'] = {
            'title': f"{root_scope} - Bundle calculation default",
            'description': "Validate Calculate Bundle & Save action default flow",
            'steps': base_steps_mobile(["Create eligible cart baseline with multiple services.", "Click Calculate Bundle & Save.", "Wait for processing completion.", "Verify cart remains editable after calculation."]),
            'verification': "- Message shown: \"Bundle and save calculation is completed.\".\n- Calculation completes and cart editable."
        }

    return templates


def detect_actions_in_doc(md: str) -> List[str]:
    actions: List[str] = []
    # broadened detection to include explicit UI behaviours present in the PINK
    checks = [
        ('page_shell', r'category tabs|Calculate Bundle & Save|View purchase & offer details|Primary tabs'),
        ('add_to_cart_validation_no_selection', r'Add to cart.*no|Please select plan|Please select device|Validation message'),
        ('add_to_cart_success', r'Add to cart'),
        ('calculate_bundle', r'Calculate Bundle & Save|Bundle and save'),
        ('search', r'\bSearch\b|Search button|Search field|Enter search'),
        ('sort', r'Sort by|Most popular|Latest Release|Price \(High\)|Price \(Low\)|\bsort\b'),
        ('filter', r'Filter by|Filter options|Filter by brand|Brand filter|Filter\b'),
        ('pagination', r'pagination|carousel|item counter|next arrow|previous arrow'),
        ('same_as_coverage', r'Same as coverage|Same as coverage check|Same as coverage checkbox'),
        ('purchase_details', r'View purchase & offer details|Purchase & Offer Details'),
        ('edit_service', r'Edit service|Configure service|Cancel editing|Save and add to cart'),
        ('stock', r'In Stock|Out of Stock|Low Stock|Back-order|Store stock|Check store stock'),
        ('rtsa', r'RTSA|stock check|rtsa'),
    ]
    for key, pattern in checks:
        if re.search(pattern, md, re.IGNORECASE):
            actions.append(key)
    # preserve order and uniqueness
    seen = set()
    out: List[str] = []
    for a in actions:
        if a in seen:
            continue
        seen.add(a)
        out.append(a)
    return out


def detect_behaviors_in_doc(md: str) -> List[str]:
    """Detect UI behaviors from markdown for dynamic scenario generation."""
    keys = []
    map_checks = [
        ('search', r'\bsearch\b'),
        ('filter', r'\bfilter\b|Filter by'),
        ('sort', r'\bsort\b|Sort by'),
        ('pagination', r'pagination|page\s?counter|carousel'),
        ('stock', r'In Stock|Out of Stock|Low Stock|Back-order|stock state'),
        ('rtsa', r'RTSA|stock check|technical error'),
        ('add_to_cart', r'Add to cart'),
        ('calculate_bundle', r'Calculate Bundle & Save|Bundle and save'),
        ('purchase_details', r'purchase & offer details|Purchase & Offer Details'),
        ('same_as_coverage', r'Same as coverage|Same as coverage'),
        ('edit_service', r'Edit service|Edit controls|Edit row'),
    ]
    for k, pat in map_checks:
        if re.search(pat, md, re.IGNORECASE):
            keys.append(k)
    return keys


def split_sections(md: str) -> List[Tuple[str, str]]:
    lines = md.splitlines()
    sections: List[Tuple[str, str]] = []
    cur_heading = ""
    cur_buf: List[str] = []
    for line in lines:
        if re.match(r"^#{2,3}\s+", line):
            if cur_heading or cur_buf:
                sections.append((cur_heading.strip(), "\n".join(cur_buf).strip()))
            cur_heading = re.sub(r"^#+\s+", "", line).strip()
            cur_buf = []
        else:
            cur_buf.append(line)
    if cur_heading or cur_buf:
        sections.append((cur_heading.strip(), "\n".join(cur_buf).strip()))
    return sections


def extract_bullets(content: str) -> List[str]:
    bullets: List[str] = []
    for ln in content.splitlines():
        ln = ln.strip()
        if not ln:
            continue
        if re.match(r"^[-\*•]\s+", ln):
            bullets.append(re.sub(r"^[-\*•]\s+", "", ln).strip())
        elif re.match(r"^\d+\.\s+", ln):
            bullets.append(ln)
    return bullets


def make_order_steps(base_steps: List[str], checks: List[str], examples: Dict[str, str]) -> str:
    steps: List[str] = []
    steps.append("1. Login to Siebel assisted UI with Sales Calculator access.")
    steps.append("2. Navigate to Sales Calculator and open the Mobile PLP flow from quote context.")
    n = 3
    for s in base_steps:
        steps.append(f"{n}. {s}")
        n += 1
    if checks:
        for chk in checks:
            steps.append(f"{n}. Verify: {chk}")
            n += 1
    if examples:
        example_lines = []
        if 'coverage_address' in examples:
            example_lines.append(f"Coverage address '{examples['coverage_address']}'")
        if 'customer_name' in examples:
            example_lines.append(f"Customer name '{examples['customer_name']}'")
        if 'quote_number' in examples:
            example_lines.append(f"Quote number '{examples['quote_number']}'")
        if 'coverage_examples' in examples:
            example_lines.append(f"coverage results '{examples['coverage_examples']}'")
        if example_lines:
            steps.append(f"{n}. Example values from source: {('; '.join(example_lines))}.")
    return "\n".join(steps)


def make_post_verification(bullets: List[str], examples: Dict[str, str], section_heading: Optional[str] = None) -> str:
    # Convert requirement-like bullets into tester-verifiable outcome lines.
    def is_label_like(text: str) -> bool:
        # Heuristic: short noun phrases without verbs are labels (e.g., "Product name", "Storage", "Controls")
        if not text or len(text.strip()) == 0:
            return True
        t = re.sub(r"\[.*?\]", '', text).strip()
        # too long is probably a real sentence
        words = re.findall(r"\w+", t)
        if len(words) > 10:
            return False
        # common verbs that indicate actions/assertions
        verbs = ['display', 'show', 'verify', 'click', 'select', 'enter', 'apply', 'update', 'add', 'remove', 'open', 'save', 'create', 'calculate', 'navigate', 'enable', 'disable', 'populate', 'clear', 'filter', 'sort', 'search']
        lower = t.lower()
        for v in verbs:
            if re.search(rf"\b{re.escape(v)}\b", lower):
                return False
        # if it contains punctuation like ':' or parentheses it's likely descriptive, treat as non-label
        if re.search(r'[:\(\)]', t):
            return False
        # short without verbs -> label
        return len(words) <= 4

    def convert(b: str) -> List[str]:
        s = re.sub(r"\[Figma\]|\[HLD\]|\[MISSING\]", '', b, flags=re.IGNORECASE).strip()
        # ignore label-like bullets and doc-only tags
        if is_label_like(s):
            return []
        # Filter rules
        if re.search(r'filter by|Filter by|brand filter', b, re.IGNORECASE):
            return [
                'Only selected brand devices are displayed.',
                'Active filter indicator is visible.',
                'Product count updates to reflect the filter.'
            ]
        # Search rules
        if re.search(r'\bsearch\b|Search field|Search button', b, re.IGNORECASE):
            return [
                'Matching devices are displayed.',
                'Non-matching devices are hidden.',
                'Search field retains entered value.',
                'Clearing search restores default results.'
            ]
        # Sort rules
        if re.search(r'\bsort\b|Sort by|Most popular|Latest Release', b, re.IGNORECASE):
            return [
                'List is ordered according to the selected sort option.',
                'Sort selection persists while on the page.'
            ]
        # Pagination
        if re.search(r'pagination|carousel|item counter|next arrow|previous arrow', b, re.IGNORECASE):
            return [
                'Item counter displays the visible range and total.',
                'Next/previous navigation updates visible items without breaking context.',
            ]
        # Add to cart / cart messages
        if re.search(r'add to cart|cart updated|New service row', b, re.IGNORECASE):
            return [
                'Cart updated message is displayed.',
                'New service row is created.',
                'Selected device and plan appear in the cart.'
            ]
        # RTSA / stock errors
        if re.search(r'RTSA|technical error|stock check|RTSA error', b, re.IGNORECASE):
            return [
                'RTSA error message is displayed on the impacted item.',
                'User can continue with other valid items despite RTSA errors.'
            ]
        # Eligibility / bundle
        if re.search(r'eligible|not eligible|bundle|Calculate Bundle & Save', b, re.IGNORECASE):
            return [
                'Bundle calculation result is displayed and cart remains editable.',
                'Ineligible mixes produce a not-eligible note and no discount applied.'
            ]
        # Stock states explicit
        if re.search(r'In Stock|Out of Stock|Low Stock|Back-order|Store stock', b, re.IGNORECASE):
            return [
                'Stock state is displayed on the item card (In stock / Out of stock / Low stock).',
                'Out of stock items cannot be added; advisory message shown.'
            ]
        # fallback: if bullet contains an action verb produce a generic verify line, otherwise ignore.
        short = re.sub(r'^\d+\.\s*', '', s)
        short = re.sub(r'\s+', ' ', short).strip()
        if short and not is_label_like(short):
            return [f"Verify that the described behaviour occurs: {short}."]
        return []

    lines: List[str] = []
    for b in bullets:
        for out in convert(b):
            if out and out not in lines:
                lines.append(out)

    # If bullets produced no verifications but the section heading indicates a known behaviour,
    # produce canonical expected outcomes for that heading.
    heading = (section_heading or '').lower() if section_heading else ''
    if not lines and heading:
        if re.search(r'\bsearch\b', heading):
            lines = [
                'Matching devices are displayed.',
                'Non-matching devices are hidden.',
                'Search field retains entered value.',
                'Clearing search restores default results.'
            ]
        elif re.search(r'\bfilter\b', heading):
            lines = [
                'Only selected brand devices are displayed.',
                'Active filter indicator is visible.',
                'Product count updates accordingly.'
            ]
        elif re.search(r'\bsort\b', heading):
            lines = [
                'List is ordered according to the selected sort option.',
                'Sort selection persists while on the page.'
            ]
        elif re.search(r'pagination|carousel|item counter', heading):
            lines = [
                'Item counter shows visible range and total.',
                'Next/previous navigation updates visible items without breaking context.'
            ]
        elif re.search(r'add to cart', heading):
            lines = [
                'Cart updated message is displayed.',
                'New service row is created.',
                'Selected device and plan appear in the cart.'
            ]
        elif re.search(r'same as coverage', heading):
            lines = [
                'When enabled, Same as coverage populates delivery details.',
                'When disabled, manual delivery entry is required.'
            ]
        elif re.search(r'purchase|offer details', heading):
            lines = [
                'Purchase & Offer Details open with expected sections: Next expected monthly bill, Recurring charges, One time charges, Total.'
            ]
        elif re.search(r'edit service|configurator|configure service', heading):
            lines = [
                'Cancel editing discards changes and closes the modal.',
                'Save and add to cart creates a configured new service in the cart.'
            ]
        elif re.search(r'stock|in stock|out of stock', heading):
            lines = [
                'Stock state is displayed on the item card.',
                'Out of stock items cannot be added and an advisory message is shown.'
            ]

    # include examples as concise context (not raw docs)
    if examples and lines:
        ex_lines = []
        if 'customer_name' in examples:
            ex_lines.append(f"customer {examples['customer_name']}")
        if 'quote_number' in examples:
            ex_lines.append(f"quote number {examples['quote_number']}")
        if 'coverage_address' in examples:
            ex_lines.append(f"coverage address {examples['coverage_address']}")
        if ex_lines:
            lines.append(f"Example values (for context): {('; '.join(ex_lines))}.")
    return "\n".join([f"- {l}" for l in lines])


def extract_exact_messages_from_md(full_md: str, section_text: Optional[str] = None) -> str:
    """Extract exact UI messages, popups, or success strings from markdown.

    Strategy:
    - Collect quoted strings in section_text first ("...") and inline code (`...`).
    - If none found in section, scan the full_md for quoted messages that look like UI notifications.
    - Return a newline-joined list of bullet lines with the exact message text.
    """
    msgs = []
    def collect_from_text(text: str):
        if not text:
            return
        # double-quoted strings
        for m in re.findall(r'"([^"]{3,240})"', text):
            msgs.append(m.strip())
        # backtick quoted text
        for m in re.findall(r'`([^`]{1,240})`', text):
            msgs.append(m.strip())
        # lines that look like standalone messages (short, punctuation)
        for ln in text.splitlines():
            s = ln.strip()
            if not s:
                continue
            # consider lines that are a single sentence and contain keywords
            if len(s) < 200 and (s.startswith('Values not updated') or s.startswith('Cart updated') or s.startswith('Service added to cart') or 'bundle' in s.lower() or 'not eligible' in s.lower()):
                # strip leading bullets or dashes
                s2 = re.sub(r'^[-*\s]+', '', s)
                msgs.append(s2)

    # priority: section_text
    if section_text:
        collect_from_text(section_text)
    # then full doc
    collect_from_text(full_md)

    # dedupe preserving order
    seen = set()
    out = []
    for m in msgs:
        k = re.sub(r"\s+", " ", m).strip()
        if k.lower() in seen:
            continue
        seen.add(k.lower())
        out.append(f"- {k}")
    return "\n".join(out)


def build_screen_path_steps(sections: List[Tuple[str,str]], index: int, root_scope: str, numbered: List[str], checks: List[str], examples: Dict[str,str]) -> str:
    """Build ordered steps that navigate screen-by-screen up to the target section.

    Ensures each TOM represents a screen-by-screen flow (login, navigate root,
    visit preceding screens in order, perform actions/verifications, exit).
    """
    steps: List[str] = []
    steps.append("1. Login to Siebel assisted UI with Sales Calculator access.")
    steps.append(f"2. Navigate to Sales Calculator and open the {root_scope} flow from quote context.")
    n = 3
    # add explicit, user-relevant interactions only (avoid navigating markdown headings)
    # If numbered steps exist in the section, use them as the primary actions.
    if numbered:
        for s in numbered:
            steps.append(f"{n}. {s}")
            n += 1
    else:
        # attempt to infer a primary action from the section title
        title = sections[index][0].lower() if sections[index][0] else ''
        if 'search' in title:
            steps.append(f"{n}. Enter search keyword in Search field and execute search.")
            n += 1
        if 'filter' in title or 'filter by' in title:
            steps.append(f"{n}. Apply a brand filter (e.g., Apple) and observe results.")
            n += 1
        if 'pagination' in title or 'carousel' in title:
            steps.append(f"{n}. Use next/previous to navigate pages or carousel.")
            n += 1
        if 'add to cart' in title or 'add to cart' in title:
            steps.append(f"{n}. Select device and plan then click Add to cart.")
            n += 1
    # add verification checks (translate to tester actions where possible)
    for chk in checks:
        # avoid copying raw doc tags
        clean = re.sub(r"\[.*?\]", '', chk).strip()
        if not clean:
            continue
        steps.append(f"{n}. Verify: {clean}")
        n += 1
    # example values
    if examples:
        example_lines = []
        if 'coverage_address' in examples:
            example_lines.append(f"Coverage address '{examples['coverage_address']}'")
        if 'customer_name' in examples:
            example_lines.append(f"Customer name '{examples['customer_name']}'")
        if 'quote_number' in examples:
            example_lines.append(f"Quote number '{examples['quote_number']}'")
        if example_lines:
            steps.append(f"{n}. Example values from source: {('; '.join(example_lines))}.")
            n += 1
    # exit / logout step
    steps.append(f"{n}. Exit Sales Calculator and logout.")
    return "\n".join(steps)


def generate_toms_from_markdown(md_path: str, figma_path: Optional[str] = None, hld_json: Optional[str] = None) -> List[Dict[str, str]]:
    md = read_text(md_path)
    examples = extract_examples_from_text(read_text(figma_path)) if figma_path and os.path.exists(figma_path) else {}
    if not examples:
        examples = extract_examples_from_text(md)
    if hld_json and os.path.exists(hld_json):
        try:
            h = json.loads(read_text(hld_json))
            if isinstance(h, dict):
                examples.setdefault('hld_summary', h.get('quality_gates', {}).get('requirements_count', ''))
        except Exception:
            pass
    sections = split_sections(md)
    toms: List[Dict[str, str]] = []
    counter = 1
    root_scope = get_root_scope(md)
    # Headings that are documentation-only and should not become TOMs
    IGNORE_HEADINGS = [
        'validation scenarios', 'negative scenarios', 'boundary scenarios',
        'restrictions', 'limits', 'eligibility rules', 'compatibility rules',
        'traceability notes', 'missing requirements', 'notes', 'appendix',
        # explicit HLD / documentation sections to skip
        'business rules', 'hld enrichments', 'rtsa rules', 'stock rules', 'warning messages', 'success messages', 'hld', 'source tags on select requirements'
    ]

    # First, generate prioritized action-based TOM templates when detected in doc
    # determine domain from document hints; default to generic unless mobile keywords found
    domain = 'mobile_plp' if re.search(r'\bmobile\b|\bplp\b', md, re.IGNORECASE) else 'generic'
    templates = build_action_templates(root_scope, examples, domain=domain)
    detected_actions = detect_actions_in_doc(md)
    # Expand templates into multiple realistic variants to increase coverage
    def expand_templates_into_variants(templates: Dict[str, Dict[str, str]], detected: List[str], start_counter: int, full_md: str) -> Tuple[List[Dict[str, str]], int]:
        out: List[Dict[str, str]] = []
        c = start_counter
        # detected document behaviors (search, filter, pagination, stock, etc.)
        behaviors = detect_behaviors_in_doc(full_md)

        # helper to add a TOM
        def add(title: str, desc: str, steps: str, verif: str):
            nonlocal c
            out.append({
                'TOM_NUM': f"TOM_{c:02d}",
                'User_Journey': title,
                'TOM Description': desc,
                'Order_Steps': steps,
                'Post_Verification': verif,
            })
            c += 1

        # Page shell always first if present
        if 'page_shell' in detected and 'page_shell' in templates:
            t = templates['page_shell']
            add(t['title'], t['description'], t['steps'], t['verification'])

        # Add-to-cart variants -- produce single clear success and validation TOMs
        if 'add_to_cart_validation_no_selection' in detected and 'add_to_cart_validation_no_selection' in templates:
            t = templates['add_to_cart_validation_no_selection']
            add(t['title'] + ' - no selection', t['description'], t['steps'], t['verification'])
            add(t['title'] + ' - missing plan or device', 'Validate Add to cart when selection incomplete', t['steps'], '- Validation message shown and add blocked.')

        if 'add_to_cart_success' in detected and 'add_to_cart_success' in templates:
            t = templates['add_to_cart_success']
            # single service success only (do not create services-count permutations)
            add(t['title'] + ' - single service', t['description'], t['steps'], t['verification'])
            # If Same-as-coverage behaviour is present, emit explicit enabled/disabled scenarios (distinct UI behaviours)
            if 'same_as_coverage' in behaviors:
                steps_enabled = t['steps'] + '\n' + '7. Enable Same as coverage checkbox and observe delivery values populate.'
                add(t['title'] + ' - Same as coverage enabled', t['description'], steps_enabled, '- Delivery populated via Same as coverage and cart updated.')
                steps_disabled = t['steps'] + '\n' + '7. Disable Same as coverage and verify manual entry possible.'
                add(t['title'] + ' - Same as coverage disabled', t['description'], steps_disabled, '- Delivery requires manual entry when Same as coverage disabled.')

        # Pagination, search, sort, filters - add discrete TOMs when behaviors are detected
        if 'pagination' in behaviors:
            add(f"{root_scope} - Pagination", 'Validate item counter and carousel pagination behavior', base_pagination_steps(root_scope, examples), '- Item counter displayed; carousel next/prev works')
        if 'search' in behaviors:
            add(f"{root_scope} - Search Device", 'Validate search filters device cards correctly', base_search_steps(root_scope, examples), '- Search narrows device list; clearing restores baseline')
        if 'sort' in behaviors:
            # prefer specific popular sort options if present in text
            if re.search(r'Most popular', full_md, re.IGNORECASE):
                add(f"{root_scope} - Sort By Most Popular", 'Validate Sort by Most Popular ordering', base_sort_filter_steps(root_scope, examples), '- List ordered by popularity')
            else:
                add(f"{root_scope} - Sort", 'Validate sort controls', base_sort_filter_steps(root_scope, examples), '- Sorting applies correctly')
        if 'filter' in behaviors:
            if re.search(r'Filter by brand', full_md, re.IGNORECASE):
                add(f"{root_scope} - Filter By Brand", 'Validate brand filter behaviour', base_sort_filter_steps(root_scope, examples), '- Filter by brand limits results to selected brand')
            else:
                add(f"{root_scope} - Filter", 'Validate filter controls', base_sort_filter_steps(root_scope, examples), '- Filters apply correctly')

        # Stock states and RTSA only when present in behaviors
        if 'stock' in behaviors:
            add(f"{root_scope} - Stock state In Stock", 'Validate In Stock visual state and add flow', base_stock_steps(root_scope, 'In Stock', examples), '- In-stock item can be added and cart updated')
            add(f"{root_scope} - Stock state Out of Stock", 'Validate Out of stock behavior', base_stock_steps(root_scope, 'Out of Stock', examples), '- Add blocked and advisory shown')
        if 'rtsa' in behaviors:
            add(f"{root_scope} - RTSA error handling", 'Validate RTSA technical error handling message', base_rtsa_error_steps(root_scope, examples), '- RTSA error displayed and user can continue with other items')

        # Purchase & Offer Details flow
        if 'purchase_details' in behaviors:
            add(f"{root_scope} - Purchase And Offer Details Open", 'Validate opening Purchase & Offer Details from PLP', base_purchase_details_steps(root_scope, examples), '- Purchase & Offer Details open with expected sections')

        # Edit service flows (cancel/edit/save)
        if 'edit_service' in behaviors:
            add(f"{root_scope} - Edit Service - Cancel Editing", 'Validate cancel editing in configurator', base_edit_service_cancel_steps(root_scope, examples), '- Changes discarded and modal closed')
            add(f"{root_scope} - Edit Service - Save and Add to Cart", 'Validate save from configurator adds new service', base_edit_service_save_steps(root_scope, examples), '- New service added with configured options')

        # Bundle calculation variants
        if 'calculate_bundle' in detected and 'calculate_bundle' in templates:
            t = templates['calculate_bundle']
            add(t['title'] + ' - eligible', t['description'], t['steps'], t['verification'])
            add(t['title'] + ' - not eligible', t['description'], t['steps'] + '\n' + '5. Verify not-eligible path occurs for non-eligible mix.', '- Not-eligible note shown and discount not applied')

        return out, c

    # helper small templates used by variants
    def base_pagination_steps(root_scope: str, examples: Dict[str, str]) -> str:
        return f"1. Login to Siebel assisted UI with Sales Calculator access.\n2. Navigate to Sales Calculator and open the {root_scope} flow from quote context.\n3. Check that item counter such as 1-3 of 50 items is displayed.\n4. Move carousel forward using next arrow.\n5. Move carousel backward using previous arrow.\n6. Verify card set changes and returns without breaking selected tab context."

    def base_search_steps(root_scope: str, examples: Dict[str, str]) -> str:
        return f"1. Login to Siebel assisted UI with Sales Calculator access.\n2. Navigate to Sales Calculator and open the {root_scope} flow from quote context.\n3. Enter known device keyword in Search.\n4. Execute search and validate results narrow to matching items.\n5. Clear search and verify default listing returns."

    def base_sort_filter_steps(root_scope: str, examples: Dict[str, str]) -> str:
        return f"1. Login to Siebel assisted UI with Sales Calculator access.\n2. Navigate to Sales Calculator and open the {root_scope} flow from quote context.\n3. Apply Sort by and Filter options and validate list updates correctly."

    def base_stock_steps(root_scope: str, stock_state: str, examples: Dict[str, str]) -> str:
        return f"1. Login to Siebel assisted UI with Sales Calculator access.\n2. Navigate to Sales Calculator and open the {root_scope} flow from quote context.\n3. Use a card showing {stock_state} status.\n4. Attempt add-to-cart and observe behavior."

    def base_rtsa_error_steps(root_scope: str, examples: Dict[str, str]) -> str:
        return f"1. Login to Siebel assisted UI with Sales Calculator access.\n2. Navigate to Sales Calculator and open the {root_scope} flow from quote context.\n3. Trigger stock check with technical error response.\n4. Observe warning under impacted item tile.\n5. Continue flow with another valid item and add to cart."

    def base_purchase_details_steps(root_scope: str, examples: Dict[str, str]) -> str:
        return f"1. Login to Siebel assisted UI with Sales Calculator access.\n2. Navigate to Sales Calculator and open the {root_scope} flow from quote context.\n3. Click View purchase & offer details on a new service row.\n4. Verify Purchase & Offer Details modal shows Next expected monthly bill, Recurring charges, One time charges, and Total."

    def base_edit_service_cancel_steps(root_scope: str, examples: Dict[str, str]) -> str:
        return f"1. Login to Siebel assisted UI with Sales Calculator access.\n2. Navigate to Sales Calculator and open the {root_scope} flow from quote context.\n3. Select a product and click Edit / Configure service.\n4. Change an editable option then click Cancel editing.\n5. Verify changes are discarded and modal closed."

    def base_edit_service_save_steps(root_scope: str, examples: Dict[str, str]) -> str:
        return f"1. Login to Siebel assisted UI with Sales Calculator access.\n2. Navigate to Sales Calculator and open the {root_scope} flow from quote context.\n3. Select a product and click Edit / Configure service.\n4. Change options and click Save and add to cart.\n5. Verify the configured service appears in New services and cart updated." 

    variants, counter = expand_templates_into_variants(templates, detected_actions, counter, md)
    toms.extend(variants)

    # Then, create TOMs per section for any remaining headings (avoid duplicates)
    used_titles = {t['User_Journey'] for t in toms}
    for idx, (heading, content) in enumerate(sections):
        # skip documentation sections that are not UI behaviours
        if heading and any(re.search(rf'\b{re.escape(h)}\b', heading, re.IGNORECASE) for h in IGNORE_HEADINGS):
            continue
        if not heading:
            if not content or len(content.strip()) < 40:
                continue
            heading = f"Untitled Section {counter}"
        if not content or len(content.strip()) < 10:
            continue
        # skip if similar to an action template title
        if heading in used_titles:
            continue
        user_journey = heading
        description = f"Validate {heading}"
        bullets = extract_bullets(content)
        numbered = [b for b in bullets if re.match(r"^\d+\.\s+", b)]
        checks = [b for b in bullets if not re.match(r"^\d+\.\s+", b)]
        order_steps = build_screen_path_steps(sections, idx, root_scope, numbered, checks[:8], examples)
        post_ver = make_post_verification(checks, examples, section_heading=heading)
        tom = {
            'TOM_NUM': f"TOM_{counter:02d}",
            'User_Journey': user_journey,
            'TOM Description': description,
            'Order_Steps': order_steps,
            'Post_Verification': post_ver,
        }
        toms.append(tom)
        counter += 1
    if not toms:
        bullets = extract_bullets(md)
        order_steps = build_screen_path_steps(sections, 0, root_scope, [], bullets[:8], examples)
        post_ver = make_post_verification(bullets, examples)
        toms.append({
            'TOM_NUM': 'TOM_01',
            'User_Journey': f'{root_scope} - Full flow',
            'TOM Description': f'Validate {root_scope} full flow from requirements catalog',
            'Order_Steps': order_steps,
            'Post_Verification': post_ver,
        })
    # --- Augmentation: add focused TOMs when explicitly supported by the PINK markdown ---
    # This mirrors the lightweight augment_toms.py behavior and avoids permutations.
    md_lower = md.lower()
    existing_titles = {t['User_Journey'] for t in toms}

    def add_if_supported(title: str, desc: str, steps: str, pv_lines: List[str]):
        if title in existing_titles:
            return
        # only add if text patterns are present in the markdown
        toms.append({
            'TOM_NUM': f'TOM_{len(toms)+1:02d}',
            'User_Journey': title,
            'TOM Description': desc,
            'Order_Steps': steps,
            'Post_Verification': '\n'.join(f"- {l}" for l in pv_lines),
        })

    # Search variants
    if re.search(r'\bsearch\b', md, re.IGNORECASE):
        # Search No Results
        add_if_supported(f"{root_scope} - Search No Results",
                         "Validate Search returns an empty state when nothing matches",
                         base_search_steps(root_scope, examples) + "\n6. Enter a term that yields no results and execute search.",
                         ["No results message is displayed for the search term.", "UI suggests alternatives or shows filters to broaden results.", "Clearing search returns default listing."])
        # Clear Search
        add_if_supported(f"{root_scope} - Clear Search",
                         "Validate clearing search restores default listing",
                         base_search_steps(root_scope, examples) + "\n5. Use the Clear control and observe listing.",
                         ["Search field cleared and default listing restored.", "No residual filters remain after clear action.", "Search input is empty."])
        # Search Persistence (only if navigation/return language present)
        if re.search(r'persist|retain|returns to the page|navigate away', md_lower):
            add_if_supported(f"{root_scope} - Search Persistence",
                             "Validate search input persists when navigating away and returning (if supported)",
                             base_search_steps(root_scope, examples) + "\n6. Navigate away from the listing and return.\n7. Verify search term persists if UI supports persistence.",
                             ["Search input retains entered value when returning to the page.", "Results reflect the persisted search term.", "Clearing search removes persisted term."])

    # Filter variants
    if re.search(r'filter by|filter options|brand filter', md, re.IGNORECASE):
        add_if_supported(f"{root_scope} - Filter Reset",
                         "Validate Reset/Clear filters returns unfiltered list",
                         base_sort_filter_steps(root_scope, examples) + "\n4. Press Reset/Clear Filters and observe listing.",
                         ["Filters are removed and default listing is shown.", "Filter UI shows no active selections.", "Item counts update to default totals."])
        if re.search(r'pagination|page|next|previous', md, re.IGNORECASE):
            add_if_supported(f"{root_scope} - Filter Persistence Across Pagination",
                             "Validate applied filters persist while paginating",
                             base_sort_filter_steps(root_scope, examples) + "\n4. Navigate pages and confirm filter remains active.",
                             ["Applied filter persists while navigating pages.", "Pagination controls update filtered subsets correctly.", "Clearing filter resets pagination to first page."])

    # Sort: specific sorts are already added elsewhere; add missing price sorts when mentioned
    if re.search(r'latest release', md, re.IGNORECASE) and f"{root_scope} - Sort By Latest Release" not in existing_titles:
        add_if_supported(f"{root_scope} - Sort By Latest Release", "Validate Sort By Latest Release", base_sort_filter_steps(root_scope, examples), ["List ordered by release date with newest first.", "Sort selection persists while on the page."])
    if re.search(r'price \(high\)|price high', md, re.IGNORECASE) and f"{root_scope} - Sort By Price High" not in existing_titles:
        add_if_supported(f"{root_scope} - Sort By Price High", "Validate Sort By Price High", base_sort_filter_steps(root_scope, examples), ["List ordered by price descending.", "Most expensive items appear first."])
    if re.search(r'price \(low\)|price low', md, re.IGNORECASE) and f"{root_scope} - Sort By Price Low" not in existing_titles:
        add_if_supported(f"{root_scope} - Sort By Price Low", "Validate Sort By Price Low", base_sort_filter_steps(root_scope, examples), ["List ordered by price ascending.", "Least expensive items appear first."])

    # Tabs persistence
    if re.search(r'tab persist|persist.*tab|tab.*persist', md_lower) and f"{root_scope} - Tab Persistence" not in existing_titles:
        add_if_supported(f"{root_scope} - Tab Persistence", "Validate tab persistence when returning to the listing", base_pagination_steps(root_scope, examples) + "\n7. Navigate away and return; check active tab.", ["Active tab is retained according to UI persistence rules.", "Listing state for the tab is preserved."])

    # Selection / Clear Selection
    if re.search(r'select(ed)? state|select\b', md, re.IGNORECASE):
        if f"{root_scope} - Device Selected State" not in existing_titles:
            add_if_supported(f"{root_scope} - Device Selected State", "Validate device card selection state", base_search_steps(root_scope, examples) + "\n6. Select a device and observe Selected state.", ["Device card shows Selected state.", "Selected count increments appropriately."])
        if f"{root_scope} - Clear Selection" not in existing_titles:
            add_if_supported(f"{root_scope} - Clear Selection", "Validate Clear Selection control", base_search_steps(root_scope, examples) + "\n6. Use Clear selection and verify UI resets.", ["Selections are cleared and UI returns to default state.", "Selection counts reset."])

    # Store stock / RTSA focused additions
    if re.search(r'check store stock|store stock', md, re.IGNORECASE) and f"{root_scope} - Check Store Stock" not in existing_titles:
        add_if_supported(f"{root_scope} - Check Store Stock", "Validate Check Store Stock action", base_stock_steps(root_scope, 'Check Store Stock', examples) + "\n5. Inspect store-level results.", ["Store stock results are displayed for location.", "If available, store selection gate operates correctly."])
    if re.search(r'RTSA|rtsa|stock check|technical error', md, re.IGNORECASE) and f"{root_scope} - RTSA Technical Error" not in existing_titles:
        add_if_supported(f"{root_scope} - RTSA Technical Error", "Validate RTSA technical error handling", base_rtsa_error_steps(root_scope, examples), ["RTSA technical error message shown on impacted item.", "User can continue with other items without blocked flow."])

    # Cart / Remove Service and Recalculate
    if re.search(r'remove service|remove all new services', md, re.IGNORECASE) and f"{root_scope} - Remove Service" not in existing_titles:
        add_if_supported(f"{root_scope} - Remove Service", "Validate removing a service from cart", f"1. Login...\n2. Add a new service to the cart in the {root_scope} flow.\n3. Remove that service and verify cart updates.", ["Service removed from cart and UI updates accordingly.", "Cart totals update after removal."])
    if re.search(r'calculate bundle|bundle and save|recalculate', md, re.IGNORECASE) and f"{root_scope} - Recalculate And Proceed" not in existing_titles:
        add_if_supported(f"{root_scope} - Recalculate And Proceed", "Validate recalculation and proceed actions", base_purchase_details_steps(root_scope, examples).replace('Purchase & Offer Details', 'Calculate Bundle & Save'), ["Calculation completes and results applied to cart.", "Cart remains editable after calculation."])

    # final return
    return toms


def write_csv(path: str, rows: List[Dict[str, str]]):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', newline='', encoding='utf-8') as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_HEADERS, extrasaction='ignore', quoting=csv.QUOTE_ALL)
        writer.writeheader()
        for r in rows:
            writer.writerow(r)


def expand_density_high(toms: List[Dict[str, str]]) -> List[Dict[str, str]]:
    """Expand an initial TOM list into more permutations to increase coverage.

    This creates variants over selection_mode, services_count, stock_state,
    same_as_coverage and eligibility to produce a larger test set.
    """
    out: List[Dict[str, str]] = []
    counter = 1
    for base in toms:
        # keep each original
        new_base = dict(base)
        new_base['TOM_NUM'] = f"TOM_{counter:04d}"
        out.append(new_base)
        counter += 1
        # Only expand genuine behavioral variants. Do NOT create plan/device/services permutations.
        lowered = (base.get('User_Journey','') + '\n' + base.get('Post_Verification','')).lower()
        # stock variants: only expand if the base mentions stock behavior
        if any(k in lowered for k in ['in stock', 'out of stock', 'low stock', 'back-order', 'stock state']):
            for stock in ['In stock','Low Stock','Out of Stock','Back-order']:
                v = dict(base)
                v['TOM_NUM'] = f"TOM_{counter:04d}"
                v['User_Journey'] = f"{base['User_Journey']} (stock={stock})"
                # append a concise stock line to Post_Verification when missing
                pv = v.get('Post_Verification','')
                if 'stock' not in pv.lower():
                    v['Post_Verification'] = pv + f"\n- Stock state: {stock}"
                out.append(v)
                counter += 1
        # eligibility variants: only expand if base mentions eligibility or bundle calculation
        if any(k in lowered for k in ['eligible', 'not eligible', 'not-eligible', 'eligibility']):
            for elig in ['eligible','not eligible']:
                v = dict(base)
                v['TOM_NUM'] = f"TOM_{counter:04d}"
                v['User_Journey'] = f"{base['User_Journey']} (eligibility={elig})"
                out.append(v)
                counter += 1
    return out


def dedupe_toms(toms: List[Dict[str, str]]) -> List[Dict[str, str]]:
    """Remove duplicate TOMs by canonicalizing non-behavioral variant suffixes.

    Enhancements over the simple dedupe:
    - Treat suffix variants like "(plan-first)", "(device-first)", "(services=1)"
      as non-behavioral and canonicalize them away so that e.g. "Search Device
      (plan-first)" becomes "Search Device" for dedupe purposes.
    - Preserve behavioral variants that change UI behaviour such as stock and
      eligibility by keeping them distinct.
    - Keep the first occurrence of a canonical group (prefer rows without
      small variant markers when present).
    """

    def canonicalize_journey_for_key(journey: str) -> Tuple[str, Dict[str, bool]]:
        flags = {
            'has_plan_device': False,
            'has_services': False,
            'has_stock': False,
            'has_eligibility': False,
        }
        j = journey or ''
        if re.search(r'\bplan-first\b|\bdevice-first\b', j, re.IGNORECASE):
            flags['has_plan_device'] = True
        if re.search(r'\bservices=\d+\b', j, re.IGNORECASE):
            flags['has_services'] = True
        if re.search(r'\bstock=|Stock state|In Stock|Out of Stock|Back-order|Low Stock', j, re.IGNORECASE):
            flags['has_stock'] = True
        if re.search(r'\beligibility=|eligible|not eligible', j, re.IGNORECASE):
            flags['has_eligibility'] = True

        # strip non-behavioral suffixes
        j2 = re.sub(r"\s*\((?:plan-first|device-first|services=\d+)\)\s*$", '', j, flags=re.IGNORECASE)
        j2 = re.sub(r"\s*-\s*\((?:plan-first|device-first|services=\d+)\)\s*$", '', j2, flags=re.IGNORECASE)
        return j2.strip(), flags

    def normalize_steps(steps: str) -> str:
        if not steps:
            return ''
        lines = []
        for ln in steps.splitlines():
            s = ln.strip()
            if re.search(r'Example values from source', s, re.IGNORECASE):
                continue
            s = re.sub(r'^\d+\.\s*', '', s)
            if s:
                lines.append(s)
        out = '\n'.join(lines)
        out = re.sub(r'\s+', ' ', out).strip()
        return out

    def normalize_post_ver(post: str) -> str:
        if not post:
            return ''
        lines = [re.sub(r'^[-\s]+', '', ln).strip() for ln in post.splitlines() if ln.strip()]
        out = '\n'.join(lines)
        out = re.sub(r'\s+', ' ', out).strip()
        return out

    groups = {}
    total = len(toms)
    for idx, t in enumerate(toms):
        journey = (t.get('User_Journey') or '').strip()
        canon_journey, flags = canonicalize_journey_for_key(journey)
        osteps = normalize_steps(t.get('Order_Steps') or '')
        key = (canon_journey.lower(), osteps)
        groups.setdefault(key, []).append((idx, t, flags))

    out: List[Dict[str, str]] = []
    duplicates_removed = 0
    for key, entries in groups.items():
        if len(entries) == 1:
            out.append(entries[0][1])
            continue
        # choose best candidate: prefer entries without plan/device/services markers
        best = None
        best_score = 999
        for pos, row, flags in entries:
            score = 0
            if flags.get('has_plan_device'):
                score += 1
            if flags.get('has_services'):
                score += 1
            # keep lower score (fewer non-behavioral variants)
            if score < best_score:
                best_score = score
                best = row
        out.append(best)
        duplicates_removed += (len(entries) - 1)

    # reassign TOM_NUM sequentially with reasonable padding
    width = 4 if len(out) >= 1000 else 3 if len(out) >= 100 else 2
    for i, r in enumerate(out, start=1):
        r['TOM_NUM'] = f"TOM_{i:0{width}d}"

    print(f'Canonicalization: input={total}, removed={duplicates_removed}, output={len(out)}, percent={round((duplicates_removed/total)*100,2) if total else 0.0}%')
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--requirements', required=True, help='Requirements markdown file (generated from Figma/HLD)')
    p.add_argument('--out', required=False, help='Output CSV file')
    p.add_argument('--figma', required=False, help='Optional Figma markdown to extract example values')
    p.add_argument('--hld-json', required=False, help='Optional HLD rule JSON output to enrich context')
    p.add_argument('--debug', required=False, help='Optional debug directory')
    p.add_argument('--density', required=False, choices=['low','medium','high'], default='medium', help='Expansion density for generated TOMs')
    p.add_argument('--canonicalize', action='store_true', help='Run canonicalization on an existing generated CSV (no regeneration)')
    p.add_argument('--in-csv', required=False, help='Input generated CSV to canonicalize (when --canonicalize set)')
    p.add_argument('--canonical-out', required=False, help='Output canonical CSV path (when --canonicalize set)')
    p.add_argument('--canonical-report', required=False, help='Optional JSON report path for canonicalization')
    args = p.parse_args()

    # Validate required args depending on mode
    if not args.canonicalize and not args.out:
        print('When not using --canonicalize, --out is required')
        return

    # If user requested canonicalization of an existing CSV, run that flow and exit.
    if args.canonicalize:
        if not args.in_csv or not os.path.exists(args.in_csv):
            print('When using --canonicalize you must provide --in-csv pointing to an existing generated CSV')
            return
        # read CSV
        rows = []
        with open(args.in_csv, 'r', encoding='utf-8') as fh:
            reader = csv.DictReader(fh)
            for r in reader:
                rows.append(dict(r))
        canonical = dedupe_toms(rows)
        out_path = args.canonical_out or 'Output/mobile_plp_canonical_scenarios.csv'
        write_csv(out_path, canonical)
        report = {
            'total_input_toms': len(rows),
            'unique_toms': len(canonical),
            'duplicates_removed': len(rows) - len(canonical),
        }
        if args.canonical_report:
            os.makedirs(os.path.dirname(args.canonical_report), exist_ok=True)
            with open(args.canonical_report, 'w', encoding='utf-8') as fh:
                json.dump(report, fh, indent=2)
        print(f"Canonical CSV written: {out_path}")
        print(json.dumps(report, indent=2))
        return

    toms = generate_toms_from_markdown(args.requirements, figma_path=args.figma, hld_json=args.hld_json)

    # optionally expand further when high density requested
    if args.density == 'high':
        toms = expand_density_high(toms)
    # dedupe to keep only unique TOMs (preserve first occurrence ordering)
    toms = dedupe_toms(toms)
    write_csv(args.out, toms)

    if args.debug:
        os.makedirs(args.debug, exist_ok=True)
        with open(os.path.join(args.debug, 'generated_toms.json'), 'w', encoding='utf-8') as fh:
            json.dump(toms, fh, indent=2, ensure_ascii=False)

    print(f'Wrote {len(toms)} TOMs to {args.out}')


if __name__ == '__main__':
    main()

