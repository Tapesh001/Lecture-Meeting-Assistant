import json
from contextlib import ExitStack
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from unittest.mock import Mock, patch

import pytest
from signed_client import OWNER, signed_client
from google import genai
from google.genai import types
from pydantic import ValidationError
from sqlmodel import Session

from app.ai.client import AIError
from app.ai.stt import Segment, audio_part, transcribe_chunk
from app.config import Settings
from app.db import open_database
from app.main import create_app
from app.models import AudioChunk, Job, Lecture, Transcript, YouTubeSource
from app.pipeline.transcribe import merge_chunk


def line(start, end, text, speaker="Speaker 1"):
    return Segment(start_time=start, end_time=end, speaker=speaker, text=text)


@pytest.fixture
def client(tmp_path):
    settings = Settings(_env_file=None, upload_dir=tmp_path / "media", stt_model="local-test",
                        chunk_seconds=10, overlap_seconds=2)
    engine = open_database(tmp_path / "test.db")
    with signed_client(create_app(settings, engine)) as browser:
        with Session(engine) as db:
            db.add(Job(id="job", digest="abc", source_path="input.mp4", audio_path="audio.wav", status="done"))
            for key in ("one", "two"):
                db.add(Lecture(owner_id=OWNER, id=key, job_id="job", title=key, type="lecture", language="hinglish"))
            for n in range(2):
                db.add(AudioChunk(job_id="job", number=n, path=f"{n}.wav", start_seconds=n * 8, end_seconds=n * 8 + 10))
            db.commit()
        yield browser
    engine.dispose()


ONE = "/api/lectures/one/transcript"
TWO = "/api/lectures/two/transcript"


def test_overlap_split_speakers_and_unicode():
    previous = [line(5, 9, "सुनो अब"), line(9, 10, "चलें!", "Speaker 2")]
    incoming = [line(0, 1, "अब", "Speaker 2"), line(1, 4, "चलें फिर"),
                line(5, 8, "अब", "Speaker 2")]
    merge_chunk(previous, incoming, 8, 15, 10)
    assert [(s.start_time, s.end_time, s.speaker, s.text) for s in previous[2:]] == [
        (10, 12, "Speaker 2", "फिर"), (13, 15, "Speaker 1", "अब")]


def test_failed_retry_resumes_then_edits_are_private(client):
    with patch("app.pipeline.transcribe.transcribe_chunk", side_effect=[
            [line(0, 10, "one two")], RuntimeError("private path"), [line(0, 6, "two three")]]) as ai:
        assert client.post(ONE).status_code == 202
        failed = client.get(ONE).json()
        assert failed["status"] == "failed" and "private" not in failed["error"]
        client.post(ONE)
        first = client.get(ONE).json()
        assert first["status"] == "ready" and first["segments"][1]["text"] == "three"
        assert first["segments"][1]["start_time"] == 10
        client.post(ONE)
        client.post(TWO)
        assert ai.call_count == 3
        assert ai.call_args.args[2] == "hinglish"
    assert client.patch(ONE, json={"revision": 1, "index": 0, "text": "corrected"}).status_code == 200
    assert client.patch(ONE, json={"revision": 1, "index": 0, "text": "stale"}).status_code == 409
    assert client.patch(ONE, json={"revision": 2, "speaker": "Speaker 1", "name": "Lecturer"}).status_code == 200
    assert client.patch(ONE, json={"revision": 3, "index": 1, "text": " "}).status_code == 422
    rows = client.get(ONE).json()["segments"]
    assert [s["speaker"] for s in rows] == ["Lecturer", "Lecturer"]
    assert rows[0]["text"] == "corrected"
    assert client.get(TWO).json()["segments"] == first["segments"]


def test_link_windows_and_silence(client):
    with Session(client.app.state.engine) as db:
        db.add(YouTubeSource(job_id="job", url="https://www.youtube.com/watch?v=aBcD_12-xYz"))
        db.commit()
    with patch("app.pipeline.transcribe.transcribe_chunk", return_value=[]) as ai:
        client.post(ONE, json={"video_duration": 18})
        assert [c.args[-1] for c in ai.call_args_list] == [(0, 10), (8, 18)]
        assert all(isinstance(c.args[1], str) for c in ai.call_args_list)
        client.post(TWO)
        assert ai.call_count == 2
    result = client.get(ONE).json()
    assert result["status"] == "ready" and result["segments"] == [] and result["youtube"]


def test_playback_ranges_and_missing_media(client):
    path = client.app.state.settings.upload_dir
    (path / "audio.wav").write_bytes(b"0123456789")
    (path / "input.mp4").write_bytes(b"source video")
    url = "/api/lectures/one/media"
    response = client.get(url, headers={"Range": "bytes=3-5"})
    assert response.status_code == 206 and response.content == b"345"
    assert client.get(url + "?video=true").content == b"source video"
    (path / "audio.wav").unlink()
    assert client.get(url).status_code == 404
    assert client.get("/api/lectures/missing/transcript").status_code == 404


def test_interrupted_worker_can_resume(client):
    engine = client.app.state.engine
    with Session(engine) as db:
        db.add(Transcript(lecture_id="one"))
        db.commit()
    with signed_client(create_app(client.app.state.settings, engine)) as restarted:
        assert restarted.get(ONE).json()["status"] == "failed"
        with patch("app.pipeline.transcribe.transcribe_chunk", return_value=[]):
            restarted.post(ONE)
        assert restarted.get(ONE).json()["status"] == "ready"


@pytest.mark.parametrize("start,end", [(-1, 2), (1, 1), (1, float("inf"))])
def test_invalid_timestamps(start, end):
    with pytest.raises(ValidationError):
        line(start, end, "words")


def test_missing_model_and_invalid_provider_json(tmp_path):
    settings = Settings(_env_file=None, stt_model="")
    path = tmp_path / "x.wav"
    with pytest.raises(AIError, match="STT_MODEL"):
        transcribe_chunk(settings, path, "auto", [])
    settings.stt_model = "local-test"
    path.write_bytes(b"audio")
    with patch("app.ai.stt.create_client") as factory:
        model = factory.return_value.__enter__.return_value.models
        model.generate_content.return_value = Mock(candidates=[Mock(finish_reason=types.FinishReason.STOP)], text="bad")
        with pytest.raises(AIError, match="invalid transcript"):
            transcribe_chunk(settings, path, "en", [])


def test_large_chunk_cleanup_on_failure(tmp_path):
    path = tmp_path / "x.wav"
    with path.open("wb") as file:
        file.truncate(15 * 1024 * 1024)
    client = Mock()
    client.files.upload.return_value.state = types.FileState.FAILED
    client.files.upload.return_value.name = "files/example"
    with pytest.raises(AIError), ExitStack() as cleanup:
        audio_part(client, path, cleanup)
    client.files.delete.assert_called_once_with(name="files/example")


def test_sdk_request_over_loopback(tmp_path):
    requests = []

    class Provider(BaseHTTPRequestHandler):
        def do_POST(self):
            requests.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            response = {"candidates": [{"content": {"parts": [{"text": "[]"}]}, "finishReason": "STOP"}]}
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(response).encode())

        def log_message(self, *args):
            pass

    path = tmp_path / "chunk.wav"
    path.write_bytes(b"audio")
    with HTTPServer(("127.0.0.1", 0), Provider) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            for source, clip in [(path, None), ("https://www.youtube.com/watch?v=aBcD_12-xYz", (8, 18))]:
                sdk = genai.Client(api_key="local-test", http_options={"base_url": f"http://127.0.0.1:{server.server_port}"})
                with patch("app.ai.stt.create_client", return_value=sdk):
                    assert transcribe_chunk(Settings(_env_file=None, stt_model="local-test"), source, "hi", [], clip) == []
        finally:
            server.shutdown()
            worker.join()
    assert requests[0]["contents"][0]["parts"][0]["inlineData"]["mime_type"] == "audio/wav"
    assert requests[0]["generationConfig"]["responseMimeType"] == "application/json"
    assert requests[1]["contents"][0]["parts"][0]["videoMetadata"]["start_offset"] == "8.000s"
