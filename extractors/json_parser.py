"""JSON extraction (named json_parser to avoid shadowing the stdlib)."""
import json
from pathlib import Path

from .errors import ExtractionError


def extract_json(path) -> str:
    try:
        raw = Path(path).read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ExtractionError("The JSON file is not valid UTF-8 text.") from exc

    try:
        data = json.loads(raw)
        lines: list[str] = []
        _walk(data, None, lines)
    except json.JSONDecodeError as exc:
        raise ExtractionError(
            f"Malformed JSON: {exc.msg} (line {exc.lineno}, column {exc.colno})."
        ) from exc
    except RecursionError as exc:
        raise ExtractionError("The JSON is nested too deeply to process.") from exc
    return "\n".join(lines)


def _walk(node, key, lines):
    """Recursively collect values. A value under a key becomes 'key: value'
    so assignments like {"password": "x"} still look like assignments to
    the detectors. Numbers are kept (a phone number may be stored as one)."""
    if isinstance(node, dict):
        for k, v in node.items():
            _walk(v, str(k), lines)
    elif isinstance(node, list):
        for item in node:
            _walk(item, key, lines)
    elif isinstance(node, str):
        if node.strip():
            lines.append(f"{key}: {node}" if key else node)
    elif isinstance(node, (int, float)) and not isinstance(node, bool):
        lines.append(f"{key}: {node}" if key else str(node))
