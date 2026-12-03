from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from dotenv import dotenv_values
from openpyxl import load_workbook


TOKEN_PATTERN = re.compile(r"\{\{\s*([A-Z0-9_]+)\s*\}\}")


def load_key_values(path: Path, sheet_name: str) -> dict[str, Any]:
    workbook = load_workbook(path, data_only=True, read_only=True)
    try:
        sheet = workbook[sheet_name]
        values: dict[str, Any] = {}
        for key, value, *_ in sheet.iter_rows(min_row=2, values_only=True):
            if key is not None:
                values[str(key).strip()] = value
        return values
    finally:
        workbook.close()


def resolve_tokens(value: Any, data: dict[str, Any], environment: dict[str, Any]) -> str:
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


def load_runtime_data(root: Path, data_file_name: str = "data.xlsx") -> dict[str, str]:
    data_path = root / data_file_name
    data = load_key_values(data_path, "Data")
    environment = {**dotenv_values(root / ".env")}
    resolved: dict[str, str] = {}
    for key, value in data.items():
        resolved[str(key)] = resolve_tokens(value, data, environment)
    return resolved


def runtime_value(data: dict[str, str], key: str, default: str = "") -> str:
    value = data.get(key)
    if value is None:
        return default
    return str(value)


def required_runtime_value(data: dict[str, str], key: str) -> str:
    value = runtime_value(data, key).strip()
    if not value:
        raise RuntimeError(f"Missing required Data sheet key: {key}")
    return value


def apply_env_overrides(settings: dict[str, Any], environment: dict[str, Any]) -> dict[str, Any]:
    merged = dict(settings)
    for key in list(merged.keys()):
        upper = str(key).upper()
        env_value = environment.get(upper)
        if env_value is None:
            env_value = environment.get(f"SIEBEL_{upper}")
        if env_value is not None and env_value != "":
            merged[key] = env_value
    return merged
