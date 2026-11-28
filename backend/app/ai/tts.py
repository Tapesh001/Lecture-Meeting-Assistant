import base64
import binascii
import io
import wave
from typing import Literal, get_args

from app.metering import record_model_call
from app.ai.client import AIError, create_client

Voice = Literal["Kore", "Puck", "Aoede", "Charon"]
VOICES = get_args(Voice)


def synthesize(settings, text: str, voice: Voice) -> bytes:
    model = settings.tts_model.strip()
    if not model:
        raise AIError("Set TTS_MODEL in the project .env and restart the backend.")
    try:
        with create_client(settings, timeout_ms=180000) as client:
            record_model_call()
            result = client.interactions.create(
                model=model, store=False,
                input=[{"type": "user_input", "content": [{"type": "text", "text": text}]}],
                response_format={"type": "audio", "mime_type": "audio/wav", "sample_rate": 24000},
                generation_config={"speech_config": [{"voice": voice}]},
            )
    except AIError:
        raise
    except Exception as exc:
        if getattr(exc, "status_code", None) == 429 or getattr(exc, "code", None) == 429:
            raise AIError("Gemini speech quota reached. Try again later.") from None
        raise AIError("Gemini speech is unavailable. Check TTS_MODEL and model access.") from None

    if result.status != "completed" or not result.output_audio or not result.output_audio.data:
        raise AIError("Gemini returned no complete audio.")
    try:
        data = base64.b64decode(result.output_audio.data, validate=True)
        with wave.open(io.BytesIO(data), "rb") as reader:
            samples = reader.getnframes()
            width = reader.getsampwidth() * reader.getnchannels()
            if not samples or len(reader.readframes(samples)) != samples * width:
                raise ValueError()
        return data
    except (binascii.Error, ValueError, EOFError, wave.Error):
        raise AIError("Gemini returned an unreadable audio file.") from None
