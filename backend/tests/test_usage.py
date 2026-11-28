from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from google.genai import types
from pydantic import SecretStr
from sqlmodel import Session, select

from app.config import Settings
from app.db import open_database
from app.main import create_app
from app.models import Job, UploadAttempt
from scripts.evaluate import word_error_rate
from test_library import api, credentials, signup, upload


def test_minutes_deduplicate_and_survive_deletion(api):
    signup(api, "student")
    original, duplicate = upload(api, "Lab"), upload(api, "Lab copy")
    with Session(api.app.state.engine) as db:
        job = db.get(Job, original["job_id"])
        job.duration_seconds = 90
        db.add(job)
        db.commit()
    for row in [original, duplicate]:
        assert api.get("/api/usage").json()["minutes_processed"] == 1.5
        assert api.delete("/api/library/" + row["lecture_id"] + "?confirm=true").is_success
    assert api.get("/api/usage").json()["minutes_processed"] == 1.5
    signup(api, "other")
    assert api.get("/api/usage").json()["minutes_processed"] == 0


def test_rate_window_and_model_metering(api):
    signup(api, "first")
    settings = api.app.state.settings
    settings.uploads_per_hour = 1
    settings.fast_model = "offline"
    settings.gemini_api_key = SecretStr("offline")
    model = MagicMock()
    model.models.generate_content.return_value = SimpleNamespace(
        candidates=[SimpleNamespace(finish_reason=types.FinishReason.STOP)], text='{"tags":["Physics"]}')
    with patch("app.ai.client.create_client") as provider:
        provider.return_value.__enter__.return_value = model
        upload(api, "Physics")
    assert api.get("/api/usage").json()["api_calls"] == 1
    limited = api.post("/api/uploads", headers={"x-file-name": "test.wav"}, content=b"")
    assert limited.status_code == 429 and 0 < int(limited.headers["Retry-After"]) <= 3600
    signup(api, "second")
    assert api.get("/api/usage").json()["uploads_last_hour"] == 0
    assert api.get("/api/usage").json()["api_calls"] == 0
    with Session(api.app.state.engine) as db:
        attempt = db.exec(select(UploadAttempt)).one()
        attempt.at -= 3601
        db.add(attempt)
        db.commit()
    api.post("/api/auth/login", json=credentials("first"))
    assert api.get("/api/usage").json()["uploads_last_hour"] == 0


def test_hosted_cookie_and_origin(tmp_path):
    settings = Settings(_env_file=None, upload_dir=tmp_path / "media", frontend_origin="https://studio.example")
    engine = open_database(tmp_path / "studio.db")
    with TestClient(create_app(settings, engine), base_url="https://studio.example") as client:
        accepted = client.post("/api/auth/signup", json=credentials("demo"), headers={"Origin": settings.frontend_origin})
        assert accepted.status_code == 201 and "Secure" in accepted.headers["set-cookie"]
        assert client.get("/api/usage").is_success
        assert client.post("/api/auth/logout", headers={"Origin": "http://localhost:3000"}).status_code == 403
    engine.dispose()


def test_evaluation_score():
    assert word_error_rate("Closed circuit!", "closed circuit") == 0
    assert word_error_rate("A closed circuit", "An open circuit") == 2 / 3
