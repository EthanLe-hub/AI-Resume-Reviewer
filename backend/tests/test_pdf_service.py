import pytest
from fastapi import HTTPException

import services.pdf_service as pdf_service


def test_validate_and_extract_valid_pdf(valid_pdf_bytes):
    pdf_service.validate_pdf(valid_pdf_bytes)
    assert pdf_service.extract_pdf_text(valid_pdf_bytes) == ""


def test_validate_pdf_rejects_invalid_signature():
    with pytest.raises(HTTPException) as error:
        pdf_service.validate_pdf(b"not a pdf")
    assert error.value.status_code == 400


def test_validate_pdf_rejects_oversized_file(monkeypatch):
    monkeypatch.setattr(pdf_service, "MAX_RESUME_BYTES", 4)
    with pytest.raises(HTTPException) as error:
        pdf_service.validate_pdf(b"%PDF-123")
    assert error.value.status_code == 413


def test_validate_pdf_rejects_malformed_pdf():
    with pytest.raises(HTTPException) as error:
        pdf_service.validate_pdf(b"%PDF-not-valid")
    assert error.value.status_code == 400


def test_validate_pdf_rejects_unsupported_page_count(valid_pdf_bytes, monkeypatch):
    monkeypatch.setattr(pdf_service, "MAX_PDF_PAGES", 0)
    with pytest.raises(HTTPException) as error:
        pdf_service.validate_pdf(valid_pdf_bytes)
    assert error.value.status_code == 400
