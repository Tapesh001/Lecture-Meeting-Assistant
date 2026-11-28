import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from unittest.mock import patch

import pytest
from signed_client import signed_client
from google import genai
from google.genai import types
from pydantic import SecretStr

from app.ai.youtube import describe_youtube
from app.config import Settings
from app.db import open_database
from app.main import create_app
from app.routes.youtube import canonical_video_url

VIDEO = "aBcD_12-xYz"
URL = f"https://www.youtube.com/watch?v={VIDEO}"


@pytest.fixture
def client(tmp_path):
    settings = Settings(_env_file=None, upload_dir=tmp_path / "media", fast_model="test-model",
                        gemini_api_key="local-test")
    engine = open_database(tmp_path / "test.db")
    with patch("app.routes.youtube.auto_tags"), signed_client(create_app(settings, engine)) as browser:
        yield browser
    engine.dispose()


@pytest.mark.parametrize("url", [
    URL, f"youtu.be/{VIDEO}?si=example", f"https://m.youtube.com/watch?v={VIDEO}&t=4",
    f"https://youtube.com/shorts/{VIDEO}", f"https://youtube.com/live/{VIDEO}",
    f"https://www.youtube.com/embed/{VIDEO}",
])
def test_video_links_normalize(url):
    assert canonical_video_url(url) == URL


@pytest.mark.parametrize("url", [
    "https://youtube.com.example/watch?v=" + VIDEO, "https://youtube.com@other.example/watch?v=" + VIDEO,
    "https://youtube.com/playlist?list=collection", "https://youtube.com/watch?v=short",
    URL + "&v=another", "file://youtube.com/watch?v=" + VIDEO, "https://[invalid",
])
def test_invalid_links_never_contact_provider(client, url):
    with patch("app.routes.youtube.describe_youtube") as provider:
        response = client.post("/api/youtube", json={"url": url})
        assert response.status_code == 422
        provider.assert_not_called()


def test_cached_video_and_lecture_metadata(client):
    body = {"url": URL, "title": "Session", "kind": "meeting", "language": "hi"}
    with patch("app.routes.youtube.describe_youtube", return_value="Fourier series") as provider:
        response = client.post("/api/youtube", json=body)
        assert response.status_code == 202
        first = response.json()
        second = client.post("/api/youtube", json={**body, "url": f"https://youtu.be/{VIDEO}"}).json()
        renamed = client.post("/api/youtube", json={**body, "title": "Another session"}).json()
        provider.assert_called_once()
    assert second == {**first, "reused": True}
    assert renamed["job_id"] == first["job_id"] and renamed["lecture_id"] != first["lecture_id"]
    job = client.get("/api/jobs/" + first["job_id"]).json()
    assert job["status"] == "done" and job["percent"] == 100
    assert job["youtube"] == {"url": URL, "label": "Fourier series"}
    lecture = client.get("/api/lectures/" + first["lecture_id"]).json()
    assert (lecture["title"], lecture["type"], lecture["language"]) == ("Session", "meeting", "hi")
    assert not list(client.app.state.settings.upload_dir.iterdir())


def test_provider_error_and_retry(client):
    with patch("app.routes.youtube.describe_youtube", side_effect=[RuntimeError("private-details"), "Study session"]):
        receipt = client.post("/api/youtube", json={"url": URL}).json()
        endpoint = "/api/jobs/" + receipt["job_id"]
        failed = client.get(endpoint).json()
        assert failed["status"] == "failed" and "upload your own recording" in failed["error"]
        assert "private-details" not in failed["error"]
        retry = client.post("/api/youtube", json={"url": URL}).json()
        assert retry == receipt
        done = client.get(endpoint).json()
        assert done["status"] == "done" and done["error"] is None


@pytest.mark.parametrize("setting", ["fast_model", "gemini_api_key"])
def test_missing_config(client, setting):
    settings = client.app.state.settings
    if setting == "fast_model":
        settings.fast_model = ""
    else:
        settings.gemini_api_key = SecretStr("")
    with patch("app.ai.youtube.httpx.get") as fetch, patch("app.ai.youtube.create_client") as model:
        fetch.return_value.json.return_value = {"title": "Public video title"}
        result = client.post("/api/youtube", json={"url": URL}).json()
        job = client.get("/api/jobs/" + result["job_id"]).json()
        assert job["status"] == "done" and job["youtube"]["label"] == "Public video title"
        assert fetch.call_args.kwargs["params"] == {"url": URL, "format": "json"}
        model.assert_not_called()


def test_missing_public_title(client):
    client.app.state.settings.gemini_api_key = SecretStr("")
    with patch("app.ai.youtube.httpx.get") as fetch:
        fetch.return_value.json.return_value = {}
        result = client.post("/api/youtube", json={"url": URL}).json()
    job = client.get("/api/jobs/" + result["job_id"]).json()
    assert job["status"] == "failed" and "no title" in job["error"]


@pytest.mark.parametrize("reply", ["", "Video unavailable", '{"available":false,"label":""}'])
def test_unreadable_provider_output(client, reply):
    with patch("app.ai.youtube.create_client") as factory:
        result = factory.return_value.__enter__.return_value.interactions.create.return_value
        result.status, result.output_text = "completed", reply
        receipt = client.post("/api/youtube", json={"url": URL}).json()
    job = client.get("/api/jobs/" + receipt["job_id"]).json()
    assert job["status"] == "failed" and job["youtube"]["label"] is None
    assert "upload your own recording" in job["error"]


def test_installed_sdk_video_request_over_loopback():
    captured = {}

    class Provider(BaseHTTPRequestHandler):
        def do_POST(self):
            captured.update(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            text = json.dumps({"available": True, "label": "Fourier series"})
            response = {"id": "local", "status": "completed", "steps": [
                {"type": "model_output", "content": [{"type": "text", "text": text}]}]}
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(response).encode())

        def log_message(self, *args):
            pass

    # Exercise the real SDK serializer and response parser against a local fake provider.
    with HTTPServer(("127.0.0.1", 0), Provider) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            sdk = genai.Client(api_key="local-test", http_options=types.HttpOptions(
                base_url=f"http://127.0.0.1:{server.server_port}"))
            with patch("app.ai.youtube.create_client", return_value=sdk):
                assert describe_youtube(URL, Settings(_env_file=None, fast_model="test-model", gemini_api_key="loopback-only")) == "Fourier series"
        finally:
            server.shutdown()
            worker.join()
    assert captured["model"] == "test-model" and captured["store"] is False
    assert captured["input"][0]["type"] == "user_input"
    assert {"type": "video", "uri": URL} in captured["input"][0]["content"]
