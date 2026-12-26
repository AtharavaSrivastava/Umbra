"""Small display helpers used by the TUI (kept separate so they can be tested
without Textual)."""

MAX_VALUE_WIDTH = 60  # keeps the findings table readable in an 80-column terminal


def source_label(finding: dict) -> str:
    return {"regex": "Regex", "ner": "NER"}.get(finding["source"], finding["source"])


def display_value(value: str, width: int = MAX_VALUE_WIDTH) -> str:
    """One-line, length-limited version of a value for table display."""
    one_line = " ".join(value.split())
    return one_line if len(one_line) <= width else one_line[: width - 1] + "…"


def count_by_source(findings: list[dict]) -> tuple[int, int]:
    """Return (regex_count, ner_count)."""
    regex = sum(1 for f in findings if f["source"] == "regex")
    return regex, len(findings) - regex
