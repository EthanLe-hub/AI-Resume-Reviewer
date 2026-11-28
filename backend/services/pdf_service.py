import io

from fastapi import HTTPException, status
from pypdf import PdfReader

from config import MAX_PDF_PAGES, MAX_RESUME_BYTES


def validate_pdf(pdf_bytes: bytes) -> None:
    if len(pdf_bytes) > MAX_RESUME_BYTES:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Resume file is too large.")
    if not pdf_bytes.startswith(b"%PDF-"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Resume must be a valid PDF file.")
    try:
        reader = PdfReader(io.BytesIO(pdf_bytes), strict=True)
        page_count = len(reader.pages)
    except Exception as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Resume must be a valid PDF file.") from error
    if page_count == 0 or page_count > MAX_PDF_PAGES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Resume has an unsupported number of pages.")


def extract_pdf_text(pdf_bytes: bytes) -> str:
    """Extract and concatenate text from all pages in a PDF."""
    reader = PdfReader(io.BytesIO(pdf_bytes), strict=True)
    return "".join(page.extract_text() or "" for page in reader.pages)
