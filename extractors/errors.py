"""Shared exception for the extraction layer."""


class ExtractionError(Exception):
    """A problem reading a file. The message is written for the end user
    and is shown as-is in the TUI (no traceback)."""
