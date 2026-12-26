"""Extraction layer: turns supported files into plain text.

Independent of the TUI and of the detectors. Every extractor takes a path
and returns a string, or raises ExtractionError with a user-readable message.
"""
from pathlib import Path

from .csv import extract_csv
from .docx import extract_docx
from .errors import ExtractionError
from .image import extract_image
from .json_parser import extract_json
from .pdf import extract_pdf
from .text import extract_txt

# One extractor per file extension.
EXTRACTORS = {
    ".txt": extract_txt,
    ".pdf": extract_pdf,
    ".docx": extract_docx,
    ".csv": extract_csv,
    ".json": extract_json,
    ".png": extract_image,
    ".jpg": extract_image,
    ".jpeg": extract_image,
}
SUPPORTED_EXTENSIONS = tuple(EXTRACTORS)


def locate_file(raw_path: str) -> Path:
    """Turn user input into an existing file path (expands '~')."""
    raw = str(raw_path).strip().strip("\"'")  # tolerate quoted/dragged paths
    if not raw:
        raise ExtractionError("No file path was entered.")
    path = Path(raw).expanduser()
    if not path.exists():
        raise ExtractionError(f"File not found: {path}")
    if not path.is_file():
        raise ExtractionError(f"This path is not a file: {path}")
    return path


def extract_text(path) -> str:
    """Extract text from a supported file. Raises ExtractionError on any
    normal user-level problem (unsupported type, empty file, corrupt file ...)."""
    path = locate_file(str(path))
    extension = path.suffix.lower()
    extractor = EXTRACTORS.get(extension)
    if extractor is None:
        raise ExtractionError(
            f"Unsupported file type '{extension or '(no extension)'}'. "
            f"Supported types: {', '.join(SUPPORTED_EXTENSIONS)}"
        )
    try:
        if path.stat().st_size == 0:
            raise ExtractionError("The file is empty.")
        text = extractor(path)
    except ExtractionError:
        raise
    except PermissionError as exc:
        raise ExtractionError(f"Permission denied while reading: {path}") from exc
    except OSError as exc:
        raise ExtractionError(f"Could not read the file: {exc}") from exc

    if not text.strip():
        raise ExtractionError("No text could be extracted from this file.")
    return text
