"""CSV extraction using pandas."""
from .errors import ExtractionError


def extract_csv(path) -> str:
    try:
        import pandas as pd
    except ImportError as exc:
        raise ExtractionError(
            "pandas is not installed. Run: pip install -r requirements.txt"
        ) from exc

    def read(encoding):
        # header=None: treat every row (including the header) as data so
        # nothing is skipped. dtype=str / na_filter=False: keep cells
        # exactly as written (no number or NaN conversion).
        return pd.read_csv(
            path, header=None, dtype=str, na_filter=False, encoding=encoding
        )

    try:
        try:
            df = read("utf-8-sig")
        except UnicodeDecodeError:
            df = read("latin-1")
    except pd.errors.EmptyDataError as exc:
        raise ExtractionError("The CSV file is empty.") from exc
    except pd.errors.ParserError as exc:
        raise ExtractionError(f"Malformed CSV file: {exc}") from exc

    # One line per row, non-empty cells joined with ", ".
    lines = []
    for row in df.itertuples(index=False, name=None):
        cells = [str(c).strip() for c in row if str(c).strip()]
        if cells:
            lines.append(", ".join(cells))
    return "\n".join(lines)
