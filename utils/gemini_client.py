"""
utils/gemini_client.py
Initialises and returns the Google GenAI client (google-genai SDK v2+).
Call generate() anywhere — the client is a singleton.
"""

import logging
from functools import lru_cache

from google import genai

from utils.config import GOOGLE_API_KEY, GEMINI_MODEL

logger = logging.getLogger(__name__)


class GeminiConfigError(RuntimeError):
    """Raised when the Gemini API key is missing or invalid."""


@lru_cache(maxsize=1)
def _get_client() -> genai.Client:
    """Return a cached Gemini client instance."""
    if not GOOGLE_API_KEY:
        raise GeminiConfigError(
            "GOOGLE_API_KEY is missing.\n"
            "  1. Copy .env.example → .env\n"
            "  2. Paste your free key from https://aistudio.google.com/app/apikey\n"
            "  3. Restart the app."
        )
    client = genai.Client(api_key=GOOGLE_API_KEY)
    logger.info("Google GenAI client initialised (model: %s)", GEMINI_MODEL)
    return client


def generate(prompt: str) -> str:
    """
    Send a prompt to Gemini and return the text response.

    Parameters
    ----------
    prompt : str

    Returns
    -------
    str

    Raises
    ------
    GeminiConfigError
        If GOOGLE_API_KEY is not set.
    RuntimeError
        If the model returns an empty response.
    """
    client = _get_client()
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
    )

    text = response.text
    if not text:
        raise RuntimeError("Gemini returned an empty response. Please try again.")

    return text.strip()
