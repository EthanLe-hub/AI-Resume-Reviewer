import services.review_service as review_service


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
    assert "Python developer with FastAPI experience" in captured["prompt"]
    assert "Python Software Engineer" in captured["prompt"]
