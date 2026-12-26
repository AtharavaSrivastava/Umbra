"""Image OCR using Pillow + a local Tesseract install."""
from .errors import ExtractionError

TESSERACT_HELP = (
    "Tesseract OCR is not installed or not on your PATH.\n"
    "Arch Linux: sudo pacman -S tesseract tesseract-data-eng"
)


def extract_image(path) -> str:
    try:
        import pytesseract
        from PIL import Image, UnidentifiedImageError
    except ImportError as exc:
        raise ExtractionError(
            "Pillow/pytesseract is not installed. Run: pip install -r requirements.txt"
        ) from exc

    try:
        with Image.open(path) as img:
            img.load()
            if img.mode not in ("L", "RGB"):
                img = img.convert("RGB")
            text = pytesseract.image_to_string(img)
    # NOTE: TesseractNotFoundError is an OSError subclass, so it must be
    # caught before the generic OSError handler below.
    except pytesseract.TesseractNotFoundError as exc:
        raise ExtractionError(TESSERACT_HELP) from exc
    except pytesseract.TesseractError as exc:
        raise ExtractionError(
            f"OCR failed: {exc}\nIf this mentions 'eng.traineddata', install the "
            "English language data (Arch: sudo pacman -S tesseract-data-eng)."
        ) from exc
    except UnidentifiedImageError as exc:
        raise ExtractionError("This file is not a valid image.") from exc
    except OSError as exc:
        raise ExtractionError(f"Could not open the image: {exc}") from exc

    if not text.strip():
        raise ExtractionError("OCR found no readable text in this image.")
    return text
