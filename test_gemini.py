
import os
import pytest
from google import genai


def test_gemini_api_key_available():
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        pytest.skip("Gemini API key is not configured.")

    assert len(api_key) > 0


def test_gemini_connection():
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        pytest.skip("Gemini API key is not configured.")

    client = genai.Client(api_key=api_key)

    response = client.models.generate_content(
        model="gemini-3.8-flash",
        contents="Explain Python in two simple sentences."
    )

    assert response.text
