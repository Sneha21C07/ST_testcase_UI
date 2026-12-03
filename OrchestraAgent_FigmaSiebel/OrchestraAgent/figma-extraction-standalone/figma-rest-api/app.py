import json
import os
import re
import sys
from urllib.parse import parse_qs, urlparse

import requests
import time
import math
import threading
import concurrent.futures
import sqlite3
from typing import Optional
from dotenv import find_dotenv, load_dotenv
from flask import Flask, jsonify, request as flask_request
from flask_cors import CORS

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
_ROOT_ENV = os.path.join(_SCRIPT_DIR, "..", ".env")
_LEGACY_ENV = os.path.join(_SCRIPT_DIR, ".env")
DOTENV_PATH = (
    _ROOT_ENV if os.path.isfile(_ROOT_ENV)
    else _LEGACY_ENV if os.path.isfile(_LEGACY_ENV)
    else (find_dotenv() or _ROOT_ENV)
)
load_dotenv(dotenv_path=DOTENV_PATH)

FIGMA_BASE_URL = "https://api.figma.com"
FIGMA_API_TOKEN = os.getenv("FIGMA_API_TOKEN", "").strip()
PORT = int(os.getenv("FIGMA_PORT", os.getenv("PORT", "3001")))
FIGMA_NODE_DEPTH = int(os.getenv("FIGMA_NODE_DEPTH", "100"))
FIGMA_PARSE_MAX_DEPTH = int(os.getenv("FIGMA_PARSE_MAX_DEPTH", "100"))
FIGMA_MAX_CHILD_PREVIEW = int(os.getenv("FIGMA_MAX_CHILD_PREVIEW", "200"))

# Phase 1 configuration: batching + concurrency
FIGMA_MAX_BATCH_IDS = int(os.getenv("FIGMA_MAX_BATCH_IDS", "50"))
FIGMA_MAX_CONCURRENCY = int(os.getenv("FIGMA_MAX_CONCURRENCY", "4"))

# Runtime counters (thread-safe)
API_CALL_COUNT = 0
API_429_COUNT = 0
API_COUNTER_LOCK = threading.Lock()

# Cache configuration
FIGMA_CACHE_TTL = int(os.getenv("FIGMA_CACHE_TTL", "3600"))
FIGMA_CACHE_DB = os.path.join(_SCRIPT_DIR, "figma_cache.db")
CACHE_HIT_COUNT = 0
CACHE_MISS_COUNT = 0
CACHE_LOCK = threading.Lock()


def _init_cache_db() -> None:
    """Initialize the SQLite cache DB and tables."""
    con = sqlite3.connect(FIGMA_CACHE_DB)
    try:
        cur = con.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS node_cache (
                cache_key TEXT PRIMARY KEY,
                file_key TEXT,
                node_id TEXT,
                file_version TEXT,
                fetched_at INTEGER,
                ttl INTEGER,
                document TEXT
            )
            """
        )
        cur.execute("CREATE INDEX IF NOT EXISTS idx_node_cache_file ON node_cache(file_key, file_version)")
        con.commit()
    finally:
        con.close()


def _cache_key(file_key: str, node_id: str, file_version: Optional[str]) -> str:
    return f"{file_key}:{node_id}:{file_version or 'none'}"


def _get_cached_nodes(file_key: str, node_ids: list, file_version: Optional[str], ttl: int = FIGMA_CACHE_TTL) -> dict:
    """Return mapping node_id->document for cache hits considering TTL and file_version."""
    if not node_ids:
        return {}
    con = sqlite3.connect(FIGMA_CACHE_DB)
    try:
        cur = con.cursor()
        placeholders = ",".join(["?"] * len(node_ids))
        params = [file_key, file_version or None] + node_ids
        # Query by file_key and file_version and node_ids
        query = f"SELECT node_id, document, fetched_at, ttl FROM node_cache WHERE file_key=? AND file_version=? AND node_id IN ({placeholders})"
        cur.execute(query, params)
        rows = cur.fetchall()
        now = int(time.time())
        results: dict = {}
        for node_id, document_text, fetched_at, row_ttl in rows:
            effective_ttl = row_ttl if row_ttl is not None else ttl
            if fetched_at is None:
                continue
            if (fetched_at + effective_ttl) < now:
                # expired
                continue
            try:
                results[node_id] = json.loads(document_text)
            except Exception:
                continue
        return results
    finally:
        con.close()


def _set_cached_node(file_key: str, node_id: str, file_version: Optional[str], document: dict, ttl: int = FIGMA_CACHE_TTL) -> None:
    con = sqlite3.connect(FIGMA_CACHE_DB)
    try:
        cur = con.cursor()
        now = int(time.time())
        key = _cache_key(file_key, node_id, file_version)
        cur.execute(
            "REPLACE INTO node_cache (cache_key, file_key, node_id, file_version, fetched_at, ttl, document) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (key, file_key, node_id, file_version or None, now, ttl, json.dumps(document)),
        )
        con.commit()
    finally:
        con.close()


# Initialize cache DB on import
_init_cache_db()

app = Flask(__name__)
CORS(app)


@app.before_request
def _log_incoming_request():
    try:
        log_debug(f"INCOMING {flask_request.method} {flask_request.path} args={dict(flask_request.args)} remote={flask_request.remote_addr}")
    except Exception:
        pass


@app.get('/debug/echo')
def _debug_echo():
    # Simple diagnostic endpoint to echo request path, args and headers
    info = {
        'path': flask_request.path,
        'method': flask_request.method,
        'args': dict(flask_request.args),
        'headers': {k: v for k, v in flask_request.headers.items()},
        'remote': flask_request.remote_addr,
    }
    return jsonify(info), 200


@app.get('/figma/stats')
def figma_stats():
    """Return counts of COMPONENT, COMPONENT_SET and INSTANCE per page plus published counts.

    Query params: `url` (Figma file URL or file key). This fetches the full file via
    `/v1/files/{file_key}` with a large depth and walks every page's tree to count
    node types. Also fetches published components to show the published count.
    """
    url = flask_request.args.get('url') or flask_request.args.get('file')
    if not url:
        return jsonify({'error': 'missing url parameter'}), 400

    try:
        file_key = extract_file_key(url)
    except Exception as exc:
        return jsonify({'error': f'invalid url/file key: {exc}'}), 400

    try:
        # Request a deep file tree to enumerate all nodes. Use a large depth value
        # to attempt to retrieve the full tree in one request.
        payload = figma_request(f"/v1/files/{file_key}", {"depth": 100})
    except Exception as exc:
        return jsonify({'error': 'failed fetching file', 'details': str(exc)}), 502

    document = payload.get('document') or {}

    def walk(node, counts):
        t = node.get('type')
        if t == 'COMPONENT':
            counts['COMPONENT'] = counts.get('COMPONENT', 0) + 1
        elif t == 'COMPONENT_SET':
            counts['COMPONENT_SET'] = counts.get('COMPONENT_SET', 0) + 1
        elif t == 'INSTANCE':
            counts['INSTANCE'] = counts.get('INSTANCE', 0) + 1
        for c in (node.get('children') or []):
            walk(c, counts)

    pages = document.get('children') or []
    per_page = []
    totals = {'COMPONENT': 0, 'COMPONENT_SET': 0, 'INSTANCE': 0}
    for p in pages:
        page_counts = {}
        walk(p, page_counts)
        per_page.append({'id': p.get('id'), 'name': p.get('name'), 'counts': page_counts})
        for k in totals.keys():
            totals[k] += page_counts.get(k, 0)

    # Published components via components endpoint (published only)
    pub_count = 0
    try:
        comp_payload = figma_request(f"/v1/files/{file_key}/components")
        pub_components = (comp_payload.get('meta') or {}).get('components') or []
        pub_count = len(pub_components)
    except Exception:
        pub_count = None

    # local (in-file) components mapping
    local_components = payload.get('components') or {}
    local_count = len(local_components)

    # Report known limits from configuration that can affect counts
    limits = {
        'FIGMA_NODE_DEPTH': FIGMA_NODE_DEPTH,
        'FIGMA_PARSE_MAX_DEPTH': FIGMA_PARSE_MAX_DEPTH,
        'FIGMA_MAX_BATCH_IDS': FIGMA_MAX_BATCH_IDS,
        'local_components_preview_limit': 50,  # code slices localComponents to 50 in reports
    }

    result = {
        'file': {
            'key': file_key,
            'name': payload.get('name'),
            'version': payload.get('version'),
        },
        'perPage': per_page,
        'totals': totals,
        'publishedComponentCount': pub_count,
        'localComponentCount': local_count,
        'limits': limits,
    }

    return jsonify(result), 200


@app.get('/figma/fetch_all_and_save')
def figma_fetch_all_and_save():
    """Fetch all node documents for a file (walk full document tree), save to disk, and return diagnostics.

    Query param: `url` (file key or full URL).
    """
    url = flask_request.args.get('url') or flask_request.args.get('file')
    if not url:
        return jsonify({'error': 'missing url parameter'}), 400

    try:
        file_key = extract_file_key(url)
    except Exception as exc:
        return jsonify({'error': f'invalid url/file key: {exc}'}), 400

    try:
        file_payload = figma_request(f"/v1/files/{file_key}", {"depth": 100})
    except Exception as exc:
        return jsonify({'error': 'failed fetching file', 'details': str(exc)}), 502

    document = file_payload.get('document') or {}

    # collect all node ids by walking pages
    def collect(node, out):
        nid = node.get('id')
        if nid:
            out.add(nid)
        for c in (node.get('children') or []):
            collect(c, out)

    pages = document.get('children') or []
    node_ids = set()
    for p in pages:
        collect(p, node_ids)

    node_list = sorted(node_ids)
    requested = len(node_list)

    # fetch nodes in batches using existing helper
    try:
        nodes_map = fetch_nodes_in_batches(file_key, node_list, file_version=file_payload.get('version'))
    except Exception as exc:
        return jsonify({'error': 'failed fetching nodes in batches', 'details': str(exc)}), 502

    received = len(nodes_map)
    missing = [nid for nid in node_list if nid not in nodes_map]

    # Save nodes_map to figma_outputs/all_nodes.json
    out_dir = os.path.join(_SCRIPT_DIR, '..', 'figma_outputs')
    try:
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, 'all_nodes.json')
        with open(out_path, 'w', encoding='utf-8') as f:
            json.dump(nodes_map, f, indent=2)
    except Exception as exc:
        return jsonify({'error': 'failed writing nodes file', 'details': str(exc)}), 500

    summary = {
        'fileKey': file_key,
        'requestedNodeCount': requested,
        'receivedNodeCount': received,
        'missingNodeCount': len(missing),
        'missingNodeSample': missing[:20],
        'apiCalls': API_CALL_COUNT,
        'api429s': API_429_COUNT,
    }

    return jsonify({'saved': out_path, 'summary': summary}), 200


@app.get('/figma/stats/save')
def figma_stats_save():
    """Compute stats (same as /figma/stats) and save to figma_outputs/stats.json on disk."""
    url = flask_request.args.get('url') or flask_request.args.get('file')
    if not url:
        return jsonify({'error': 'missing url parameter'}), 400
    try:
        file_key = extract_file_key(url)
    except Exception as exc:
        return jsonify({'error': f'invalid url/file key: {exc}'}), 400

    try:
        payload = figma_request(f"/v1/files/{file_key}", {"depth": 100})
    except Exception as exc:
        return jsonify({'error': 'failed fetching file', 'details': str(exc)}), 502

    document = payload.get('document') or {}

    def walk(node, counts):
        t = node.get('type')
        if t == 'COMPONENT':
            counts['COMPONENT'] = counts.get('COMPONENT', 0) + 1
        elif t == 'COMPONENT_SET':
            counts['COMPONENT_SET'] = counts.get('COMPONENT_SET', 0) + 1
        elif t == 'INSTANCE':
            counts['INSTANCE'] = counts.get('INSTANCE', 0) + 1
        for c in (node.get('children') or []):
            walk(c, counts)

    pages = document.get('children') or []
    per_page = []
    totals = {'COMPONENT': 0, 'COMPONENT_SET': 0, 'INSTANCE': 0}
    for p in pages:
        page_counts = {}
        walk(p, page_counts)
        per_page.append({'id': p.get('id'), 'name': p.get('name'), 'counts': page_counts})
        for k in totals.keys():
            totals[k] += page_counts.get(k, 0)

    pub_count = 0
    try:
        comp_payload = figma_request(f"/v1/files/{file_key}/components")
        pub_components = (comp_payload.get('meta') or {}).get('components') or []
        pub_count = len(pub_components)
    except Exception:
        pub_count = None

    local_components = payload.get('components') or {}
    local_count = len(local_components)

    result = {
        'file': {'key': file_key, 'name': payload.get('name'), 'version': payload.get('version')},
        'perPage': per_page,
        'totals': totals,
        'publishedComponentCount': pub_count,
        'localComponentCount': local_count,
    }

    # Save to figma_outputs/stats.json
    out_dir = os.path.join(_SCRIPT_DIR, '..', 'figma_outputs')
    try:
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, 'stats.json')
        with open(out_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2)
    except Exception as exc:
        return jsonify({'error': 'failed writing stats file', 'details': str(exc)}), 500

    return jsonify({'saved': out_path, 'summary': {'totals': totals, 'publishedComponentCount': pub_count, 'localComponentCount': local_count}}), 200
def log_debug(message: str) -> None:
    try:
        print(message, file=sys.stderr)
    except (OSError, ValueError):
        pass


def has_config() -> bool:
    return bool(FIGMA_API_TOKEN)


def figma_auth_header() -> dict:
    return {
        "X-Figma-Token": FIGMA_API_TOKEN,
        "Accept": "application/json",
        "User-Agent": "figma-rest-api/1.0",
    }


class FigmaApiError(Exception):
    def __init__(self, status: int, message: str, details: dict | None = None):
        super().__init__(message)
        self.status = status
        self.details = details or {}


def extract_rate_limit_details(response: requests.Response) -> dict:
    details: dict = {}

    retry_after = response.headers.get("Retry-After")
    if retry_after:
        details["retryAfter"] = retry_after

    plan_tier = response.headers.get("X-Figma-Plan-Tier")
    if plan_tier:
        details["planTier"] = plan_tier

    rate_limit_type = response.headers.get("X-Figma-Rate-Limit-Type")
    if rate_limit_type:
        details["rateLimitType"] = rate_limit_type

    upgrade_link = response.headers.get("X-Figma-Upgrade-Link")
    if upgrade_link:
        details["upgradeLink"] = upgrade_link

    return details


def figma_request(path: str, query_params: dict | None = None) -> dict:
    query_params = query_params or {}
    url = f"{FIGMA_BASE_URL}{path}"
    global API_CALL_COUNT, API_429_COUNT
    filtered_params = {
        key: value
        for key, value in query_params.items()
        if value is not None and value != ""
    }

    # Retry/backoff policy
    max_retries = int(os.getenv("FIGMA_MAX_RETRIES", "4"))
    base_delay = float(os.getenv("FIGMA_BASE_DELAY", "1"))
    attempt = 0
    last_exception = None

    while attempt < max_retries:
        attempt += 1
        with API_COUNTER_LOCK:
            global API_CALL_COUNT
            API_CALL_COUNT += 1
        try:
            log_debug(f"FIGMA REQUEST -> {url} params={filtered_params} attempt={attempt}")
            response = requests.get(
                url,
                params=filtered_params,
                headers=figma_auth_header(),
                timeout=60,
            )
        except requests.RequestException as exc:
            last_exception = exc
            delay = base_delay * (2 ** (attempt - 1))
            log_debug(f"Network error on attempt {attempt}: {exc}; sleeping {delay}s before retry")
            time.sleep(delay)
            continue

        try:
            payload = response.json()
        except ValueError:
            payload = {}

        if response.ok:
            return payload

        # Not OK: examine status
        details = payload.copy() if isinstance(payload, dict) else {}
        details.update(extract_rate_limit_details(response))

        if response.status_code == 429:
            # Rate limited — honor Retry-After when present
            with API_COUNTER_LOCK:
                global API_429_COUNT
                API_429_COUNT += 1
            retry_after = details.get("retryAfter")
            if retry_after:
                try:
                    delay = float(retry_after)
                except Exception:
                    delay = base_delay * (2 ** (attempt - 1))
            else:
                delay = base_delay * (2 ** (attempt - 1))
            log_debug(f"Received 429 on attempt {attempt}; retry-after={retry_after}; sleeping {delay}s")
            time.sleep(delay)
            continue

        # Other HTTP error: capture message and don't retry on 4xx (except maybe 500s)
        message = payload.get("err") or payload.get("message") or "Figma request failed"
        if response.status_code >= 500 and attempt < max_retries:
            delay = base_delay * (2 ** (attempt - 1))
            log_debug(f"Server error {response.status_code} on attempt {attempt}; sleeping {delay}s before retry")
            time.sleep(delay)
            continue

        # Client error or exhausted retries
        rate_limit_parts = []
        if details.get("retryAfter"):
            rate_limit_parts.append(f"retry after {details['retryAfter']}")
        if details.get("planTier"):
            rate_limit_parts.append(f"plan tier {details['planTier']}")
        if details.get("rateLimitType"):
            rate_limit_parts.append(f"rate limit type {details['rateLimitType']}")
        if details.get("upgradeLink"):
            rate_limit_parts.append(f"upgrade link {details['upgradeLink']}")
        if rate_limit_parts:
            message = f"{message} ({'; '.join(rate_limit_parts)})"
        raise FigmaApiError(status=response.status_code, message=message, details=details)

    # If we get here, retries exhausted
    if last_exception:
        raise requests.RequestException(f"Figma request failed after {max_retries} attempts: {last_exception}")
    raise FigmaApiError(status=0, message=f"Figma request failed after {max_retries} attempts", details={})


def extract_url_info(url_or_key: str) -> tuple[str, str | None]:
    """Return (file_key, node_id) from a Figma URL or raw file key."""
    value = (url_or_key or "").strip()
    if not value:
        raise ValueError("No file key or URL provided.")

    parsed = urlparse(value)
    if parsed.scheme in ("http", "https") and parsed.netloc:
        match = re.search(r"/(?:file|design|proto)/([A-Za-z0-9]+)", parsed.path)
        if not match:
            raise ValueError(
                "Could not extract a Figma file key from URL. Expected /file/{key} or /design/{key}."
            )
        file_key = match.group(1)

        query = parse_qs(parsed.query)
        # node-id may appear in the query or in the URL fragment (#node-id=...)
        node_id = query.get("node-id", [None])[0]
        if not node_id and parsed.fragment:
            frag_qs = parse_qs(parsed.fragment)
            node_id = frag_qs.get("node-id", [None])[0]
        if node_id:
            node_id = _normalize_node_ids(node_id)
        return file_key, node_id

    if re.fullmatch(r"[A-Za-z0-9]+", value):
        return value, None

    raise ValueError("Input does not look like a valid Figma URL or file key.")


def extract_file_key(url_or_key: str) -> str:
    file_key, _ = extract_url_info(url_or_key)
    return file_key


def _normalize_node_ids(node_id_value: str | None) -> str | None:
    """Normalize node-id values to use colon separators and support lists.

    Examples:
      '7999-6641' -> '7999:6641'
      '7999:6641,7992-29370' -> '7999:6641,7992:29370'
    """
    if not node_id_value:
        return None
    raw = str(node_id_value).strip()
    if not raw:
        return None

    # Split on commas or semicolons to support multiple ids
    parts = re.split(r"[;,]", raw)
    normalized_parts = []
    for p in parts:
        p = p.strip()
        if not p:
            continue
        # Replace first dash between digits with colon, and any remaining dash between digits
        # e.g. '7999-6641' -> '7999:6641'
        p = re.sub(r"(?<=\d)-(?=\d)", ":", p)
        normalized_parts.append(p)

    return ",".join(normalized_parts)



def _rgba_to_hex(color: dict | None, include_alpha: bool = False) -> str | None:
    if not color:
        return None
    r = int(round((color.get("r", 0) or 0) * 255))
    g = int(round((color.get("g", 0) or 0) * 255))
    b = int(round((color.get("b", 0) or 0) * 255))
    a = color.get("a", 1)
    if include_alpha and a is not None and a < 1:
        alpha = int(round(a * 255))
        return f"#{r:02X}{g:02X}{b:02X}{alpha:02X}"
    return f"#{r:02X}{g:02X}{b:02X}"


def _parse_fills(fills: list[dict]) -> list[dict]:
    result = []
    for fill in fills:
        if fill.get("visible", True) is False:
            continue
        ftype = fill.get("type")
        entry = {"type": ftype}
        if ftype == "SOLID":
            color = _rgba_to_hex(fill.get("color"), include_alpha=True)
            if color:
                entry["color"] = color
        elif ftype in ("GRADIENT_LINEAR", "GRADIENT_RADIAL", "GRADIENT_ANGULAR", "GRADIENT_DIAMOND"):
            stops = []
            for stop in fill.get("gradientStops") or []:
                stops.append(
                    {
                        "position": stop.get("position"),
                        "color": _rgba_to_hex(stop.get("color"), include_alpha=True),
                    }
                )
            entry["stops"] = stops
        elif ftype == "IMAGE":
            entry["scaleMode"] = fill.get("scaleMode")
        result.append(entry)
    return result


def _parse_strokes(strokes: list[dict], stroke_weight: float | None) -> dict | None:
    if not strokes:
        return None
    parsed = _parse_fills(strokes)
    if not parsed:
        return None
    return {
        "weight": stroke_weight,
        "strokes": parsed,
    }


def _parse_effects(effects: list[dict]) -> list[dict]:
    result = []
    for fx in effects:
        if fx.get("visible", True) is False:
            continue
        item = {
            "type": fx.get("type"),
        }
        color = _rgba_to_hex(fx.get("color"), include_alpha=True)
        if color:
            item["color"] = color
        if fx.get("radius") is not None:
            item["radius"] = fx.get("radius")
        if fx.get("spread") is not None:
            item["spread"] = fx.get("spread")
        offset = fx.get("offset") or {}
        if offset:
            item["offset"] = {
                "x": offset.get("x", 0),
                "y": offset.get("y", 0),
            }
        result.append(item)
    return result


def _parse_text_style(style: dict) -> dict:
    return {
        "fontFamily": style.get("fontFamily"),
        "fontPostScriptName": style.get("fontPostScriptName"),
        "fontWeight": style.get("fontWeight"),
        "fontSize": style.get("fontSize"),
        "lineHeightPx": style.get("lineHeightPx"),
        "lineHeightPercent": style.get("lineHeightPercent"),
        "letterSpacing": style.get("letterSpacing"),
        "textAlignHorizontal": style.get("textAlignHorizontal"),
        "textAlignVertical": style.get("textAlignVertical"),
        "textCase": style.get("textCase"),
        "textDecoration": style.get("textDecoration"),
    }


def _parse_node(node: dict, depth: int = 0, max_depth: int = 2) -> dict:
    node_type = node.get("type")
    absolute = node.get("absoluteBoundingBox") or node.get("absoluteRenderBounds") or {}
    size = {
        "width": absolute.get("width"),
        "height": absolute.get("height"),
    }

    result: dict = {
        "id": node.get("id"),
        "name": node.get("name"),
        "type": node_type,
        "visible": node.get("visible", True),
        "size": size,
    }

    if absolute.get("x") is not None and absolute.get("y") is not None:
        result["position"] = {"x": absolute.get("x"), "y": absolute.get("y")}

    fills = _parse_fills(node.get("fills") or [])
    if fills:
        result["fills"] = fills

    strokes = _parse_strokes(node.get("strokes") or [], node.get("strokeWeight"))
    if strokes:
        result["stroke"] = strokes

    effects = _parse_effects(node.get("effects") or [])
    if effects:
        result["effects"] = effects

    if node.get("cornerRadius") is not None:
        result["cornerRadius"] = node["cornerRadius"]
    elif node.get("rectangleCornerRadii"):
        result["cornerRadii"] = node["rectangleCornerRadii"]

    if node.get("opacity") is not None and node["opacity"] < 1:
        result["opacity"] = f"{round(node['opacity'] * 100)}%"

    if node.get("layoutMode"):
        result["autoLayout"] = {
            "direction": node.get("layoutMode"),
            "gap": node.get("itemSpacing", 0),
            "padding": {
                "top": node.get("paddingTop", 0),
                "right": node.get("paddingRight", 0),
                "bottom": node.get("paddingBottom", 0),
                "left": node.get("paddingLeft", 0),
            },
            "primaryAxisAlign": node.get("primaryAxisAlignItems"),
            "counterAxisAlign": node.get("counterAxisAlignItems"),
            "wrap": node.get("layoutWrap"),
        }

    constraints = node.get("constraints") or {}
    if constraints:
        result["constraints"] = {
            "horizontal": constraints.get("horizontal"),
            "vertical": constraints.get("vertical"),
        }

    if node_type == "TEXT":
        result["text"] = node.get("characters", "")
        style = node.get("style") or {}
        if style:
            result["typography"] = _parse_text_style(style)
        fills_text = _parse_fills(node.get("fills") or [])
        if fills_text:
            result["textColor"] = fills_text[0].get("color")

    if node_type == "COMPONENT":
        result["description"] = node.get("description", "")
    if node_type == "INSTANCE":
        result["componentId"] = node.get("componentId")
        result["componentProperties"] = node.get("componentProperties") or {}

    bg = node.get("backgroundColor")
    if bg and node_type in ("FRAME", "COMPONENT", "SECTION", "PAGE"):
        result["backgroundColor"] = _rgba_to_hex(bg)

    children = node.get("children") or []
    if children:
        result["childCount"] = len(children)
        if depth < max_depth:
            result["children"] = [_parse_node(c, depth + 1, max_depth) for c in children]
        else:
            # Provide a preview of children rather than full recursion to limit payload size.
            preview_limit = FIGMA_MAX_CHILD_PREVIEW if "FIGMA_MAX_CHILD_PREVIEW" in globals() else 30
            result["children"] = [
                {"id": c.get("id"), "name": c.get("name"), "type": c.get("type")}
                for c in children[:preview_limit]
            ]

    return result


def _chunked_list(items: list, size: int) -> list:
    if not items:
        return []
    return [items[i:i + size] for i in range(0, len(items), size)]


def fetch_nodes_in_batches(file_key: str, ids: list[str], batch_size: int = None, concurrency: int = None, file_version: Optional[str] = None) -> dict:
    """Fetch multiple node ids from /v1/files/{file_key}/nodes in batches with controlled concurrency.

    Returns mapping node_id -> document (or raw node dict) for nodes that were returned.
    """
    batch_size = batch_size or FIGMA_MAX_BATCH_IDS
    concurrency = concurrency or FIGMA_MAX_CONCURRENCY
    ids = [i for i in ids if i]
    if not ids:
        return {}

    # Check cache for existing node documents (by file_version)
    with CACHE_LOCK:
        cached = _get_cached_nodes(file_key, ids, file_version)
        global CACHE_HIT_COUNT, CACHE_MISS_COUNT
        hits = list(cached.keys())
        misses = [i for i in ids if i not in cached]
        CACHE_HIT_COUNT += len(hits)
        CACHE_MISS_COUNT += len(misses)
    log_debug(f"cache hits={len(hits)} misses={len(misses)} for file={file_key}")

    nodes_map: dict = dict(cached)
    if not misses:
        log_debug(f"All requested nodes satisfied from cache for file={file_key}")
        with API_COUNTER_LOCK:
            log_debug(f"api_calls={API_CALL_COUNT} api_429s={API_429_COUNT} cache_hits={CACHE_HIT_COUNT} cache_misses={CACHE_MISS_COUNT}")
        return nodes_map

    chunks = _chunked_list(misses, batch_size)
    log_debug(f"fetch_nodes_in_batches: file={file_key} total_ids={len(ids)} to_fetch={len(misses)} batches={len(chunks)} batch_size={batch_size} concurrency={concurrency}")

    def _fetch_chunk(chunk_ids: list) -> dict:
        params = {"ids": ",".join(chunk_ids), "depth": FIGMA_NODE_DEPTH}
        try:
            payload = figma_request(f"/v1/files/{file_key}/nodes", params)
            node_entries = (payload.get("nodes") or {})
            local_map: dict = {}
            for nid, entry in node_entries.items():
                if isinstance(entry, dict) and entry.get("document"):
                    local_map[nid] = entry.get("document")
            log_debug(f"fetched chunk size={len(chunk_ids)} returned={len(local_map)}")
            return local_map
        except Exception as exc:
            log_debug(f"Error fetching chunk ids={chunk_ids[:3]}...: {exc}")
            return {}

    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as exe:
        futures = [exe.submit(_fetch_chunk, chunk) for chunk in chunks]
        for fut in concurrent.futures.as_completed(futures):
            try:
                part = fut.result()
                # persist fetched parts into cache and merge
                for nid, doc in part.items():
                    nodes_map[nid] = doc
                    try:
                        _set_cached_node(file_key, nid, file_version, doc)
                    except Exception as exc:
                        log_debug(f"Failed to write cache for {nid}: {exc}")
            except Exception as exc:
                log_debug(f"Chunk task failed: {exc}")
    with API_COUNTER_LOCK:
        log_debug(f"fetch_nodes_in_batches completed: collected={len(nodes_map)} api_calls={API_CALL_COUNT} api_429s={API_429_COUNT} cache_hits={CACHE_HIT_COUNT} cache_misses={CACHE_MISS_COUNT}")
    return nodes_map


def _fetch_node_subtree(file_key: str, node_id: str, file_version: Optional[str] = None) -> dict | None:
    """Fetch a single node document and, if some children are only previews,
    fetch those children individually and merge. Cache each fetched node.
    """
    if not node_id:
        return None

    # Check cache first
    try:
        with CACHE_LOCK:
            cached = _get_cached_nodes(file_key, [node_id], file_version)
        if node_id in cached:
            return cached[node_id]
    except Exception:
        pass

    # Fetch the node document
    payload = figma_request(f"/v1/files/{file_key}/nodes", {"ids": node_id, "depth": FIGMA_NODE_DEPTH})
    nodes = payload.get("nodes") or {}
    entry = nodes.get(node_id)
    if not entry or not isinstance(entry, dict):
        # fallback: pick first available
        for v in nodes.values():
            if isinstance(v, dict) and v.get("document"):
                entry = v
                break
    if not entry:
        return None

    doc = entry.get("document")
    if not doc:
        return None

    # Cache the root doc
    try:
        _set_cached_node(file_key, node_id, file_version, doc)
    except Exception:
        pass

    # If any child looks like a shallow preview (has childCount but no children details), fetch it
    queue = []
    children = doc.get("children") or []
    for c in children:
        if c.get("childCount", 0) and not c.get("children"):
            cid = c.get("id")
            if cid:
                queue.append(cid)

    # Fetch missing children individually and attach
    while queue:
        cid = queue.pop(0)
        try:
            # Check cache
            with CACHE_LOCK:
                cached = _get_cached_nodes(file_key, [cid], file_version)
            if cid in cached:
                child_doc = cached[cid]
            else:
                p = figma_request(f"/v1/files/{file_key}/nodes", {"ids": cid, "depth": 1})
                node_entry = (p.get("nodes") or {}).get(cid)
                child_doc = node_entry.get("document") if node_entry else None
                if child_doc:
                    try:
                        _set_cached_node(file_key, cid, file_version, child_doc)
                    except Exception:
                        pass
            # Find parent reference in doc and replace preview with full child doc
            if child_doc:
                def replace_child(nodes_list: list):
                    for idx, item in enumerate(nodes_list):
                        if item.get("id") == cid:
                            nodes_list[idx] = child_doc
                            # enqueue deeper children if needed
                            for gc in (child_doc.get("children") or []):
                                if gc.get("childCount", 0) and not gc.get("children"):
                                    qid = gc.get("id")
                                    if qid and qid not in queue:
                                        queue.append(qid)
                            return True
                        # descend
                        if item.get("children"):
                            if replace_child(item.get("children")):
                                return True
                    return False

                replace_child([doc])
        except FigmaApiError as exc:
            log_debug(f"Failed fetching child {cid}: {exc}")
            continue

    return doc


def _build_compact_design_spec(root_doc: dict) -> dict:
    """Walk the subtree and extract a compact spec containing components, instances,
    layout, spacing, text styles, colors, and image/icon node ids.
    """
    nodes_out = []
    components = []
    instances = []
    images = []

    def walk(n):
        nid = n.get("id")
        t = n.get("type")
        parsed = {
            "id": nid,
            "name": n.get("name"),
            "type": t,
        }
        # layout / auto-layout
        if n.get("layoutMode"):
            parsed["autoLayout"] = {
                "direction": n.get("layoutMode"),
                "gap": n.get("itemSpacing", 0),
                "padding": {
                    "top": n.get("paddingTop", 0),
                    "right": n.get("paddingRight", 0),
                    "bottom": n.get("paddingBottom", 0),
                    "left": n.get("paddingLeft", 0),
                },
            }

        # size/position
        ab = n.get("absoluteBoundingBox") or n.get("absoluteRenderBounds") or {}
        if ab:
            parsed["size"] = {"width": ab.get("width"), "height": ab.get("height")}
            parsed["position"] = {"x": ab.get("x"), "y": ab.get("y")}

        # fills/colors
        fills = n.get("fills") or []
        if fills:
            parsed["fills"] = _parse_fills(fills)

        # text
        if t == "TEXT":
            parsed["text"] = n.get("characters")
            parsed["typography"] = _parse_text_style(n.get("style") or {})

        # component/instance
        if t == "COMPONENT":
            components.append({"id": nid, "name": n.get("name"), "description": n.get("description")})
        if t == "INSTANCE":
            instances.append({"id": nid, "componentId": n.get("componentId"), "properties": n.get("componentProperties") or {}})

        # images / vectors
        if t in ("VECTOR", "IMAGE") or (n.get("type") == "FRAME" and n.get("backgroundImageHash")):
            images.append(nid)

        nodes_out.append(parsed)
        for c in (n.get("children") or []):
            walk(c)

    walk(root_doc)

    spec = {
        "rootId": root_doc.get("id"),
        "name": root_doc.get("name"),
        "components": components,
        "instances": instances,
        "images": images,
        "nodes": nodes_out,
    }
    return spec


def _generate_code_from_spec(spec: dict) -> dict:
    """Generate simple React-like component code from the compact spec.
    Returns a small mapping of filenames to code content.
    """
    comp_lines = ["// Generated components\n"]
    for c in spec.get("components", []):
        name = re.sub(r"[^0-9a-zA-Z_]+", "_", c.get("name") or f"comp_{c.get('id')}")
        comp_lines.append(f"export function {name}() {{")
        comp_lines.append(f"  return (<div>{c.get('name') or name}</div>);")
        comp_lines.append("}\n")

    usage_lines = ["// Generated usage for instances\n", "import { } from './components';\n\n"]
    for inst in spec.get("instances", []):
        usage_lines.append(f"// Instance of {inst.get('componentId')} id={inst.get('id')}")

    return {"components.js": "\n".join(comp_lines), "usage.js": "\n".join(usage_lines)}



def _build_figma_report(file_key: str, node_id: str | None = None) -> dict:
    # Avoid fetching the whole file. Build a minimal report and, if a focused node
    # is requested, fetch only that node and its subtree.
    local_components = {}
    local_styles = {}

    report: dict = {
        "file": {"key": file_key},
        "pages": [],
        "pageCount": 0,
        "summary": {"localComponentCount": 0, "localStyleCount": 0},
    }

    if node_id:
        report["focusedNodeId"] = node_id
        try:
            root_doc = _fetch_node_subtree(file_key, node_id, file_version=None)
            if root_doc:
                # parse into compact spec
                spec = _build_compact_design_spec(root_doc)
                report["focusedNode"] = spec
                # generate code artifacts
                generated = _generate_code_from_spec(spec)
                report["generatedCode"] = generated

                # Persist spec and generated code to figma_outputs
                try:
                    out_dir = os.path.join(_SCRIPT_DIR, '..', 'figma_outputs')
                    os.makedirs(out_dir, exist_ok=True)
                    safe_node = node_id.replace(':', '_') if node_id else 'root'
                    spec_name = f"{file_key}_{safe_node}_spec.json"
                    spec_path = os.path.join(out_dir, spec_name)
                    with open(spec_path, 'w', encoding='utf-8') as f:
                        json.dump(spec, f, indent=2)

                    saved_files = {'spec': os.path.relpath(spec_path, _SCRIPT_DIR)}
                    # Write generated code files
                    for fname, content in (generated or {}).items():
                        save_name = f"{file_key}_{safe_node}_{fname}"
                        save_path = os.path.join(out_dir, save_name)
                        with open(save_path, 'w', encoding='utf-8') as gf:
                            gf.write(content)
                        saved_files[fname] = os.path.relpath(save_path, _SCRIPT_DIR)

                    report['savedFiles'] = saved_files
                except Exception as exc:
                    log_debug(f"Failed saving generated outputs: {exc}")
        except FigmaApiError as exc:
            report["focusedNodeError"] = str(exc)

    try:
        comp_payload = figma_request(f"/v1/files/{file_key}/components")
        pub_components = (comp_payload.get("meta") or {}).get("components") or []
        report["publishedComponents"] = [
            {
                "key": c.get("key"),
                "nodeId": c.get("node_id"),
                "name": c.get("name"),
                "description": c.get("description") or "",
                "containingFrame": (c.get("containing_frame") or {}).get("name"),
                "containingPage": (c.get("containing_frame") or {}).get("pageName"),
            }
            for c in pub_components
        ]
        report["summary"]["publishedComponentCount"] = len(pub_components)
        # Fetch published component node documents in batches to allow deeper inspection without
        # issuing per-node requests. This populates `publishedComponentNodes` with a mapping
        # of nodeId -> document (raw node payload document portion).
        try:
            component_node_ids = [c.get("node_id") for c in pub_components if c.get("node_id")]
            if component_node_ids:
                nodes_map = fetch_nodes_in_batches(file_key, component_node_ids, file_version=None)
                report["publishedComponentNodes"] = nodes_map
                report["summary"]["publishedComponentNodeCount"] = len(nodes_map)
            else:
                report["publishedComponentNodes"] = {}
                report["summary"]["publishedComponentNodeCount"] = 0
        except Exception as exc:
            log_debug(f"Error fetching published component nodes: {exc}")
            report["publishedComponentNodes"] = {}
            report["summary"]["publishedComponentNodeCount"] = 0
    except FigmaApiError:
        report["publishedComponents"] = []

    try:
        style_payload = figma_request(f"/v1/files/{file_key}/styles")
        pub_styles = (style_payload.get("meta") or {}).get("styles") or []
        colors, typography, effect_styles, grids = [], [], [], []
        for s in pub_styles:
            entry = {
                "key": s.get("key"),
                "nodeId": s.get("node_id"),
                "name": s.get("name"),
                "description": s.get("description") or "",
            }
            stype = s.get("style_type", "")
            if stype == "FILL":
                colors.append(entry)
            elif stype == "TEXT":
                typography.append(entry)
            elif stype == "EFFECT":
                effect_styles.append(entry)
            elif stype == "GRID":
                grids.append(entry)
        report["publishedStyles"] = {
            "colors": colors,
            "typography": typography,
            "effects": effect_styles,
            "grids": grids,
        }
        report["summary"]["publishedStyleCount"] = len(pub_styles)
    except FigmaApiError:
        report["publishedStyles"] = {}

    if local_components:
        report["localComponents"] = [
            {
                "nodeId": node_id_key,
                "key": v.get("key"),
                "name": v.get("name"),
                "description": v.get("description") or "",
            }
            for node_id_key, v in list(local_components.items())
        ]

    if local_styles:
        report["localStyles"] = [
            {
                "nodeId": node_id_key,
                "key": v.get("key"),
                "name": v.get("name"),
                "styleType": v.get("styleType"),
            }
            for node_id_key, v in list(local_styles.items())[:50]
        ]

    return report


def check_figma_status() -> dict:
    if not has_config():
        return {
            "configured": False,
            "reachable": False,
            "status": "missing_config",
            "message": "Figma API token not set. Copy .env.example to .env and set FIGMA_API_TOKEN.",
        }

    try:
        user = figma_request("/v1/me")
        return {
            "configured": True,
            "reachable": True,
            "status": "ok",
            "message": f"Connected to Figma as {user.get('email') or user.get('handle') or 'unknown'}.",
            "user": {
                "id": user.get("id"),
                "handle": user.get("handle"),
                "email": user.get("email"),
                "imgUrl": user.get("img_url"),
            },
        }
    except FigmaApiError as exc:
        return {
            "configured": True,
            "reachable": False,
            "status": "auth_failed",
            "message": str(exc),
            "details": exc.details,
        }
    except requests.RequestException as exc:
        return {
            "configured": True,
            "reachable": False,
            "status": "network_error",
            "message": str(exc),
        }


def _missing_config_response() -> tuple:
    return (
        jsonify(
            {
                "error": "Missing Figma config. Set FIGMA_API_TOKEN in .env",
                "details": "Copy .env.example to .env and add your Figma personal access token.",
            }
        ),
        500,
    )


# ---------------------------------------------------------------------------
# Flask REST API Routes
# ---------------------------------------------------------------------------


@app.get("/health")
def health():
    """Health check endpoint."""
    return jsonify({"status": "ok", "service": "figma-rest-api"}), 200


@app.get("/figma-status")
def figma_status_route():
    """Check Figma connection status."""
    return jsonify(check_figma_status()), 200


@app.get("/figma/file")
def figma_file_route():
    """Get a comprehensive developer report for a Figma file.

    Query params:
        url: Figma URL (https://www.figma.com/design/...) or raw file key.
    """
    if not has_config():
        return _missing_config_response()

    url_or_key = flask_request.args.get("url", "").strip()
    if not url_or_key:
        return jsonify({"error": "Missing 'url' query parameter. Provide a Figma URL or file key."}), 400

    try:
        file_key, node_id = extract_url_info(url_or_key)
        report = _build_figma_report(file_key, node_id)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except FigmaApiError as exc:
        return jsonify({"error": str(exc), "status": exc.status, "details": exc.details}), exc.status

    return jsonify(report), 200


@app.get("/figma/file/comments")
def figma_comments_route():
    """Get all comments on a Figma file.

    Query params:
        url: Figma URL or raw file key.
    """
    if not has_config():
        return _missing_config_response()

    url_or_key = flask_request.args.get("url", "").strip()
    if not url_or_key:
        return jsonify({"error": "Missing 'url' query parameter. Provide a Figma URL or file key."}), 400

    try:
        file_key = extract_file_key(url_or_key)
        payload = figma_request(f"/v1/files/{file_key}/comments")
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except FigmaApiError as exc:
        return jsonify({"error": str(exc), "status": exc.status, "details": exc.details}), exc.status

    comments = payload.get("comments") or []
    return jsonify({"fileKey": file_key, "count": len(comments), "comments": comments}), 200


@app.get("/figma/file/components")
def figma_components_route():
    """List published components in a Figma file.

    Query params:
        url: Figma URL or raw file key.
    """
    if not has_config():
        return _missing_config_response()

    url_or_key = flask_request.args.get("url", "").strip()
    if not url_or_key:
        return jsonify({"error": "Missing 'url' query parameter. Provide a Figma URL or file key."}), 400

    try:
        file_key = extract_file_key(url_or_key)
        payload = figma_request(f"/v1/files/{file_key}/components")
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except FigmaApiError as exc:
        return jsonify({"error": str(exc), "status": exc.status, "details": exc.details}), exc.status

    components = (payload.get("meta") or {}).get("components") or []
    return jsonify({"fileKey": file_key, "count": len(components), "components": components}), 200


if __name__ == "__main__":
    status = check_figma_status()
    log_debug(f"Starting figma-rest-api on port {PORT}")
    log_debug(f"Using .env file: {DOTENV_PATH}")
    log_debug(f"Figma configured: {status['configured']}, reachable: {status['reachable']}, status: {status['status']}")
    if status.get("message"):
        log_debug(f"  -> {status['message']}")
    app.run(host="0.0.0.0", port=PORT, debug=True)
