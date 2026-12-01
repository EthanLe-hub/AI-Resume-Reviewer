from typing import Annotated, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
import logging

from config import MAX_JOB_DESCRIPTION_CHARS, MAX_RESUME_BYTES
from dependencies.auth import AuthenticatedUser, get_optional_user, require_user
from repositories.review_repository import ReviewRepository
from services.review_service import InvalidJobDescriptionError, normalize_analysis, review_resume as review_resume_service
from services.saved_review_service import create_saved_review
from services.pdf_service import validate_pdf

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/api/review-resume")
async def review_resume(
    resumeFile: UploadFile = File(...),
    jobDescription: str = Form(...),
    user: Annotated[Optional[AuthenticatedUser], Depends(get_optional_user)] = None,
):
    try:
        if not jobDescription.strip() or len(jobDescription) > MAX_JOB_DESCRIPTION_CHARS:
            raise HTTPException(status_code=400, detail="Job description is empty or too long.")
        resume_bytes = await resumeFile.read(MAX_RESUME_BYTES + 1)
        validate_pdf(resume_bytes)
        if user:
            review = await create_saved_review(
                ReviewRepository(), user_id=user.id, pdf_bytes=resume_bytes,
                pdf_name=resumeFile.filename or "resume.pdf", job_description=jobDescription,
            )
            return {"analysis": review["analysis"], "reviewId": review["id"]}
        ai_analysis = normalize_analysis(review_resume_service(resume_bytes, jobDescription))
        return {"matchScore": ai_analysis}
    except HTTPException:
        raise
    except InvalidJobDescriptionError:
        raise HTTPException(status_code=400, detail="Please provide a valid job description.") from None
    except ValueError as error:
        logger.warning("Invalid review analysis returned: %s", error)
        raise HTTPException(status_code=502, detail="The review service returned an invalid analysis.") from None
    except Exception:
        logger.exception("Resume review failed")
        raise HTTPException(status_code=500, detail="Unable to process the resume review.") from None


@router.get("/api/reviews")
async def list_reviews(user: Annotated[AuthenticatedUser, Depends(require_user)]):
    try:
        return await ReviewRepository().list_for_user(user.id)
    except Exception:
        logger.exception("Review history failed")
        raise HTTPException(status_code=500, detail="Unable to load review history.") from None


@router.get("/api/reviews/{review_id}")
async def get_review(review_id: str, user: Annotated[AuthenticatedUser, Depends(require_user)]):
    repository = ReviewRepository()
    try:
        review = await repository.get_for_user(review_id, user.id)
        if review is None:
            raise HTTPException(status_code=404, detail="Review not found.")
        preview_url = await repository.signed_pdf_url(review["pdf_path"])
        return {"id": review["id"], "created_at": review["created_at"],
                "job_description": review["job_description"], "analysis": review["analysis"],
                "pdfPreviewUrl": preview_url}
    except HTTPException:
        raise
    except Exception:
        logger.exception("Review detail failed")
        raise HTTPException(status_code=500, detail="Unable to load the review.") from None
