import json

import pytest

import services.saved_review_service as saved_review_service


class FakeRepository:
    async def create(self, **kwargs):
        self.kwargs = kwargs
        return {"id": "review-1", "analysis": kwargs["analysis"]}


@pytest.mark.asyncio
async def test_create_saved_review_adds_missing_job_role(monkeypatch):
    monkeypatch.setattr(saved_review_service, "review_resume", lambda *_: json.dumps({"matchScore": 70}))
    repository = FakeRepository()

    result = await saved_review_service.create_saved_review(
        repository,
        user_id="user-1",
        pdf_bytes=b"pdf",
        pdf_name="resume.pdf",
        job_description="Software engineer",
    )

    assert result["analysis"]["jobRole"] == "Unspecified"
    assert repository.kwargs["user_id"] == "user-1"


@pytest.mark.asyncio
async def test_create_saved_review_preserves_job_role(monkeypatch):
    analysis = {"jobRole": "Backend Engineer", "matchScore": 80}
    monkeypatch.setattr(saved_review_service, "review_resume", lambda *_: analysis)
    repository = FakeRepository()

    result = await saved_review_service.create_saved_review(
        repository, user_id="user-1", pdf_bytes=b"pdf", pdf_name="resume.pdf", job_description="Backend role"
    )

    assert result["analysis"] == analysis
