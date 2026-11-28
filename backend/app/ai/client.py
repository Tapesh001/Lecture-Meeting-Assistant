from google import genai
from google.genai import errors, types
from pydantic import ValidationError

from app.metering import record_model_call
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


def structured(settings, model, role, prompt, schema):
    if not model.strip():
        raise AIError(f"Set {role} in the project .env and restart the backend.")
    try:
        with create_client(settings, timeout_ms=180000) as client:
            record_model_call()
            response = client.models.generate_content(model=model.strip(), contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json", response_schema=schema))
    except errors.APIError as exc:
        if exc.code == 429:
            raise AIError("Gemini quota reached. Wait and retry generation.") from None
        raise AIError(f"Gemini returned HTTP {exc.code}. Check your key and model access.") from None
    if not response.candidates or response.candidates[0].finish_reason != types.FinishReason.STOP:
        raise AIError("Gemini did not finish the analysis. Please retry generation.")
    try:
        return schema.model_validate_json(response.text or "")
    except ValidationError:
        raise AIError("Gemini returned incomplete or invalid fields. Please retry.") from None
