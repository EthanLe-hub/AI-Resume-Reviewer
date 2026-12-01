import os

from google import genai


def _get_client():
    api_key = os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError("GOOGLE_API_KEY is required for Gemini reviews.")
    return genai.Client(api_key=api_key)


def generate_content(prompt: str) -> str:
    client = _get_client()
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
    )
    return response.text
