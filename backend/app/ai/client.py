from google import genai
from google.genai import types

from app.config import Settings


class AIError(Exception):
    """A message safe to show without exposing credentials or request contents."""


def create_client(settings: Settings, timeout_ms: int = 30000) -> genai.Client:
    key = settings.gemini_api_key.get_secret_value().strip()
    if not key:
        raise AIError("Set GEMINI_API_KEY in the project .env file.")

    # The SDK counts the initial request as attempt one.
    retry = types.HttpRetryOptions(
        attempts=3, initial_delay=1, max_delay=4, exp_base=2, http_status_codes=[429]
    )
    return genai.Client(
        api_key=key, http_options=types.HttpOptions(timeout=timeout_ms, retry_options=retry)
    )
