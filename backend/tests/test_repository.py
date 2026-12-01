import pytest

import repositories.review_repository as repository_module


class FakeResponse:
    def __init__(self, payload=None):
        self.payload = payload if payload is not None else []

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


class FakeClient:
    def __init__(self, **kwargs):
        self.calls = []
        self.closed = False

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        self.closed = True

    async def aclose(self):
        self.closed = True

    async def post(self, url, **kwargs):
        self.calls.append(("post", url, kwargs))
        if "/sign/" in url:
            return FakeResponse({"signedURL": "/object/sign/resumes/user-1/file.pdf?token=test"})
        if "/rest/v1/reviews" in url:
            return FakeResponse([{"id": "review-1", "analysis": {}}])
        return FakeResponse()

    async def get(self, url, **kwargs):
        self.calls.append(("get", url, kwargs))
        return FakeResponse([{"id": "review-1"}])

    async def delete(self, url, **kwargs):
        self.calls.append(("delete", url, kwargs))
        return FakeResponse()


@pytest.fixture
def repository(monkeypatch):
    monkeypatch.setattr(repository_module, "require_supabase_config", lambda: ("https://supabase.example", "service-key"))
    return repository_module.ReviewRepository()


@pytest.mark.asyncio
async def test_repository_create_uploads_and_inserts(repository, monkeypatch):
    client = FakeClient()
    monkeypatch.setattr(repository_module.httpx, "AsyncClient", lambda **kwargs: client)

    result = await repository.create(
        user_id="user-1",
        job_description="Backend role",
        analysis={"matchScore": 80},
        pdf_bytes=b"pdf",
        pdf_name="resume unsafe?.pdf",
    )

    assert result["id"] == "review-1"
    assert any(call[0] == "post" and "/storage/v1/object/resumes/user-1/" in call[1] for call in client.calls)
    assert any(call[0] == "post" and "/rest/v1/reviews" in call[1] for call in client.calls)


@pytest.mark.asyncio
async def test_repository_create_cleans_up_after_insert_failure(repository, monkeypatch):
    client = FakeClient()

    async def failing_post(url, **kwargs):
        client.calls.append(("post", url, kwargs))
        if "/rest/v1/reviews" in url:
            raise RuntimeError("insert failed")
        return FakeResponse()

    client.post = failing_post
    monkeypatch.setattr(repository_module.httpx, "AsyncClient", lambda **kwargs: client)

    with pytest.raises(RuntimeError):
        await repository.create(
            user_id="user-1", job_description="role", analysis={}, pdf_bytes=b"pdf", pdf_name="resume.pdf"
        )
    assert any(call[0] == "delete" for call in client.calls)


@pytest.mark.asyncio
async def test_repository_list_get_and_signed_url(repository, monkeypatch):
    client = FakeClient()
    monkeypatch.setattr(repository_module.httpx, "AsyncClient", lambda **kwargs: client)

    assert await repository.list_for_user("user-1") == [{"id": "review-1"}]
    assert await repository.get_for_user("review-1", "user-1") == {"id": "review-1"}
    assert await repository.signed_pdf_url("user-1/file.pdf") == "https://supabase.example/storage/v1/object/sign/resumes/user-1/file.pdf?token=test"


@pytest.mark.asyncio
async def test_repository_delete_pdf_closes_owned_client(repository, monkeypatch):
    client = FakeClient()
    monkeypatch.setattr(repository_module.httpx, "AsyncClient", lambda **kwargs: client)
    await repository.delete_pdf("user-1/file.pdf")
    assert client.closed is True
