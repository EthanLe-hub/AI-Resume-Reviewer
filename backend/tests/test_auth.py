import httpx
import pytest
from fastapi import HTTPException

import dependencies.auth as auth


class FakeResponse:
    def __init__(self, status_code, payload):
        self.status_code = status_code
        self._payload = payload

    def json(self):
        return self._payload


class FakeAsyncClient:
    response = FakeResponse(200, {"id": "user-1", "email": "user@example.com"})

    def __init__(self, **kwargs):
        self.kwargs = kwargs

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return None

    async def get(self, *args, **kwargs):
        return self.response


@pytest.mark.asyncio
async def test_optional_user_without_header_returns_none():
    assert await auth.get_optional_user(None) is None


@pytest.mark.asyncio
async def test_optional_user_rejects_bad_header():
    with pytest.raises(HTTPException) as error:
        await auth.get_optional_user("Basic token")
    assert error.value.status_code == 401

    with pytest.raises(HTTPException) as error:
        await auth.get_optional_user("Bearer ")
    assert error.value.status_code == 401


@pytest.mark.asyncio
async def test_optional_user_returns_verified_user(monkeypatch):
    monkeypatch.setattr(auth.httpx, "AsyncClient", FakeAsyncClient)
    monkeypatch.setattr(auth, "require_supabase_config", lambda: ("https://supabase.example", "key"))

    user = await auth.get_optional_user("Bearer token")

    assert user.id == "user-1"
    assert user.email == "user@example.com"


@pytest.mark.asyncio
async def test_optional_user_rejects_invalid_session(monkeypatch):
    FakeAsyncClient.response = FakeResponse(401, {})
    monkeypatch.setattr(auth.httpx, "AsyncClient", FakeAsyncClient)
    monkeypatch.setattr(auth, "require_supabase_config", lambda: ("https://supabase.example", "key"))

    with pytest.raises(HTTPException) as error:
        await auth.get_optional_user("Bearer token")
    assert error.value.status_code == 401
    FakeAsyncClient.response = FakeResponse(200, {"id": "user-1"})


@pytest.mark.asyncio
async def test_optional_user_handles_auth_service_failure(monkeypatch):
    class FailingClient(FakeAsyncClient):
        async def get(self, *args, **kwargs):
            raise httpx.ConnectError("offline")

    monkeypatch.setattr(auth.httpx, "AsyncClient", FailingClient)
    monkeypatch.setattr(auth, "require_supabase_config", lambda: ("https://supabase.example", "key"))

    with pytest.raises(HTTPException) as error:
        await auth.get_optional_user("Bearer token")
    assert error.value.status_code == 503


@pytest.mark.asyncio
async def test_require_user_rejects_missing_user():
    with pytest.raises(HTTPException) as error:
        await auth.require_user(None)
    assert error.value.status_code == 401
