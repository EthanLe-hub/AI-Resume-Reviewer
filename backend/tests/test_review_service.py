import pytest

import services.review_service as review_service


def category_scores():
    return {
        "requiredSkills": {"score": 24},
        "relevantWorkExperience": {"score": 24},
        "responsibilitiesAndSeniority": {"score": 12},
        "projects": {"score": 8},
        "educationAndCertifications": {"score": 8},
        "preferredSkills": {"score": 4},
    }


def test_review_resume_builds_prompt_and_calls_gemini(monkeypatch):
    monkeypatch.setattr(review_service, "extract_pdf_text", lambda _: "Python developer with FastAPI experience")
    captured = {}

    def fake_generate_content(prompt):
        captured["prompt"] = prompt
        return '{"jobRole":"Python Software Engineer","matchScore":80}'

    monkeypatch.setattr(review_service, "generate_content", fake_generate_content)

    result = review_service.review_resume(b"pdf", "Python Software Engineer")

    assert result.startswith('{"jobRole"')
    assert "Extract the primary job role" in captured["prompt"]
    assert "Only use resume content that is relevant" in captured["prompt"]
    assert "<JOB_DESCRIPTION>" in captured["prompt"]
    assert "<RESUME_TEXT>" in captured["prompt"]
    assert "Python developer with FastAPI experience" in captured["prompt"]
    assert "Python Software Engineer" in captured["prompt"]


def test_normalize_analysis_calculates_score_and_level():
    analysis = review_service.normalize_analysis({"inputValidation": {"isJobDescription": True, "reason": "valid"}, "matchScore": 0, "matchLevel": "Poor", "categoryScores": category_scores()})
    assert analysis["matchScore"] == 80
    assert analysis["matchLevel"] == "Strong"
    assert analysis["categoryScores"]["requiredSkills"]["maximum"] == 30


def test_normalize_analysis_rejects_invalid_category_score():
    scores = category_scores()
    scores["projects"]["score"] = 11
    with pytest.raises(ValueError):
        review_service.normalize_analysis({"inputValidation": {"isJobDescription": True, "reason": "valid"}, "categoryScores": scores})


def test_normalize_analysis_rejects_non_job_description():
    with pytest.raises(review_service.InvalidJobDescriptionError):
        review_service.normalize_analysis({"inputValidation": {"isJobDescription": False, "reason": "instruction"}})
