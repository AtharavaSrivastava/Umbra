"""DOCX extraction using python-docx."""
from .errors import ExtractionError


def extract_docx(path) -> str:
    try:
        from docx import Document  # top-level python-docx package
    except ImportError as exc:
        raise ExtractionError(
            "python-docx is not installed. Run: pip install -r requirements.txt"
        ) from exc

    try:
        doc = Document(str(path))
    except Exception as exc:  # bad zip, missing parts, wrong format ...
        raise ExtractionError(
            "This is not a valid DOCX file (or it is corrupted). "
            f"({type(exc).__name__})"
        ) from exc

    parts = []

    # Body paragraphs. (Simplification: paragraphs first, then tables,
    # so text order can differ from the visual order of the document.)
    parts.extend(p.text for p in doc.paragraphs)

    # Table cells, one line per row. Merged cells appear several times in
    # python-docx, so skip repeats of the same underlying cell element.
    for table in doc.tables:
        for row in table.rows:
            seen, cells = set(), []
            for cell in row.cells:
                if id(cell._tc) in seen:
                    continue
                seen.add(id(cell._tc))
                if cell.text.strip():
                    cells.append(cell.text.strip())
            if cells:
                parts.append(" | ".join(cells))

    # Headers and footers (skipped when inherited from the previous section).
    for section in doc.sections:
        for part in (section.header, section.footer):
            if not part.is_linked_to_previous:
                parts.extend(p.text for p in part.paragraphs)

    return "\n".join(p for p in parts if p.strip())
