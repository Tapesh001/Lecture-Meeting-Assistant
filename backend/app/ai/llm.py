from google.genai import errors

from app.metering import record_model_call
from app.ai.client import AIError, create_client
from app.config import Settings


def generate_fast_reply(prompt: str, settings: Settings) -> str:
    model = settings.fast_model.strip()
    if not model:
        raise AIError("Set FAST_MODEL in the project .env file.")

    try:
        with create_client(settings) as client:
            record_model_call()
            response = client.models.generate_content(model=model, contents=prompt)
            reply = (response.text or "").strip()
    except errors.APIError as exc:
        if exc.code == 429:
            raise AIError("Gemini quota reached. Wait and try again later.") from None
        raise AIError(f"Gemini returned HTTP {exc.code}. Check your key and model access.") from None

    if not reply:
        raise AIError("Gemini returned no text. Try the smoke test again.")
    return reply
