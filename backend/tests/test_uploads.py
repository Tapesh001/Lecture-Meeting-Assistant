import io
import subprocess
import wave
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from urllib.parse import quote

import pytest
from signed_client import OWNER, signed_client
from pydantic import ValidationError
from sqlmodel import Session, select

from app.config import Settings
from app.db import open_database
from app.main import create_app
from app.models import AudioChunk, Job, Lecture
from app.pipeline.media import RATE, MediaError, chunk_ranges, run_tool
from app.routes.uploads import register_upload


@pytest.fixture
def local_app(tmp_path):
    settings = Settings(_env_file=None, upload_dir=tmp_path / "media", max_upload_mb=1,
                        chunk_seconds=2, overlap_seconds=1)
    engine = open_database(tmp_path / "test.db")
    yield create_app(settings, engine)
    engine.dispose()


@pytest.fixture
def client(local_app):
    with signed_client(local_app) as browser:
        yield browser


def wav_bytes(seconds=3.25):
    # Stereo input at a different sample rate exercises both conversion steps.
    output = io.BytesIO()
    with wave.open(output, "wb") as wav:
        wav.setparams((2, 2, 44100, 0, "NONE", "not compressed"))
        wav.writeframes(b"\0" * (4 * round(seconds * 44100)))
    return output.getvalue()


def upload(client, data, name="week-1.wav", **kwargs):
    return client.post("/api/uploads", content=data, headers={"X-File-Name": quote(name)}, **kwargs)


def test_conversion_chunks_metadata_and_cache(client, local_app):
    data = wav_bytes()
    params = {"kind": "meeting", "language": "hi"}
    response = upload(client, data, "../week-1.WAV", params=params)
    assert response.status_code == 202, response.text
    receipt = response.json()
    job = client.get("/api/jobs/" + receipt["job_id"]).json()
    assert (job["status"], job["percent"], job["chunk_count"]) == ("done", 100, 3)
    lecture = client.get("/api/lectures/" + receipt["lecture_id"]).json()
    assert (lecture["title"], lecture["type"], lecture["language"]) == ("week-1", "meeting", "hi")
    assert lecture["duration_seconds"] == pytest.approx(3.25)
    assert "source_path" not in job and "audio_path" not in job

    with Session(local_app.state.engine) as db:
        chunks = db.exec(select(AudioChunk).order_by(AudioChunk.number)).all()
        assert [(c.start_seconds, c.end_seconds) for c in chunks] == [(0, 2), (1, 3), (2, 3.25)]
        for chunk in chunks:
            with wave.open(str(local_app.state.settings.upload_dir / chunk.path), "rb") as wav:
                assert (wav.getnchannels(), wav.getframerate(), wav.getsampwidth()) == (1, RATE, 2)
                assert wav.getnframes() == round((chunk.end_seconds - chunk.start_seconds) * RATE)

    with patch("app.routes.uploads.process_media") as worker:
        same = upload(client, data, params=params).json()
        renamed = upload(client, data, "new-title.wav").json()
        worker.assert_not_called()
    assert same == {**receipt, "reused": True}
    assert renamed["job_id"] == receipt["job_id"]
    assert renamed["lecture_id"] != receipt["lecture_id"]
    assert len(list(local_app.state.settings.upload_dir.iterdir())) == 1


@pytest.mark.parametrize("extension", ["mp3", "m4a", "mp4", "webm", "mkv"])
def test_supported_containers(client, tmp_path, extension):
    source = tmp_path / "test.wav"
    source.write_bytes(wav_bytes(.2))
    recording = tmp_path / ("recording." + extension)
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(source), str(recording)], check=True)
    res = upload(client, recording.read_bytes(), recording.name)
    assert res.status_code == 202, res.text
    job = client.get("/api/jobs/" + res.json()["job_id"]).json()
    assert job["status"] == "done" and job["chunk_count"] == 1


@pytest.mark.parametrize(("name", "data", "status"), [
    ("empty.wav", b"", 400), ("notes.txt", b"notes", 415),
    ("corrupt.mp4", b"not media", 415), ("disguised.mp3", wav_bytes(.1), 415),
    ("large.wav", b"x" * (1024**2 + 1), 413),
])
def test_invalid_upload_leaves_no_files(client, local_app, name, data, status):
    assert upload(client, data, name).status_code == status
    assert not list(local_app.state.settings.upload_dir.iterdir())
    with Session(local_app.state.engine) as db:
        assert not db.exec(select(Lecture)).all()


def test_streamed_size_limit(client, local_app):
    blocks = iter([b"x" * (512 * 1024), b"x" * (512 * 1024 + 1)])
    assert upload(client, blocks).status_code == 413
    assert not list(local_app.state.settings.upload_dir.iterdir())


def test_video_without_audio(client, tmp_path):
    video = tmp_path / "silent.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=16x16:d=0.2",
                    "-c:v", "mpeg4", str(video)], check=True)
    response = upload(client, video.read_bytes(), "silent.mp4")
    assert response.status_code == 415 and "no audio" in response.json()["detail"]


def test_failure_and_retry(client):
    data = wav_bytes(.2)
    def fail_conversion(args, timeout):
        if args[0] == "ffmpeg":
            raise MediaError("Conversion interrupted.")
        return run_tool(args, timeout)

    with patch("app.pipeline.media.run_tool", side_effect=fail_conversion):
        receipt = upload(client, data).json()
    get_url = "/api/jobs/" + receipt["job_id"]
    assert client.get(get_url).json()["error"] == "Conversion interrupted."
    retry = upload(client, data).json()
    assert retry == receipt
    assert client.get(get_url).json()["status"] == "done"


def test_interrupted_job_on_restart(local_app):
    with signed_client(local_app):
        with Session(local_app.state.engine) as db:
            job = Job(digest="test", source_path="source.wav", status="processing")
            job_id = job.id
            db.add(Lecture(owner_id=OWNER, job_id=job_id, title="restart", type="lecture", language="auto"))
            db.add(job)
            db.commit()
    with signed_client(local_app) as browser:
        assert browser.get("/api/jobs/" + job_id).json()["status"] == "failed"


def test_concurrent_claims_share_one_job(client, local_app):
    root = local_app.state.settings.upload_dir
    def claim(i):
        return register_upload(local_app.state.engine, root / f"input-{i}.wav", root,
                               "same-hash", "Week one", "lecture", "auto", OWNER)
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(claim, range(4)))
    assert sum(schedule for _, _, schedule in results) == 1
    assert len({receipt.lecture_id for receipt, _, _ in results}) == 1


def test_options_and_unknown_ids(client):
    config = client.get("/api/uploads/options").json()
    assert config["max_bytes"] == 1048576 and ".mkv" in config["extensions"]
    assert client.get("/api/jobs/missing").status_code == 404
    assert client.get("/api/lectures/missing").status_code == 404


def test_exact_chunk_boundary_and_settings():
    assert list(chunk_ranges(3 * RATE, 2, 1)) == [(0, 2 * RATE), (RATE, 3 * RATE)]
    with pytest.raises(ValidationError, match="OVERLAP_SECONDS"):
        Settings(_env_file=None, chunk_seconds=2, overlap_seconds=2)
