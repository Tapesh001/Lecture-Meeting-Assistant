# F1 source notebook

Complete files added or changed for Upload & Media Processing. Paths start at your provided workspace folder.

## lecturelens/.env.example

````text
# Copy to .env at the project root. Use model IDs from your Google account.
# Only GEMINI_API_KEY and FAST_MODEL are needed for the optional F0 smoke test.
GEMINI_API_KEY=
STT_MODEL=
LLM_MODEL=
FAST_MODEL=
VISION_MODEL=
TTS_MODEL=

# F1 media settings. The size limit is in MiB (1024 x 1024 bytes).
MAX_UPLOAD_MB=250
CHUNK_SECONDS=600
OVERLAP_SECONDS=5
````

## lecturelens/PROGRESS.md

````markdown
# LectureLens progress

- [x] F0 — Setup
- [x] F1 — Upload & Media Processing
- [ ] F2 — Live Recording in the Browser
- [ ] F3 — YouTube Link Input
- [ ] F4 — Transcription
- [ ] F5 — Smart Notes & Summary
- [ ] F6 — Slide & Visual Understanding
- [ ] F7 — Study Tools
- [ ] F8 — Chat With the Lecture
- [ ] F9 — Listen Mode
- [ ] F10 — Translation
- [ ] F11 — Library & Accounts
- [ ] F12 — Export & Share
- [ ] F13 — Polish & Deploy
````

## lecturelens/README.md

````markdown
<p align="center"><img src="frontend/public/signal.svg" width="100%" alt="LectureLens — AI lecture and meeting assistant"></p>

# LectureLens

A student-built workspace for revisiting the moment a lecturer explained a concept or a team made a decision. The planned multimodal pipeline connects speech, slide visuals, and generated notes through timestamps.

**Current milestone · F1 — Upload & Media Processing**

Drop a lecture or meeting recording into the [local upload page](http://127.0.0.1:3000/new). Watch the transfer, then follow the processing job until the audio is ready. F1 runs entirely on your laptop.

[Quick start](#quick-start) · [Gemini setup](#try-your-fast-model) · [Offline tests](#verify-the-setup) · [Feature checklist](PROGRESS.md) · [Full specification](SPEC.md) · [F0 file-by-file source](docs/F0-source.md)

## Upload a recording

1. Install ffmpeg and ffprobe, start both servers, then choose **Upload a recording** on the homepage.
2. Drop one MP3, WAV, M4A, MP4, WebM, or MKV file. Edit its title, recording type, and language preference. Auto-detect saves a preference for transcription in F4.
3. Choose **Upload recording**. A valid recording reaches **Media ready** and shows its duration and chunk count. Refresh the processing page to resume polling.
4. Upload the same file again. Its SHA-256 fingerprint identifies the existing processing job. A different title, type, or language creates a separate lecture entry sharing that audio.

| Root `.env` setting | Default | Effect |
| --- | --- | --- |
| `MAX_UPLOAD_MB` | 250 | Maximum source size in MiB, enforced while receiving the file |
| `CHUNK_SECONDS` | 600 | Maximum audio length per chunk |
| `OVERLAP_SECONDS` | 5 | Audio shared by consecutive chunks, smaller than the chunk length |

Restart FastAPI after editing settings. To test overlap quickly, set the last two values to 10 and 2, then upload a fresh 19-second recording. Its three chunks cover 0–10, 8–18, and 16–19 seconds. Existing completed jobs keep their prepared chunks.

The browser streams each upload directly to the loopback API on port 8000. Use the frontend at port 3000. Run one backend worker for this local milestone. SQLite stores lecture metadata and each job’s status, duration, and relative file paths. The original, mono 16 kHz WAV, and chunks live under the ignored `uploads/` directory. A short recording uses its normalized audio as its only chunk. After a backend restart, resubmitting an interrupted recording retries its job.

**Local API** · `GET /api/uploads/options` returns the current limit and formats. `POST /api/uploads` accepts the raw file body with a percent-encoded `X-File-Name` header, optional percent-encoded `X-Title`, and `kind` / `language` query parameters. The 202 receipt carries the IDs for `GET /api/jobs/{job_id}` and `GET /api/lectures/{lecture_id}`. [Complete F1 source changes](docs/F1-source.md)

## Quick start

Use Python 3.11+ and Node.js 22 LTS or newer. The commands below start at the repository root, the folder containing this README.

### Windows · PowerShell

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
npm.cmd --prefix frontend ci
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

In terminal one, start FastAPI.

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

In terminal two, start Next.js from the repository root.

```powershell
npm.cmd --prefix frontend run dev
```

### macOS and Linux

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
npm --prefix frontend ci
test -e .env || cp .env.example .env
(cd backend && ../.venv/bin/python -m uvicorn app.main:app --reload --port 8000)
```

In a second terminal at the repository root, run `npm --prefix frontend run dev`.

Open the [local workspace](http://127.0.0.1:3000). The connection card should read **Connected**. The browser requests `/health` on the frontend, which forwards it to FastAPI on port 8000. Open [API health](http://127.0.0.1:8000/health) to see the same response directly.

```json
{"status":"ok","service":"LectureLens"}
```

## Try your fast model

Edit the root `.env` on your machine. Set `GEMINI_API_KEY` and copy a text-generation model ID available to your Google account into `FAST_MODEL`. The other model slots can stay blank for F0. The backend passes the key directly to the native Google SDK, including keys in the `AQ.` format. The health check works with all six settings blank.

From the **backend** folder, run the following command to send one short greeting prompt. A successful call prints the model's reply. The SDK can retry a rate-limited call up to twice with exponential backoff.

```powershell
..\.venv\Scripts\python.exe -m scripts.smoke_fast_model
```

On macOS/Linux, run `../.venv/bin/python -m scripts.smoke_fast_model`. Model availability depends on your account. [Google Gen AI SDK](https://googleapis.github.io/python-genai/) · [Google AI Studio](https://aistudio.google.com/)

## Install ffmpeg

F1 uses both `ffmpeg` and `ffprobe`. Run the command for your OS, then open a fresh terminal.

| Platform | Install command |
| --- | --- |
| Windows | `winget install --id Gyan.FFmpeg -e` |
| macOS with Homebrew | `brew install ffmpeg` |
| Ubuntu / Debian | `sudo apt update && sudo apt install ffmpeg` |
| Other Linux distributions | Choose a build for your distribution from [FFmpeg downloads](https://ffmpeg.org/download.html). |

Verify both executables with `ffmpeg -version` and `ffprobe -version`.

## Verify the setup

From the **backend** folder, run `..\.venv\Scripts\python.exe -m pytest -q` (macOS/Linux: `../.venv/bin/python -m pytest -q`). With ffmpeg and ffprobe on PATH, expect **26 passed**. The tests use a mock Gemini client, synthetic recordings, and a temporary SQLite database. They run offline.

| Try this | Expected result |
| --- | --- |
| Start both servers and open the homepage | The status changes to Connected and displays the check time. |
| Stop FastAPI, then select **Check connection** | The homepage displays Offline and tells you which port to start. Restart FastAPI and check again to recover. |
| Leave the key or fast model blank and run the smoke script | It names the missing setting and exits with code 1 before calling Google. |
| Use a configured model and key | The command prints a greeting. An exhausted quota produces a readable error after bounded retries. |

From the repository root, run `npm --prefix frontend run build` for a production build.

## Inside the repository

| Path | Purpose |
| --- | --- |
| [frontend/app](frontend/app) | Next.js App Router homepage, layout, and Tailwind styles |
| [frontend/components](frontend/components) | Live connection card and shadcn-style button |
| [backend/app](backend/app) | FastAPI entry point, typed settings, SQLite engine, and future feature modules |
| [backend/app/ai](backend/app/ai) | Provider client and the fast text-generation capability |
| [backend/scripts](backend/scripts) · [backend/tests](backend/tests) | Optional live smoke test and offline tests |
| `uploads/` | Private local media directory, excluded from Git |

## Roadmap

| Milestones | Planned outcome |
| --- | --- |
| **F0 · Setup** | Local workspace, backend health, and Gemini connectivity |
| **F1–F3 · Capture** | File upload, consent-based live recording, and YouTube input |
| **F4–F6 · Understand** | Synchronized transcripts, timestamped notes, and slide understanding |
| **F7–F10 · Study** | Practice questions, flashcards, grounded chat, audio summaries, and translation |
| **F11–F13 · Organize and share** | Private accounts, a lecture library, exports, and deployment |

Each milestone has its own laptop test before development moves on. [Progress checklist](PROGRESS.md) · [Complete product plan](SPEC.md)
````

## lecturelens/backend/app/config.py

````python
from pathlib import Path

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    # An absolute path lets scripts and the API share one private .env.
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env", env_file_encoding="utf-8", extra="ignore"
    )
    gemini_api_key: SecretStr = SecretStr("")
    stt_model: str = ""
    llm_model: str = ""
    fast_model: str = ""
    vision_model: str = ""
    tts_model: str = ""
    max_upload_mb: int = Field(default=250, gt=0)
    chunk_seconds: int = Field(default=600, gt=0)
    overlap_seconds: int = Field(default=5, ge=0)
    upload_dir: Path = PROJECT_ROOT / "uploads"

    @model_validator(mode="after")
    def validate_media_settings(self):
        if self.overlap_seconds >= self.chunk_seconds:
            raise ValueError("OVERLAP_SECONDS must be smaller than CHUNK_SECONDS.")
        self.upload_dir = (PROJECT_ROOT / self.upload_dir).resolve()
        return self
````

## lecturelens/backend/app/db.py

````python
from pathlib import Path

from sqlmodel import create_engine

from app.config import PROJECT_ROOT


def open_database(path: Path):
    # A request and its background task use separate sessions and threads.
    return create_engine(f"sqlite:///{path.as_posix()}", connect_args={
        "check_same_thread": False, "timeout": 30,
    })


engine = open_database(PROJECT_ROOT / "lecturelens.db")
````

## lecturelens/backend/app/main.py

````python
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import SQLModel, Session, select

from app.config import Settings
from app.db import engine
from app.models import Job
from app.routes import jobs, lectures, uploads


def create_app(settings: Settings, database=engine) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        settings.upload_dir.mkdir(parents=True, exist_ok=True)
        SQLModel.metadata.create_all(database)
        # The local app runs one API process. Its previous background tasks cannot survive a restart.
        with Session(database) as db:
            interrupted = db.exec(select(Job).where(Job.status.in_(["queued", "processing"]))).all()
            for job in interrupted:
                job.status = "failed"
                job.step = "Interrupted"
                job.error = "The backend restarted. Upload this recording again to retry."
                db.add(job)
            db.commit()
        yield

    app = FastAPI(title="LectureLens", version="0.2.0", lifespan=lifespan)
    app.state.settings = settings
    app.state.engine = database
    # Send large files straight to the local API so Next.js does not buffer the upload.
    app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
                       allow_methods=["GET", "POST"], allow_headers=["Content-Type", "X-File-Name", "X-Title"])
    app.include_router(uploads.router)
    app.include_router(jobs.router)
    app.include_router(lectures.router)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "service": "LectureLens"}

    return app


app = create_app(Settings())
````

## lecturelens/backend/app/models.py

````python
from uuid import uuid4

from sqlmodel import Field, SQLModel


def new_id() -> str:
    return uuid4().hex


class Job(SQLModel, table=True):
    # Identical recordings share one processing job and one set of files.
    id: str = Field(default_factory=new_id, primary_key=True)
    digest: str = Field(unique=True, index=True)
    source_path: str
    audio_path: str | None = None
    status: str = "queued"
    step: str = "Queued"
    percent: int = 0
    error: str | None = None
    duration_seconds: float | None = None
    chunk_count: int = 0


class Lecture(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    job_id: str = Field(foreign_key="job.id", index=True)
    title: str
    type: str
    language: str


class AudioChunk(SQLModel, table=True):
    job_id: str = Field(foreign_key="job.id", primary_key=True)
    number: int = Field(primary_key=True)
    path: str
    start_seconds: float
    end_seconds: float


class JobView(SQLModel):
    id: str
    status: str
    step: str
    percent: int
    error: str | None
    duration_seconds: float | None
    chunk_count: int


class UploadReceipt(SQLModel):
    lecture_id: str
    job_id: str
    reused: bool


class LectureView(SQLModel):
    id: str
    title: str
    type: str
    language: str
    job_id: str
    status: str
    duration_seconds: float | None
````

## lecturelens/backend/app/pipeline/media.py

````python
import json
from contextlib import suppress
import math
import subprocess
import wave
from pathlib import Path

from sqlalchemy.engine import Engine
from sqlmodel import Session

from app.config import Settings
from app.models import AudioChunk, Job

FORMATS = {
    ".mp3": "mp3", ".wav": "wav", ".m4a": "mov", ".mp4": "mov",
    ".webm": "matroska", ".mkv": "matroska",
}
RATE = 16000


class MediaError(Exception):
    """A short error that can be displayed without exposing private paths."""


class InvalidMedia(MediaError):
    pass


def run_tool(args: list[str], timeout: int):
    try:
        return subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True,
                              timeout=timeout, check=True)
    except FileNotFoundError:
        raise MediaError(f"Install {args[0]} and restart the backend.") from None
    except subprocess.TimeoutExpired:
        raise MediaError(f"{args[0]} timed out while reading the recording.") from None
    except subprocess.CalledProcessError:
        raise InvalidMedia("The recording could not be read. Check the file type and audio track.") from None


def input_options():
    # Only accept self-contained local media containers.
    return ["-protocol_whitelist", "file", "-format_whitelist",
            "wav,mp3,mov,mp4,m4a,3gp,3g2,mj2,matroska,webm"]


def validate_recording(source: Path):
    result = run_tool(["ffprobe", "-v", "error", *input_options(), "-show_entries",
                       "format=format_name:stream=codec_type", "-of", "json", str(source)], 30)
    info = json.loads(result.stdout)
    formats = info.get("format", {}).get("format_name", "").split(",")
    if FORMATS[source.suffix] not in formats:
        raise InvalidMedia("The file contents do not match the filename extension.")
    if not any(s["codec_type"] == "audio" for s in info.get("streams", [])):
        raise InvalidMedia("This recording has no audio track.")


def update_progress(db: Session, job: Job, step: str, percent: int):
    job.step = step
    job.percent = percent
    db.add(job)
    db.commit()


def chunk_ranges(frames: int, seconds: int, overlap: int):
    # Work in samples so overlaps never accumulate rounding errors.
    start = 0
    while start < frames:
        end = min(start + seconds * RATE, frames)
        yield start, end
        if end == frames:
            break
        start = end - overlap * RATE


def process_media(engine: Engine, settings: Settings, job_id: str):
    with Session(engine, expire_on_commit=False) as db:
        job = db.get(Job, job_id)
        if job is None or job.status != "queued":
            return
        source = settings.upload_dir / job.source_path
        audio = source.with_name("audio.wav")
        chunks = []
        try:
            job.status = "processing"
            update_progress(db, job, "Extracting mono audio", 10)
            run_tool(["ffmpeg", "-v", "error", "-nostdin", "-y", "-xerror", *input_options(),
                      "-i", str(source), "-map", "0:a:0", "-vn", "-ac", "1", "-ar",
                      str(RATE), "-c:a", "pcm_s16le", str(audio)], 7200)
            with wave.open(str(audio), "rb") as wav:
                frames = wav.getnframes()
            if frames == 0:
                raise InvalidMedia("The audio track is empty.")

            update_progress(db, job, "Splitting audio", 60)
            ranges = list(chunk_ranges(frames, settings.chunk_seconds, settings.overlap_seconds))
            for index, (start, end) in enumerate(ranges):
                path = audio
                if len(ranges) > 1:
                    path = source.with_name(f"chunk-{index:04d}.wav")
                    run_tool(["ffmpeg", "-v", "error", "-nostdin", "-y", "-ss", str(start / RATE),
                              "-i", str(audio), "-t", str((end - start) / RATE),
                              "-c:a", "pcm_s16le", str(path)], 600)
                chunks.append(AudioChunk(job_id=job_id, number=index, start_seconds=start / RATE,
                                         end_seconds=end / RATE, path=path.relative_to(settings.upload_dir).as_posix()))
                update_progress(db, job, f"Preparing chunk {index + 1} of {len(ranges)}",
                                60 + math.floor(35 * (index + 1) / len(ranges)))

            # Publish chunk records and the terminal state together.
            db.add_all(chunks)
            job.duration_seconds = frames / RATE
            job.audio_path = audio.relative_to(settings.upload_dir).as_posix()
            job.chunk_count = len(chunks)
            job.status = "done"
            update_progress(db, job, "Media ready", 100)
        except Exception as exc:
            db.rollback()
            job.status = "failed"
            job.error = str(exc) if isinstance(exc, MediaError) else "Media processing failed. Check free disk space and retry."
            # Keep the source for retry. The server generated every output name.
            with suppress(OSError):
                audio.unlink(missing_ok=True)
                for path in source.parent.glob("chunk-*.wav"):
                    path.unlink(missing_ok=True)
            update_progress(db, job, "Processing failed", job.percent)
````

## lecturelens/backend/app/routes/jobs.py

````python
from fastapi import APIRouter, HTTPException, Request
from sqlmodel import Session

from app.models import Job, JobView

router = APIRouter()


@router.get("/api/jobs/{job_id}", response_model=JobView)
def get_job(job_id: str, request: Request):
    with Session(request.app.state.engine) as db:
        job = db.get(Job, job_id)
        if job is None:
            raise HTTPException(404, "Job not found.")
        return JobView.model_validate(job)
````

## lecturelens/backend/app/routes/lectures.py

````python
from fastapi import APIRouter, HTTPException, Request
from sqlmodel import Session

from app.models import Job, Lecture, LectureView

router = APIRouter()


@router.get("/api/lectures/{lecture_id}", response_model=LectureView)
def get_lecture(lecture_id: str, request: Request):
    with Session(request.app.state.engine) as db:
        lecture = db.get(Lecture, lecture_id)
        if lecture is None:
            raise HTTPException(404, "Lecture not found.")
        job = db.get(Job, lecture.job_id)
        return LectureView(**lecture.model_dump(), status=job.status,
                           duration_seconds=job.duration_seconds)
````

## lecturelens/backend/app/routes/uploads.py

````python
import hashlib
import re
from pathlib import Path
from tempfile import mkdtemp
from typing import Literal
from urllib.parse import unquote

from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, Request
from sqlalchemy import text
from starlette.concurrency import run_in_threadpool
from sqlmodel import Session, select

from app.models import Job, Lecture, UploadReceipt
from app.pipeline.media import FORMATS, InvalidMedia, MediaError, process_media, validate_recording

router = APIRouter()


@router.get("/api/uploads/options")
def upload_options(request: Request):
    return {"extensions": list(FORMATS), "max_bytes": request.app.state.settings.max_upload_mb * 1024**2}


def clean_label(value: str) -> str:
    return re.sub(r"[\x00-\x1f\x7f]", "", unquote(value)).strip()


def register_upload(engine, path: Path, root: Path, digest: str, title: str, kind: str, language: str):
    with Session(engine, expire_on_commit=False) as db:
        # Serialize the short lookup/insert so racing uploads share a single worker.
        db.execute(text("BEGIN IMMEDIATE"))
        job = db.exec(select(Job).where(Job.digest == digest)).first()
        keep_file = job is None
        schedule = keep_file or job.status == "failed"
        if job is None:
            job = Job(digest=digest, source_path=path.relative_to(root).as_posix())
            db.add(job)
            db.flush()
        elif schedule:
            job.status, job.step, job.percent, job.error = "queued", "Queued", 0, None
            db.add(job)

        lecture = db.exec(select(Lecture).where(Lecture.job_id == job.id, Lecture.title == title,
                                                Lecture.type == kind, Lecture.language == language)).first()
        if lecture is None:
            lecture = Lecture(job_id=job.id, title=title, type=kind, language=language)
            db.add(lecture)
        db.commit()
        return UploadReceipt(lecture_id=lecture.id, job_id=job.id, reused=not schedule), keep_file, schedule


@router.post("/api/uploads", status_code=202, response_model=UploadReceipt)
async def upload(request: Request, background: BackgroundTasks, x_file_name: str = Header(max_length=3000),
                 x_title: str = Header(default="", max_length=3000),
                 kind: Literal["lecture", "meeting"] = "lecture",
                 language: Literal["auto", "en", "hi", "hinglish"] = "auto"):
    settings = request.app.state.settings
    engine = request.app.state.engine
    filename = Path(clean_label(x_file_name).replace("\\", "/")).name
    extension = Path(filename).suffix.lower()
    if extension not in FORMATS:
        raise HTTPException(415, "Choose an MP3, WAV, M4A, MP4, WebM, or MKV recording.")
    title = clean_label(x_title) or Path(filename).stem[:160]
    if len(title) > 160:
        raise HTTPException(422, "Use a title of 160 characters or fewer.")
    limit = settings.max_upload_mb * 1024**2
    too_large = f"The recording exceeds the {settings.max_upload_mb} MiB limit."
    length = request.headers.get("content-length")
    if length and length.isdecimal() and int(length) > limit:
        raise HTTPException(413, too_large)

    folder = Path(mkdtemp(dir=settings.upload_dir, prefix="media-"))
    path = folder / ("source" + extension)
    keep = False
    try:
        digest = hashlib.sha256()
        size = 0
        with path.open("xb") as output:
            async for block in request.stream():
                size += len(block)
                if size > limit:
                    raise HTTPException(413, too_large)
                digest.update(block)
                await run_in_threadpool(output.write, block)
        if size == 0:
            raise HTTPException(400, "The recording is empty.")

        await run_in_threadpool(validate_recording, path)
        receipt, keep, schedule = await run_in_threadpool(
            register_upload, engine, path, settings.upload_dir, digest.hexdigest(), title, kind, language)
        if schedule:
            background.add_task(process_media, engine, settings, receipt.job_id)
        return receipt
    except InvalidMedia as exc:
        raise HTTPException(415, str(exc)) from None
    except MediaError as exc:
        raise HTTPException(503, str(exc)) from None
    finally:
        if not keep:
            path.unlink(missing_ok=True)
            folder.rmdir()
````

## lecturelens/backend/tests/test_setup.py

````python
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from google.genai import errors

from app.ai.client import AIError
from app.ai.llm import generate_fast_reply
from app.config import Settings
from app.db import open_database
from app.main import create_app
from scripts import smoke_fast_model


@pytest.fixture
def settings():
    # Explicit test values keep real credentials and .env out of these tests.
    return Settings(_env_file=None, gemini_api_key="AQ.test-only", fast_model="test-model")


def test_health_works_without_gemini(tmp_path):
    app = create_app(Settings(_env_file=None, upload_dir=tmp_path), open_database(tmp_path / "test.db"))
    with patch("app.ai.client.genai.Client") as sdk, TestClient(app) as browser:
        response = browser.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok", "service": "LectureLens"}
        sdk.assert_not_called()


def test_reads_model_roles_from_env_file(tmp_path, monkeypatch):
    roles = ["STT_MODEL", "LLM_MODEL", "FAST_MODEL", "VISION_MODEL", "TTS_MODEL"]
    lines = []
    for role in roles:
        monkeypatch.delenv(role, raising=False)
        lines.append(f"{role}=test-{role}")
    env = tmp_path / ".env"
    env.write_text("\n".join(lines), encoding="utf-8")
    config = Settings(_env_file=env)
    for role in roles:
        assert getattr(config, role.lower()) == f"test-{role}"


@pytest.mark.parametrize("field", ["fast_model", "gemini_api_key"])
def test_missing_settings_fail_before_network(field):
    values = {"fast_model": "test-model", "gemini_api_key": "AQ.test-only"}
    values[field] = " "
    with patch("app.ai.client.genai.Client") as sdk, pytest.raises(AIError, match=field.upper()):
        generate_fast_reply("Hello", Settings(_env_file=None, **values))
    sdk.assert_not_called()


def test_smoke_prints_model_reply_and_configures_retries(settings, capsys):
    with patch.object(smoke_fast_model, "Settings", return_value=settings), patch("app.ai.client.genai.Client") as sdk:
        client = sdk.return_value.__enter__.return_value
        client.models.generate_content.return_value.text = " Welcome! "
        assert smoke_fast_model.main() == 0
        assert capsys.readouterr().out == "Welcome!\n"
        assert sdk.call_args.kwargs["api_key"] == "AQ.test-only"
        retry = sdk.call_args.kwargs["http_options"].retry_options
        assert retry.attempts == 3 and retry.http_status_codes == [429]
        assert client.models.generate_content.call_args.kwargs["model"] == settings.fast_model


def test_empty_reply(settings):
    with patch("app.ai.client.genai.Client") as sdk:
        sdk.return_value.__enter__.return_value.models.generate_content.return_value.text = None
        with pytest.raises(AIError, match="no text"):
            generate_fast_reply("Hi", settings)


def test_quota_error_hides_raw_provider_message(settings):
    error = errors.ClientError(429, {"error": {"message": "private request details"}})
    with patch("app.ai.client.genai.Client") as sdk:
        sdk.return_value.__enter__.return_value.models.generate_content.side_effect = error
        with pytest.raises(AIError, match="quota") as result:
            generate_fast_reply("Hi", settings)
    assert "private" not in str(result.value)


def test_smoke_handles_unexpected_errors(capsys):
    with patch.object(smoke_fast_model, "generate_fast_reply", side_effect=RuntimeError("private")):
        assert smoke_fast_model.main() == 1
    output = capsys.readouterr()
    assert "Check your network" in output.err and "private" not in output.err
    assert output.out == ""
````

## lecturelens/backend/tests/test_uploads.py

````python
import io
import subprocess
import wave
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient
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
    with TestClient(local_app) as browser:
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
    with TestClient(local_app):
        with Session(local_app.state.engine) as db:
            job = Job(digest="test", source_path="source.wav", status="processing")
            job_id = job.id
            db.add(job)
            db.commit()
    with TestClient(local_app) as browser:
        assert browser.get("/api/jobs/" + job_id).json()["status"] == "failed"


def test_concurrent_claims_share_one_job(client, local_app):
    root = local_app.state.settings.upload_dir
    def claim(i):
        return register_upload(local_app.state.engine, root / f"input-{i}.wav", root,
                               "same-hash", "Week one", "lecture", "auto")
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
````

## lecturelens/frontend/app/globals.css

````css
@import "tailwindcss";

:root { color-scheme: light; font-family: "Segoe UI", system-ui, sans-serif; color: #1f213a; background: #f5f6fa; }
* { box-sizing: border-box; }
body { margin: 0; }
.shell { width: min(1100px, calc(100% - 3rem)); margin-inline: auto; }
header { background: white; border-bottom: 1px solid #dfe1ea; }
.mast, .brand, .local, .eyebrow, .panel-heading, .service-line, .status, footer { display: flex; align-items: center; }
.mast, .service-line, footer { justify-content: space-between; }
.mast { min-height: 72px; gap: 1rem; }
.brand { gap: 10px; font-weight: 750; font-size: 1.35rem; letter-spacing: -.05em; }
.logo, .tile { display: grid; place-items: center; border-radius: 10px; }
.logo { width: 36px; height: 36px; color: white; background: #5143c1; }
.local { gap: 8px; font-size: .9rem; color: #565971; }
.hero { position: relative; isolation: isolate; overflow: hidden; margin: 2.5rem 0 1.5rem; padding: clamp(2rem, 5vw, 4rem); border-radius: 18px; background: #171931; color: white; }
.signal { position: absolute; inset: 0 0 0 50%; z-index: -1; background: url("/signal.svg") right center / auto 100% no-repeat; mask-image: linear-gradient(to right, transparent, black 22%); }
.hero-copy { max-width: 56%; }
.eyebrow { gap: 9px; color: #c6c2ff; font: 650 .78rem/1.4 ui-monospace, monospace; letter-spacing: .1em; }
.eyebrow span { width: 19px; height: 2px; background: #b9adff; }
h1 { font-size: clamp(2.2rem, 4.5vw, 3.75rem); line-height: 1.05; letter-spacing: -.06em; font-weight: 650; margin: 1rem 0; }
.hero-copy > p:not(.eyebrow) { color: #dcdaea; line-height: 1.6; max-width: 33rem; }
.new-recording { display: inline-block; margin-top: 1.2rem; padding: .65rem 1rem; color: #242044; background: #eeeaff; border-radius: .5rem; font-weight: 650; }
.new-recording:hover { background: white; }
.intake { padding-block: 2rem 4rem; }
.intake nav, .intro, .format-note { color: #575b72; }
.intake nav { font-size: .9rem; }
.intake nav a { text-decoration: underline; text-underline-offset: 3px; }
.intake h1 { font-size: clamp(2.2rem, 5vw, 3.4rem); }
.intake-panels { margin-top: 1.75rem; }
.upload-fields { display: grid; gap: 1.05rem; min-width: 0; }
.upload-fields button[type=submit] { justify-self: start; }
.drop-zone { display: grid; justify-items: center; gap: .4rem; width: 100%; padding: 2rem 1rem; border: 2px dashed #a59ae0; border-radius: 12px; background: #f7f5ff; color: #493ba5; }
.drop-zone strong { overflow-wrap: anywhere; }
.drop-zone span, .format-note { font-size: .875rem; }
.drop-zone.dragging, .drop-zone:hover:enabled { background: #eae6ff; border-color: #6454c5; }
.drop-zone:disabled { opacity: .65; }
.field-pair { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1rem; }
.upload-fields label { display: grid; gap: .4rem; font-size: .9rem; font-weight: 600; }
.upload-fields :is(input,select):not([hidden]) { width: 100%; min-width: 0; padding: .65rem .75rem; border: 1px solid #c4c6d3; border-radius: 7px; background: white; font-size: 1rem; font-weight: 400; }
.meter { margin: 1rem 0; }
.meter > div { display: flex; justify-content: space-between; font-size: .9rem; }
.meter progress { width: 100%; height: .6rem; accent-color: #5a46bf; }
.job-state { font-weight: 600; }
.job-badge { margin-left: auto; text-transform: capitalize; }
.pipeline-card .panel-heading { flex-wrap: wrap; }
.panel p.notice { background: #fff0ec; color: #833d2c; border-radius: 8px; padding: .8rem; }
@media (max-width: 380px) { .field-pair { grid-template-columns: 1fr; } }
.panels { display: grid; grid-template-columns: 1.07fr 1fr; gap: 1.5rem; align-items: start; }
.panel { background: white; padding: clamp(1.25rem, 3vw, 2rem); border: 1px solid #dfe1e9; border-radius: 15px; }
.panel-heading { gap: .85rem; margin-bottom: 1.35rem; }
h2 { font-size: 1.28rem; font-weight: 680; letter-spacing: -.035em; }
.tile { width: 40px; height: 40px; background: #eeebff; color: #5944bb; }
.mint { color: #256859; background: #e1f2ed; }
.service-line { gap: .7rem; padding-block: .85rem; border-bottom: 1px solid #e7e8ee; }
.status { padding: .25rem .65rem; gap: .4rem; border-radius: 999px; font-size: .875rem; font-weight: 600; background: #eeedf5; color: #4b4760; }
.status i { width: .45rem; height: .45rem; border-radius: 50%; background: currentColor; }
.online { background: #ddf5ea; color: #186449; }
.offline { background: #fce8e4; color: #9f3a26; }
.metrics { display: grid; grid-template-columns: repeat(2, 1fr); gap: 1rem; margin: 1.15rem 0 1.4rem; }
dt, .guide p, .panel > p { color: #575b72; }
dt { font-size: .875rem; margin-bottom: .25rem; }
dd { font-variant-numeric: tabular-nums; }
code { font-size: .875rem; }
.panel > p, .guide p { margin-bottom: .9rem; }
details { border-bottom: 1px solid #e7e8ee; }
details:last-child { border: 0; }
summary { cursor: pointer; display: flex; align-items: center; justify-content: space-between; padding: 1rem 0; font-weight: 550; gap: .5rem; }
summary::-webkit-details-marker { display: none; }
details[open] summary svg { transform: rotate(180deg); }
pre { background: #f4f3f8; padding: .8rem; border-radius: 6px; margin-bottom: 1rem; white-space: pre-wrap; overflow-wrap: anywhere; }
button { cursor: pointer; }
:focus-visible { outline: 3px solid #7364df; outline-offset: 4px; }
footer { margin-top: 2rem; padding: 1.25rem 0; border-top: 1px solid #dfe1ea; color: #606379; font-size: .875rem; }
@media (max-width: 700px) {
  .shell { width: calc(100% - 2rem); }
  .hero { margin-top: 1.5rem; padding-bottom: 6rem; }
  .hero-copy { max-width: 100%; }
  .signal { inset: auto 0 0 0; height: 4.5rem; background-size: 190% auto; }
  .panels { grid-template-columns: minmax(0, 1fr); gap: 1rem; }
}
````

## lecturelens/frontend/app/new/page.tsx

````tsx
import { AudioLines, Laptop } from "lucide-react";
import { UploadForm } from "@/components/upload-form";

export default function NewRecording() {
  return <>
    <header><div className="shell mast">
      <a className="brand" href="/" aria-label="LectureLens home"><span className="logo"><AudioLines /></span>LectureLens</a>
      <span className="local"><Laptop size={17} />Local workspace</span>
    </div></header>
    <main className="shell intake">
      <nav aria-label="Breadcrumb"><a href="/">Workspace</a> / New recording</nav>
      <h1>Upload a recording</h1>
      <p className="intro">Add a lecture or meeting to prepare its audio on your computer.</p>
      <UploadForm />
    </main>
  </>;
}
````

## lecturelens/frontend/app/page.tsx

````tsx
import { AudioLines, BookOpen, ChevronDown, Laptop } from "lucide-react";
import { HealthCard } from "@/components/health-card";

const guide = [
  ["Start the backend", "From the backend folder, run this in PowerShell after installing the dependencies.", String.raw`..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload`],
  ["Start the frontend", "In a second terminal, open the frontend folder and start Next.js.", "npm.cmd run dev"],
  ["Test your Gemini model", "Set GEMINI_API_KEY and FAST_MODEL in the root .env, then run this from backend. This makes a real API call.", String.raw`..\.venv\Scripts\python.exe -m scripts.smoke_fast_model`],
];

export default function Home() {
  return (
    <>
      <header><div className="shell mast">
        <a className="brand" href="/" aria-label="LectureLens home"><span className="logo"><AudioLines /></span>LectureLens</a>
        <span className="local"><Laptop size={17} />Local workspace</span>
      </div></header>
      <main className="shell">
        <div className="hero">
          <div className="signal" aria-hidden="true" />
          <div className="hero-copy">
            <p className="eyebrow"><span />AI LECTURE &amp; MEETING ASSISTANT</p>
            <h1>Workspace overview</h1>
            <p>Bring in a lecture or meeting recording to prepare its audio for your workspace.</p>
            <a href="/new" className="new-recording">Upload a recording</a>
          </div>
        </div>
        <div className="panels">
          <HealthCard />
          <section className="panel" aria-labelledby="guide-title">
            <div className="panel-heading"><span className="tile mint"><BookOpen size={22}/></span><h2 id="guide-title">Setup guide</h2></div>
            <div className="guide">{guide.map(([title, help, command]) => (
              <details key={title}><summary>{title}<ChevronDown size={16}/></summary><p>{help}</p><pre><code>{command}</code></pre></details>
            ))}</div>
          </section>
        </div>
      </main>
      <footer className="shell"><span>LectureLens</span><span>Local workspace</span></footer>
    </>
  );
}
````

## lecturelens/frontend/components/upload-form.tsx

````tsx
"use client";

import { useEffect, useRef, useState } from "react";
import { Activity, FileAudio, Upload } from "lucide-react";
import { Button } from "@/components/ui/button";

type Options = { extensions: string[]; max_bytes: number };
type Receipt = { lecture_id: string; job_id: string; reused: boolean };
type Job = {
  status: "queued" | "processing" | "done" | "failed";
  step: string; percent: number; error: string | null;
  duration_seconds: number | null; chunk_count: number;
};
const api = "http://127.0.0.1:8000/api";

function Meter({ label, value }: { label: string; value: number }) {
  return <div className="meter">
    <div><span>{label}</span><strong>{value}%</strong></div>
    <progress aria-label={label} value={value} max={100} />
  </div>;
}

export function UploadForm() {
  const [options, setOptions] = useState<Options | null>(null);
  const [settingsAttempt, retrySettings] = useState(0);
  const [file, setFile] = useState<File | null>(null);
  const [title, setTitle] = useState("");
  const [kind, setKind] = useState("lecture");
  const [language, setLanguage] = useState("auto");
  const [dragging, setDragging] = useState(false);
  const [sending, setSending] = useState(false);
  const [sent, setSent] = useState(0);
  const [error, setError] = useState("");
  const [jobId, setJobId] = useState("");
  const [job, setJob] = useState<Job | null>(null);
  const [reused, setReused] = useState(false);
  const [pollError, setPollError] = useState("");
  const input = useRef<HTMLInputElement>(null);
  const transfer = useRef<XMLHttpRequest | null>(null);
  const busy = sending || Boolean(jobId && (!job || job.status === "processing" || job.status === "queued"));

  useEffect(() => {
    setJobId(new URLSearchParams(window.location.search).get("job") || "");
    return () => transfer.current?.abort();
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    fetch(api + "/uploads/options", { signal: controller.signal })
      .then(async res => {
        if (!res.ok) throw new Error();
        setOptions(await res.json());
        setError("");
      })
      .catch(() => { if (!controller.signal.aborted) setError("Start the backend on port 8000, then reload the upload settings."); });
    return () => controller.abort();
  }, [settingsAttempt]);

  useEffect(() => {
    if (!jobId) return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    async function poll() {
      try {
        const res = await fetch(api + "/jobs/" + encodeURIComponent(jobId), {
          cache: "no-store", signal: controller.signal,
        });
        if (res.status === 404) {
          setJobId("");
          setPollError("This job could not be found. Choose a recording to start again.");
          return;
        }
        if (!res.ok) throw new Error();
        const data: Job = await res.json();
        if (controller.signal.aborted) return;
        setJob(data);
        setPollError("");
        if (data.status === "done" || data.status === "failed") return;
      } catch {
        if (controller.signal.aborted) return;
        setPollError("Connection interrupted. Checking the job again shortly.");
      }
      timer = setTimeout(poll, 1200);
    }
    void poll();
    return () => { clearTimeout(timer); controller.abort(); };
  }, [jobId]);

  function clearProgress() {
    setJobId("");
    setJob(null);
    setSent(0);
    setReused(false);
    setPollError("");
    window.history.replaceState(null, "", window.location.pathname);
  }

  function selectFile(next?: File) {
    if (!next || !options || busy) return;
    clearProgress();
    setError("");
    setFile(null);
    const extension = next.name.match(/\.[^.]+$/)?.[0].toLowerCase() || "";
    if (!options.extensions.includes(extension)) return setError("Choose a supported audio or video file.");
    if (!next.size) return setError("The recording is empty.");
    if (next.size > options.max_bytes) return setError("This recording exceeds the displayed size limit.");
    setFile(next);
    setTitle(next.name.slice(0, -extension.length).slice(0, 160));
  }

  function upload() {
    if (!file || busy) return;
    clearProgress();
    setError("");
    setSending(true);
    const xhr = new XMLHttpRequest();
    transfer.current = xhr;
    xhr.open("POST", api + "/uploads?" + new URLSearchParams({ kind, language }));
    xhr.setRequestHeader("Content-Type", "application/octet-stream");
    xhr.setRequestHeader("X-File-Name", encodeURIComponent(file.name));
    xhr.setRequestHeader("X-Title", encodeURIComponent(title.trim()));
    xhr.responseType = "json";
    xhr.upload.onprogress = event => {
      if (event.lengthComputable) setSent(Math.round(100 * event.loaded / event.total));
    };
    xhr.onload = () => {
      if (xhr.status !== 202) {
        const detail = xhr.response?.detail;
        setError(typeof detail === "string" ? detail : "The upload was rejected. Check the recording and retry.");
        return;
      }
      const receipt: Receipt = xhr.response;
      setSent(100);
      setReused(receipt.reused);
      setJobId(receipt.job_id);
      window.history.replaceState(null, "", "?job=" + encodeURIComponent(receipt.job_id));
    };
    xhr.onerror = () => setError("Upload interrupted. Check the local API and try again.");
    xhr.onloadend = () => { transfer.current = null; setSending(false); };
    xhr.send(file);
  }

  return <div className="panels intake-panels">
    <form className="panel upload-fields" onSubmit={event => { event.preventDefault(); upload(); }}>
      <h2>Recording details</h2>
      <button type="button" className={`drop-zone ${dragging ? "dragging" : ""}`}
        disabled={busy || !options} onClick={() => input.current?.click()}
        onDragOver={event => { event.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={event => {
          event.preventDefault(); setDragging(false);
          if (event.dataTransfer.files.length !== 1) { setError("Choose one recording at a time."); return; }
          selectFile(event.dataTransfer.files[0]);
        }}>
        {file ? <FileAudio size={30}/> : <Upload size={30}/>}
        <strong>{file?.name || "Drop your recording here"}</strong>
        <span>{file ? "Choose a different file" : "or choose a file"}</span>
      </button>
      <input type="file" hidden ref={input} accept={options?.extensions.join(",")}
        onChange={event => { selectFile(event.target.files?.[0]); event.target.value = ""; }} />
      <p className="format-note">{options
        ? options.extensions.map(ext => ext.slice(1).toUpperCase()).join(" · ") + "  /  Up to " + options.max_bytes / 1048576 + " MiB"
        : "Loading upload settings…"}</p>
      <label>Title<input value={title} placeholder="Recording title" maxLength={160}
        disabled={busy} onChange={e => setTitle(e.target.value)} /></label>
      <div className="field-pair">
        <label>Recording type<select value={kind} disabled={busy} onChange={e => setKind(e.target.value)}>
          <option value="lecture">Lecture</option><option value="meeting">Meeting</option>
        </select></label>
        <label>Language<select value={language} disabled={busy} onChange={e => setLanguage(e.target.value)}>
          <option value="auto">Auto-detect</option><option value="en">English</option>
          <option value="hi">Hindi</option><option value="hinglish">Hinglish</option>
        </select></label>
      </div>
      {error && <p role="alert" className="notice">{error}</p>}
      {!options && error && <Button onClick={() => retrySettings(n => n + 1)}>Reload upload settings</Button>}
      <Button type="submit" disabled={!file || busy || !options}><Upload size={16}/>Upload recording</Button>
    </form>
    <section className="panel pipeline-card" aria-labelledby="progress-heading">
      <div className="panel-heading"><span className="tile mint"><Activity size={22}/></span>
        <h2 id="progress-heading">Processing status</h2>
        {job && <span className={`status job-badge ${job.status === "done" ? "online" : job.status === "failed" ? "offline" : ""}`}>{job.status}</span>}
      </div>
      <p className="job-state" role="status">{sending ? (sent === 100 ? "Validating recording" : "Uploading recording")
        : job?.step || (jobId ? "Checking job" : "Waiting for a recording")}</p>
      <Meter label="File transfer" value={jobId ? 100 : sent}/>
      <Meter label="Media processing" value={job?.percent || 0}/>
      {pollError && <p role="status" className="notice">{pollError}</p>}
      {job?.error && <p role="alert" className="notice">{job.error}</p>}
      {reused && <p className="format-note">Using the existing media job for this recording.</p>}
      {job?.status === "done" && <dl className="metrics">
        <div><dt>Duration</dt><dd>{Number(job.duration_seconds?.toFixed(2))} s</dd></div>
        <div><dt>Audio chunks</dt><dd>{job.chunk_count}</dd></div>
        <div><dt>Sample rate</dt><dd>16 kHz</dd></div><div><dt>Channels</dt><dd>Mono</dd></div>
      </dl>}
    </section>
  </div>;
}
````
