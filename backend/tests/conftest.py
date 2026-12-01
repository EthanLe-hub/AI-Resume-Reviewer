import io
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfWriter

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from dependencies.auth import AuthenticatedUser, get_optional_user  # noqa: E402
from main import app  # noqa: E402


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def valid_pdf_bytes():
    output = io.BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    writer.write(output)
    return output.getvalue()


@pytest.fixture
def authenticated_user():
    return AuthenticatedUser(id="user-123", email="user@example.com")


@pytest.fixture
def authenticate(authenticated_user):
    app.dependency_overrides[get_optional_user] = lambda: authenticated_user
    return authenticated_user
