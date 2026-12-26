"""TXT extraction."""
from pathlib import Path


def extract_txt(path) -> str:
    data = Path(path).read_bytes()
    try:
        # utf-8-sig silently drops a leading byte-order mark if present.
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        # latin-1 can decode any byte sequence, so this never fails.
        return data.decode("latin-1")
