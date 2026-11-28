import base64
import io
import json
import wave
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from unittest.mock import patch

import pytest
from signed_client import OWNER, signed_client
from google import genai
from sqlmodel import Session

from app.ai.client import AIError
from app.ai.tts import synthesize
from app.config import Settings
from app.db import open_database
from app.main import create_app
from app.models import Job, Lecture, Notebook, Transcript
from app.pipeline.listen import chunks, narration, readings


def clip():
    data = io.BytesIO()
    with wave.open(data, "wb") as stream:
        stream.setparams((1, 2, 24000, 0, "NONE", ""))
        stream.writeframes(bytes(48))
    return data.getvalue()


@pytest.fixture
def settings(tmp_path):
    return Settings(_env_file=None, upload_dir=tmp_path / "media", tts_model="offline", gemini_api_key="")


def test_catalog_download_and_changed_notes(settings, tmp_path):
    engine = open_database(tmp_path / "listen.db")
    path = "/api/lectures/one/listen"
    section = dict(title="Summary", category="summary", line=1, points=["A **saved** note."], actions=[])
    with signed_client(create_app(settings, engine)) as api:
        with Session(engine) as db:
            db.add(Job(id="job", digest="test", source_path="recording.wav", status="done"))
            for key in ["one", "two"]:
                db.add(Lecture(owner_id=OWNER, id=key, job_id="job", title=key, type="lecture", language="en"))
            db.add(Transcript(lecture_id="one", status="ready", segments_json="[]"))
            db.add(Notebook(lecture_id="one", sections_json=json.dumps([section, dict(section, points=[])])))
            db.commit()
        result = api.get(path).json()
        reading, = result["sections"]
        assert reading["text"] == "Summary\nA saved note." and result["language"] == "en"
        assert "Puck" in result["voices"]
        body = dict(section=0, version=reading["version"], voice="Kore")
        with patch("app.pipeline.listen.synthesize", return_value=clip()) as provider:
            for _ in range(2):
                response = api.post(path + "/audio", json=body)
                assert response.content == clip() and response.headers["content-type"] == "audio/wav"
                assert "attachment" in response.headers["content-disposition"]
            provider.assert_called_once()
            assert api.post(path + "/audio", json=dict(body, voice="unknown")).status_code == 422
            assert api.get(path.replace("one", "unknown")).status_code == 404
            assert api.get(path.replace("one", "two")).json()["sections"] == []
            assert api.post(path.replace("one", "two") + "/audio", json=body).status_code == 409
            with Session(engine) as db:
                db.get(Notebook, "one").sections_json = json.dumps([dict(section, points=["A newer note."])])
                db.commit()
            assert api.post(path + "/audio", json=body).status_code == 409
            body["version"] = api.get(path).json()["sections"][0]["version"]
            provider.side_effect = AIError("Gemini speech quota reached.")
            assert api.post(path + "/audio", json=body).status_code == 503
            provider.side_effect = None
            assert api.post(path + "/audio", json=body).content == clip()
    engine.dispose()


def test_meeting_and_slide_content():
    section = dict(title="Next steps", category="actions", points=[], actions=[
        dict(task="Send minutes", owner="Mira", deadline="Friday")], slides=[
        dict(reading=dict(title="Distance", text="One kilometre", bullets=[], visual="", formulas=["d = vt"]))])
    script = readings([section])[0]["text"]
    assert "Send minutes. Owner: Mira. Deadline: Friday." in script
    assert "One kilometre" in script and "d = vt" in script


def test_partial_retry_cache_identity_and_join(settings):
    text = "अ" * 1600 + "ब" * 1600 + "स" * 50
    assert "".join(chunks(text)) == text
    with patch("app.pipeline.listen.synthesize", side_effect=[clip(), AIError("quota")]) as first:
        with pytest.raises(AIError):
            narration(settings, "Kore", text)
        assert first.call_count == 2
    with patch("app.pipeline.listen.synthesize", return_value=clip()) as provider:
        with ThreadPoolExecutor(2) as pool:
            one, two = pool.map(lambda _: narration(settings, "Kore", text), range(2))
        assert one == two and provider.call_count == 2
        with wave.open(str(one)) as track:
            assert track.getnframes() == 72 and track.getframerate() == 24000
        assert narration(settings, "Puck", text) != one
        settings.tts_model = "second-model"
        assert narration(settings, "Kore", text) != one
        assert provider.call_count == 8 and not list(one.parent.glob("*.tmp"))


@pytest.mark.parametrize("model,message", [("", "TTS_MODEL"), ("offline", "GEMINI_API_KEY")])
def test_missing_settings(settings, model, message):
    settings.tts_model = model
    with pytest.raises(AIError, match=message):
        synthesize(settings, "Test", "Puck")


@pytest.mark.parametrize("payload", ["broken!", base64.b64encode(clip()[:-8]).decode()])
def test_rejects_unreadable_audio(settings, payload):
    with patch("app.ai.tts.create_client") as factory:
        reply = factory.return_value.__enter__.return_value.interactions.create.return_value
        reply.status, reply.output_audio.data = "completed", payload
        with pytest.raises(AIError, match="unreadable"):
            synthesize(settings, "Test", "Kore")


def test_installed_sdk_speech_contract(settings):
    captured = {}

    class Provider(BaseHTTPRequestHandler):
        def do_POST(self):
            captured.update(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            audio = dict(type="audio", mime_type="audio/wav", data=base64.b64encode(clip()).decode())
            response = dict(id="local", status="completed", steps=[dict(type="model_output", content=[audio])])
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(response).encode())

        def log_message(self, *args):
            pass

    with HTTPServer(("127.0.0.1", 0), Provider) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            sdk = genai.Client(api_key="test", http_options={"base_url": f"http://127.0.0.1:{server.server_port}"})
            with patch("app.ai.tts.create_client", return_value=sdk):
                assert synthesize(settings, "Read this.", "Aoede") == clip()
        finally:
            server.shutdown()
            thread.join()
    assert captured["model"] == settings.tts_model and captured["store"] is False
    assert captured["response_format"]["mime_type"] == "audio/wav"
    assert captured["generation_config"]["speech_config"] == [{"voice": "Aoede"}]
    assert captured["input"][0]["content"][0]["text"] == "Read this."
