import json

from repositories.review_repository import ReviewRepository
from services.review_service import review_resume


async def create_saved_review(repository: ReviewRepository, *, user_id: str, pdf_bytes: bytes,
                              pdf_name: str, job_description: str) -> dict:
    value = review_resume(pdf_bytes, job_description)
    analysis = value if isinstance(value, dict) else json.loads(value)
    if not isinstance(analysis.get("jobRole"), str) or not analysis["jobRole"].strip():
        analysis["jobRole"] = "Unspecified"
    return await repository.create(user_id=user_id, job_description=job_description, analysis=analysis,
                                   pdf_bytes=pdf_bytes, pdf_name=pdf_name)
