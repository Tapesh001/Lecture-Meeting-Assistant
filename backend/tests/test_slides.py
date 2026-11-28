import io
import json
import subprocess
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from unittest.mock import patch

import pytest
from signed_client import OWNER, signed_client
from google import genai
from PIL import Image, ImageDraw
from sqlmodel import Session

from app.ai.client import AIError
from app.ai.vision import SlideReading, read_slide
from app.config import Settings
from app.db import open_database
from app.main import create_app
from app.models import Job, Lecture, Notebook, SlideSource, Transcript
from app.pipeline.slides import already_seen, signature, video_frames

URL = "/api/lectures/one/slides"
NOTES = "/api/lectures/one/notes"
READING = SlideReading(title="Velocity", text="Distance over time", bullets=["Choose SI units"],
                       visual="The chart rises linearly.", formulas=["v=d/t"])


def slide_image(color):
    page = Image.new("RGB", (400, 225), "white")
    draw = ImageDraw.Draw(page)
    draw.rectangle((28, 38, 120, 185), fill=color)
    draw.text((145, 50), "Velocity", fill="black", font_size=26)
    draw.text((145, 100), "v = d / t", fill="black", font_size=20)
    return page


def file_bytes(fmt):
    buf = io.BytesIO()
    first = slide_image("navy")
    if fmt == "PDF":
        first.save(buf, "PDF", save_all=True, append_images=[slide_image("orange")])
    else:
        first.save(buf, fmt)
    return buf.getvalue()


@pytest.fixture
def api(tmp_path):
    settings = Settings(_env_file=None, upload_dir=tmp_path / "media", vision_model="offline", max_upload_mb=1)
    engine = open_database(tmp_path / "test.db")
    with signed_client(create_app(settings, engine)) as client:
        with Session(engine) as db:
            db.add(Job(id="job", digest="test", source_path="recording.wav", duration_seconds=20, status="done"))
            for name in ("one", "two"):
                db.add(Lecture(owner_id=OWNER, id=name, job_id="job", title=name, type="lecture", language="auto"))
            db.add(Transcript(lecture_id="one", status="ready", revision=1,
                              segments_json=json.dumps([{"start_time": 0}, {"start_time": 10}])))
            db.add(Notebook(lecture_id="one", revision=3, status="ready", sections_json=json.dumps([
                {"category": "topic", "line": i, "source_revision": 1, "title": f"Edited topic {i}",
                 "points": ["Manual note"], "actions": []} for i in (1, 2)])))
            db.commit()
        yield client
    engine.dispose()


def upload(api, name, data, url=URL):
    return api.post(url + "/upload", content=data, headers={"X-File-Name": name})


def test_pdf_gallery_retry_cache_and_note_alignment(api):
    data = file_bytes("PDF")
    with patch("app.pipeline.slides.read_slide", side_effect=[READING, AIError("Quota reached"), READING]) as vision:
        response = upload(api, "deck.pdf", data)
        assert response.status_code == 202
        source_id = response.json()["id"]
        gallery = api.get(URL).json()["sources"][0]
        assert gallery["status"] == "failed" and gallery["error"] == "Quota reached"
        assert len(gallery["frames"]) == 2
        assert gallery["frames"][0]["reading"] == READING.model_dump()
        assert gallery["frames"][1]["reading"] is None
        assert api.post(URL + "/sources/" + source_id + "/retry").status_code == 202
        assert upload(api, "same-deck.pdf", data).json()["id"] == source_id
        other = URL.replace("/one/", "/two/")
        upload(api, "deck.pdf", data, other)
        assert vision.call_count == 3
    gallery = api.get(URL).json()["sources"][0]
    assert gallery["status"] == "ready" and [f["number"] for f in gallery["frames"]] == [1, 2]
    assert all(f["seconds"] is None for f in gallery["frames"])
    frame = gallery["frames"][1]["id"]
    route = URL + "/frames/" + frame
    pixels = Image.open(io.BytesIO(api.get(route + "/image").content))
    assert pixels.width > pixels.height and pixels.format == "JPEG"
    assert api.get(route.replace("/one/", "/two/") + "/image").status_code == 404
    assert api.patch(route, json={"seconds": 22}).status_code == 422
    assert api.patch(route, json={"seconds": 14.5}).status_code == 200
    book = api.get(NOTES).json()
    assert book["revision"] == 3 and "slides" not in book["sections"][0]
    section = book["sections"][1]
    assert section["points"] == ["Manual note"] and section["slides"][0]["seconds"] == 14.5
    assert section["slides"][0]["reading"] == READING.model_dump()
    api.patch(route, json={"seconds": 3})
    assert api.get(NOTES).json()["sections"][0]["slides"][0]["id"] == frame
    api.patch(route, json={"seconds": None})
    assert all("slides" not in s for s in api.get(NOTES).json()["sections"])


@pytest.mark.parametrize("name,data,status", [("wrong.jpg", b"not an image", 415), ("deck.pdf", b"damaged", 415),
                                              ("empty.png", b"", 400), ("bad.txt", b"text", 415),
                                              ("large.png", bytes(1048577), 413)])
def test_invalid_files_leave_no_sources(api, name, data, status):
    with patch("app.pipeline.slides.read_slide") as vision:
        assert upload(api, name, data).status_code == status
        assert api.get(URL).json()["sources"] == []
        vision.assert_not_called()


def test_manual_image_and_interrupted_job(api):
    with patch("app.pipeline.slides.read_slide", return_value=READING):
        assert upload(api, "slide.png", file_bytes("PNG")).status_code == 202
    source = api.get(URL).json()["sources"][0]
    assert source["frames"][0]["seconds"] is None
    assert not api.get(URL).json()["video"]
    assert api.post(URL + "/video").status_code == 409
    with Session(api.app.state.engine) as db:
        db.get(SlideSource, source["id"]).status = "working"
        db.commit()
    with signed_client(create_app(api.app.state.settings, api.app.state.engine)) as restarted:
        assert restarted.get(URL).json()["sources"][0]["status"] == "failed"
        with patch("app.pipeline.slides.read_slide") as vision:
            restarted.post(URL + "/sources/" + source["id"] + "/retry")
            vision.assert_not_called()


def test_scene_changes_and_deduplication(api):
    root = api.app.state.settings.upload_dir
    path = root / "recording.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=black:s=160x90:r=4:d=2",
                    "-f", "lavfi", "-i", "color=white:s=160x90:r=4:d=2",
                    "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0[v]", "-map", "[v]", str(path)], check=True)
    with Session(api.app.state.engine) as db:
        db.get(Job, "job").source_path = path.name
        db.commit()
    assert api.get(URL).json()["video"]
    with patch("app.pipeline.slides.read_slide", return_value=READING) as vision:
        first = api.post(URL + "/video").json()
        assert api.post(URL + "/video").json() == first
        assert vision.call_count == 2
    frames = api.get(URL).json()["sources"][0]["frames"]
    assert [frame["seconds"] for frame in frames] == [0, 2]
    assert api.patch(URL + "/frames/" + frames[0]["id"], json={"seconds": 1}).status_code == 409
    # Periodic samples in an unchanged scene collapse to the same two frames.
    with TemporaryDirectory() as folder:
        assert [t for t, _ in video_frames(path, Path(folder), 1)] == [0, 2]


def test_periodic_sample_catches_a_small_scene_edit(tmp_path):
    source = tmp_path / "gradual.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=white:s=200x100:r=4:d=3",
                    "-vf", "drawbox=x=20:y=25:w=32:h=30:color=black:t=fill:enable='gte(t,1)'",
                    str(source)], check=True)
    assert [t for t, _ in video_frames(source, tmp_path, 1)] == [0, 1]
    img = slide_image("navy")
    assert already_seen(signature(img), [signature(img.resize((396, 222)).resize(img.size))])
    assert not already_seen(signature(slide_image("orange")), [signature(img)])


def test_native_vision_request_over_loopback(tmp_path):
    settings = Settings(_env_file=None, vision_model="")
    path = tmp_path / "slide.jpg"
    path.write_bytes(file_bytes("JPEG"))
    with pytest.raises(AIError, match="VISION_MODEL"):
        read_slide(settings, path)
    captured = {}
    class Provider(BaseHTTPRequestHandler):
        def do_POST(self):
            captured.update(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            reply = {"candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": READING.model_dump_json()}]}}]}
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(reply).encode())

        def log_message(self, *args):
            pass
    with HTTPServer(("127.0.0.1", 0), Provider) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            settings.vision_model = "offline"
            sdk = genai.Client(api_key="offline", http_options={"base_url": f"http://127.0.0.1:{server.server_port}"})
            with patch("app.ai.client.create_client", return_value=sdk):
                assert read_slide(settings, path) == READING
        finally:
            server.shutdown()
            thread.join()
    assert captured["contents"][0]["parts"][0]["inlineData"]["mime_type"] == "image/jpeg"
    assert captured["generationConfig"]["responseMimeType"] == "application/json"
