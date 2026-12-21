"""Safe PDF text extraction using pypdf."""

from io import BytesIO
from pypdf import PdfReader

from app.core.exceptions import ValidationError


def extract_text_from_pdf_bytes(pdf_bytes: bytes) -> tuple[str, list[tuple[int, str]]]:
    """Extract full text and per-page text from PDF bytes safely."""
    try:
        reader = PdfReader(BytesIO(pdf_bytes))
        if reader.is_encrypted:
            raise ValidationError("Encrypted or password-protected PDFs are not supported.")

        pages: list[tuple[int, str]] = []
        for idx, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if text:
                pages.append((idx, text))

        full_text = "\n\n".join(text for _p, text in pages).strip()
        if not full_text:
            raise ValidationError("Could not extract readable text from the PDF. Ensure it is not a scanned image-only PDF.")
        return full_text, pages
    except ValidationError:
        raise
    except Exception as exc:
        raise ValidationError("Failed to parse the uploaded PDF document. Please verify the file is valid.") from exc
