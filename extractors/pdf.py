"""PDF extraction using pdfplumber (text-based PDFs only)."""
from .errors import ExtractionError


def extract_pdf(path) -> str:
    try:
        import pdfplumber
    except ImportError as exc:
        raise ExtractionError(
            "pdfplumber is not installed. Run: pip install -r requirements.txt"
        ) from exc

    try:
        with pdfplumber.open(path) as pdf:
            pages = [(page.extract_text() or "") for page in pdf.pages]
    except Exception as exc:  # pdfminer raises many different error types
        raise ExtractionError(
            "Could not read this PDF. It may be corrupted, encrypted, "
            f"or not a real PDF file. ({type(exc).__name__}: {exc})"
        ) from exc

    text = "\n\n".join(p for p in pages if p.strip())
    if not text.strip():
        raise ExtractionError(
            "This PDF contains no extractable text. It may be a scanned "
            "document (OCR is only applied to PNG/JPG images)."
        )
    return text
