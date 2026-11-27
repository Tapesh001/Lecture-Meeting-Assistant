# F9 source notebook

Complete files added or changed for Listen Mode and verification.

## lecturelens/.env.example

````text
# Copy to .env at the project root. Use model IDs from your Google account.
# F0 smoke test and F3 YouTube links use GEMINI_API_KEY and FAST_MODEL.
# Choose a FAST_MODEL supporting video input and the Gemini Interactions API.
# F4 uses STT_MODEL with audio/video input and structured JSON output.
# F5 generates notes with LLM_MODEL. Long transcripts also use FAST_MODEL for summaries.
GEMINI_API_KEY=
STT_MODEL=
LLM_MODEL=
# F8 uses a Gemini text embedding model to retrieve evidence and LLM_MODEL to answer.
EMBEDDING_MODEL=
FAST_MODEL=
VISION_MODEL=
# F9 uses a Gemini model with speech output through the Interactions API.
TTS_MODEL=

# F1 media settings. The size limit is in MiB (1024 x 1024 bytes).
MAX_UPLOAD_MB=250
CHUNK_SECONDS=600
OVERLAP_SECONDS=5
# F6 also samples a video frame after this many seconds without a selected scene change.
SLIDE_INTERVAL_SECONDS=30
````

## lecturelens/PROGRESS.md

````markdown
# LectureLens progress

- [x] F0 — Setup
- [x] F1 — Upload & Media Processing
- [x] F2 — Live Recording in the Browser
- [x] F3 — YouTube Link Input
- [x] F4 — Transcription
- [x] F5 — Smart Notes & Summary
- [x] F6 — Slide & Visual Understanding
- [x] F7 — Study Tools
- [x] F8 — Chat With the Lecture
- [x] F9 — Listen Mode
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

**Current milestone · F9 — Listen Mode**

Open the [local recording studio](http://127.0.0.1:3000/new#record) to record, pause, review, and upload a take. You can also drop a lecture or meeting file into the [upload page](http://127.0.0.1:3000/new). Capture and media processing run locally.

[Quick start](#quick-start) · [Gemini setup](#try-your-fast-model) · [Offline tests](#verify-the-setup) · [Feature checklist](PROGRESS.md) · [Full specification](SPEC.md) · [F0 file-by-file source](docs/F0-source.md)

## Listen to your notes

Open a lecture or meeting with saved notes and choose **Listen**. The summary is selected first. Choose a section and a voice, then select **Listen to section**. Use the audio player to pause or seek, change the speed from 0.75× to 2×, or choose **Download WAV** to keep the original-speed recording. **Read along** shows the text being spoken, including any meeting actions and slide readings attached to that section.

For Gemini narration, set `GEMINI_API_KEY` and `TTS_MODEL` in the root `.env` and restart the backend. Choose a speech model available to your account through the Gemini Interactions API. LectureLens sends the selected section in chunks. It caches completed audio under `uploads/narration` by text, voice and model, so replaying a section or retrying a partially completed request can reuse recordings.

If Gemini is unavailable or its quota is exhausted, the Listen panel switches to the browser’s speech engine. Available voices depend on the device. If autoplay is blocked, select **Play browser voice**. Browser narration supports playback only. **Retry Gemini audio** prepares a downloadable WAV once the service is available. [Complete F9 source changes](docs/F9-source.md) · [Gemini speech guide](https://ai.google.dev/gemini-api/docs/speech-generation)

## Chat with a lecture

Open a recording and choose **Chat**. Ask a question about its transcript, edited notes, or analyzed slides. Each grounded answer point includes a quote from a retrieved passage. Click the timestamp to seek in the player. An uploaded slide without a timestamp links to its image.

Set `GEMINI_API_KEY`, `LLM_MODEL`, and `EMBEDDING_MODEL` in the root `.env`, then restart FastAPI. Choose an embedding model available to your Gemini account. Chat sends the question and source passages to Gemini. The first question builds vectors for the lecture’s current material. SQLite caches those vectors for future questions. On subsequent requests, edits enter retrieval and superseded passages drop out.

Chat ranks passages from the open lecture and sends up to six matches to the answer model. When the material cannot answer a question, **Get a general explanation** requests a separate response labeled **Not from this lecture**. Conversations and their original citations survive a refresh. [Complete F8 source changes](docs/F8-source.md) · [Gemini embeddings guide](https://ai.google.dev/gemini-api/docs/embeddings)

## Study from a recording

Open a completed transcript and choose **Study**. Generate any of the four activities individually. Set `GEMINI_API_KEY` and `LLM_MODEL` in the project `.env` and restart FastAPI before generating. Long transcripts also use `FAST_MODEL` for cached chunk summaries.

| Activity | How to practice |
| --- | --- |
| Quiz | Choose 5, 10 or 20 questions and easy, medium or hard difficulty. Finish the quiz to see your score and explanations. **Review at** seeks to the cited transcript line. |
| Flashcards | Flip the card, choose **Know it** or **Don't know**, then move to another card or shuffle. SQLite saves your ratings for each lecture. Selecting an active rating again clears it. |
| Exam questions | Practice Indian university-style questions grouped by 2, 5 and 10 marks. Expand a model answer when ready to check your response. |
| Mind map | Expand and collapse topics and subtopics to explore how the lecture's ideas fit together. |

Activities use the saved transcript. Opening an existing set or retaking a quiz reuses the generated material. Editing the transcript makes **Update** available. Flashcards with identical fronts and backs keep their ratings after an update. [Complete F7 source changes](docs/F7-source.md)

## Read the slides alongside a recording

1. Set `GEMINI_API_KEY` and `VISION_MODEL` in the root `.env`. Choose a Gemini model available to your account that accepts images and structured JSON. Restart the API after changing settings.
2. Open the lecture page and select **Slides**. For a prepared local video, choose **Extract video slides**. FFmpeg selects scene changes and periodically samples quiet stretches. The default sampling interval is 30 seconds, configurable through `SLIDE_INTERVAL_SECONDS`. A perceptual hash and a colour comparison discard near-identical frames.
3. Choose **Upload images or PDF** to add PNG, JPEG, WebP, or a PDF deck to any recording. PDF pages appear in their original order. The gallery displays titles, text, bullets, visual descriptions and formulas. Click a preview to open the full image.
4. Video frames have recorded timestamps. To link an uploaded page, enter seconds or choose **Use player time → Save time**. Clear the field and save to unlink it. **Jump to** seeks the recording.
5. Under **Notes**, linked slides appear alongside the corresponding topic or meeting discussion. Your edited note text is preserved. Completed readings are cached, and **Retry analysis** resumes an interrupted source.

Slide extraction and PDF rendering run locally. Choosing extraction or upload sends the selected frame images to Gemini for analysis. [Complete F6 source changes](docs/F6-source.md)

## Turn a transcript into notes

1. Set `LLM_MODEL` in the root `.env` to a Gemini text model available to your account that supports structured JSON. Longer transcripts also need `FAST_MODEL`. Restart the API after changing these settings.
2. Open an existing lecture or meeting with a completed transcript. Choose **Notes → Generate notes**. This sends the saved text, including transcript corrections, to Gemini.
3. **Lecture** produces a 3–5 line TL;DR, timestamped topic notes, definitions, formulas rendered with KaTeX, examples, and points the teacher emphasized. **Meeting** produces an agenda, discussion, decisions, action items with owner and deadline, and open questions.
4. Choose a timestamp to seek in the player. Choose **Edit section** to correct a heading, points, or an action item. **Regenerate section** replaces only the selected section. After a transcript change, **Refresh all notes** asks before replacing saved edits.

Short transcripts go directly to `LLM_MODEL`. Above 24,000 serialized evidence characters, `FAST_MODEL` summarizes chunks first. Those summaries retain source line numbers and are cached in SQLite for retries and section regeneration. Empty transcripts skip generation. If generation fails, previous notes remain available. [Complete F5 source changes](docs/F5-source.md)

## Read and edit a transcript

1. Set `GEMINI_API_KEY` and `STT_MODEL` in the root `.env` using an audio/video model with structured output available to your account. Restart the backend. YouTube intake also uses `FAST_MODEL`.
2. On **New recording**, select Auto-detect, English, Hindi, or Hinglish. Submit your source. When processing finishes, choose **Open transcript → Generate transcript**. This sends the recording or linked video to Gemini and uses your quota.
3. Click a line to seek. Play the recording to see the current line highlight. Search for text or a speaker, use **Edit** to correct a line, or click a speaker's name to rename them throughout this lecture. Changes survive refresh.
4. Silent recordings show **No speech detected**. A failed generation can resume from saved chunks. Each lecture keeps its own edits even when several lectures share a recording.

YouTube uses its embedded player. When it reports a duration, the backend transcribes overlapping video windows. If the duration is unavailable, Gemini receives the whole link and its single-response limits apply. MP4 and WebM use the original video when playable. Other local formats use the prepared audio track. Bookmark the transcript URL to return directly to your lecture. [Complete F4 source changes](docs/F4-source.md)

## Upload a recording

### Add a public YouTube video

1. Set `GEMINI_API_KEY` and `FAST_MODEL` in the root `.env`. Choose a model available to your account that supports video input through the Gemini Interactions API. Restart FastAPI for settings changes to take effect.
2. Open the [YouTube input](http://127.0.0.1:3000/new#youtube), paste a public video link, and optionally enter your own lecture title. Watch links, short share links, Shorts, live-video links, and embeds all resolve to a single video ID.
3. Choose **Add YouTube video**. LectureLens sends the canonical URL as video input to Gemini. When processing succeeds, the status panel shows a suggested label and a link to the source. File upload and microphone processing continue to run locally.
4. If Gemini cannot read the video or your account lacks access or quota, choose **Upload my own recording**. Resubmitting a failed link retries the job. Resubmitting a successful link reuses the result, including after a refresh.

**Local API** · `POST /api/youtube` accepts a JSON object with `url` and optional `title`, `kind`, and `language`. Poll the returned job ID at `GET /api/jobs/{job_id}`. A linked job includes its canonical URL and, on success, a Gemini-generated label. SQLite stores these alongside the lecture and job metadata. [Google’s public YouTube input guide](https://ai.google.dev/gemini-api/docs/video-understanding#youtube) · [Complete F3 source changes](docs/F3-source.md)

### Record live

1. Choose **Record live** and tick **Make sure everyone being recorded has agreed.** Choose **Start recording** and allow the browser to use your microphone.
2. Speak and watch the input level. **Pause** freezes the timer. **Resume** continues the same take. **Stop recording** releases the microphone.
3. Listen to the preview, edit the title, type, or language, then choose **Upload recording**. The take stays in browser memory until you upload it. Closing or refreshing beforehand discards it.
4. The upload uses the same size limit, normalization, job polling, and cache as a file upload. Expect **Media ready** upon success.

The homepage features an original moving signal sculpture and a scroll-linked capture sequence. Pause the sculpture with its on-screen control. System reduced-motion settings present the static scene and skip decorative transitions. [Complete F2 source changes](docs/F2-source.md)

**Optional browser test** · With Chrome installed and both servers running, run the following from the project root. The test uses a synthetic microphone, saves a short local test recording, and checks pause/resume, permission denial, motion controls, and the mobile layout.

```powershell
.\.venv\Scripts\python.exe -m pip install playwright==1.65.2
.\.venv\Scripts\python.exe frontend\tests\recording_smoke.py
```

### Upload an existing file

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

From the **backend** folder, run `..\.venv\Scripts\python.exe -m pytest -q` (macOS/Linux: `../.venv/bin/python -m pytest -q`). With ffmpeg and ffprobe on PATH, expect **106 passed**. These tests cover lecture processing, study generation, chat, speech requests, cache reuse, note edits, retries and the Gemini SDK against a local server.

With Chrome and the optional Playwright dependency installed, run `.\.venv\Scripts\python.exe frontend\tests\transcript_smoke.py` from the project root while Next.js is running. A temporary API and simulated providers exercise playback, notes, WAV downloads, browser speech controls after a quota error, slides, study activities, chat citations, the general-explanation option and history isolation.

With the optional Chrome test setup above, run `.\.venv\Scripts\python.exe frontend\tests\youtube_smoke.py` from the project root to check the YouTube form and results using simulated API responses.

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

## lecturelens/backend/app/ai/tts.py

````python
import base64
import binascii
import io
import wave
from typing import Literal, get_args

from app.ai.client import AIError, create_client

Voice = Literal["Kore", "Puck", "Aoede", "Charon"]
VOICES = get_args(Voice)


def synthesize(settings, text: str, voice: Voice) -> bytes:
    model = settings.tts_model.strip()
    if not model:
        raise AIError("Set TTS_MODEL in the project .env and restart the backend.")
    try:
        with create_client(settings, timeout_ms=180000) as client:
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
````

## lecturelens/backend/app/main.py

````python
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import SQLModel, Session, select

from app.config import Settings
from app.db import engine
from app.models import ChatTurn, Job, Notebook, SlideSource, StudySet, Transcript
from app.routes import chat, jobs, lectures, listen, notes, slides, study, transcripts, uploads, youtube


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
                job.error = "The backend restarted. Submit the link or recording again to retry."
                db.add(job)
            for item in db.exec(select(Transcript).where(Transcript.status == "working")):
                item.status = "failed"
                item.error = "Transcription was interrupted. Generate again to resume."
            for book in db.exec(select(Notebook).where(Notebook.status == "working")):
                book.status = "failed"
                book.error = "Note generation was interrupted. Try generating again."
            for source in db.exec(select(SlideSource).where(SlideSource.status == "working")):
                source.status = "failed"
                source.error = "Slide analysis was interrupted. Retry to resume."
            for item in db.exec(select(StudySet).where(StudySet.status == "working")):
                item.status = "failed"
                item.error = "Study generation was interrupted. Generate again to retry."
            for turn in db.exec(select(ChatTurn).where(ChatTurn.status.in_(["working", "general_working"]))):
                turn.status = "missing" if turn.status == "general_working" else "failed"
                turn.error = "Chat was interrupted. Retry to continue."
            db.commit()
        yield

    app = FastAPI(title="LectureLens", version="0.9.0", lifespan=lifespan)
    app.state.settings = settings
    app.state.engine = database
    # Send large files straight to the local API so Next.js does not buffer the upload.
    app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
                       allow_methods=["GET", "POST", "PATCH"], allow_headers=["Content-Type", "X-File-Name", "X-Title"])
    app.include_router(uploads.router)
    app.include_router(youtube.router)
    app.include_router(jobs.router)
    app.include_router(lectures.router)
    app.include_router(transcripts.router)
    app.include_router(notes.router)
    app.include_router(slides.router)
    app.include_router(study.router)
    app.include_router(chat.router)
    app.include_router(listen.router)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "service": "LectureLens"}

    return app


app = create_app(Settings())
````

## lecturelens/backend/app/pipeline/listen.py

````python
import hashlib
import json
import re
import wave
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock

from app.ai.client import AIError
from app.ai.tts import synthesize

CHUNK_SIZE = 1600
part_locks = [Lock() for _ in range(32)]


def readings(sections):
    result = []
    for index, section in enumerate(sections):
        lines = list(section["points"])
        for item in section["actions"]:
            lines.append(f'{item["task"]}. Owner: {item["owner"]}. Deadline: {item["deadline"]}.')
        for slide in section.get("slides", []):
            reading = slide["reading"]
            lines.extend([reading["title"], reading["text"], *reading["bullets"], reading["visual"], *reading["formulas"]])
        if not any(line.strip() for line in lines):
            continue
        text = "\n".join(line.strip() for line in [section["title"], *lines] if line.strip())
        text = re.sub(r"\[([^\]\n]+)\]\(https?://[^)\n]+\)", r"\1", text)
        text = text.replace("**", "").replace("`", "")
        result.append({"index": index, "title": section["title"], "category": section["category"],
                       "text": text, "version": hashlib.sha256(text.encode()).hexdigest()})
    return result


def chunks(text):
    while len(text) > CHUNK_SIZE:
        part = text[:CHUNK_SIZE]
        cut = max(part.rfind("\n"), part.rfind(". "), part.rfind("। "))
        if cut < CHUNK_SIZE // 2:
            cut = part.rfind(" ")
        cut = cut + 1 if cut >= 0 else CHUNK_SIZE
        yield text[:cut].strip()
        text = text[cut:].lstrip()
    if text:
        yield text


def cache_path(folder, model, voice, text, kind):
    key = json.dumps(["listen-v1", kind, model, voice, text], ensure_ascii=False).encode()
    return folder / (hashlib.sha256(key).hexdigest() + ".wav")


def cached_part(settings, folder, voice, text):
    path = cache_path(folder, settings.tts_model.strip(), voice, text, "part")
    # Concurrent requests for the same chunk share a single provider call in this local API.
    with part_locks[int(path.stem[:2], 16) % len(part_locks)]:
        if path.is_file():
            return path
        data = synthesize(settings, text, voice)
        with NamedTemporaryFile(dir=folder, suffix=".tmp", delete=False) as temp:
            pending = Path(temp.name)
        try:
            pending.write_bytes(data)
            pending.replace(path)
        finally:
            pending.unlink(missing_ok=True)
    return path


def narration(settings, voice, text):
    folder = settings.upload_dir / "narration"
    folder.mkdir(parents=True, exist_ok=True)
    pieces = list(chunks(text))
    if len(pieces) == 1:
        return cached_part(settings, folder, voice, pieces[0])
    path = cache_path(folder, settings.tts_model.strip(), voice, text, "joined")
    if path.is_file():
        return path
    parts = [cached_part(settings, folder, voice, piece) for piece in pieces]
    with NamedTemporaryFile(dir=folder, suffix=".tmp", delete=False) as temp:
        pending = Path(temp.name)
    try:
        with wave.open(str(pending), "wb") as output:
            for index, source in enumerate(parts):
                with wave.open(str(source), "rb") as audio:
                    params = audio.getparams()
                    if index == 0:
                        output.setparams(params)
                    elif output.getparams()[:3] != params[:3]:
                        raise AIError("The generated audio chunks have incompatible formats.")
                    output.writeframes(audio.readframes(params.nframes))
        with part_locks[int(path.stem[:2], 16) % len(part_locks)]:
            if not path.is_file():
                pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)
    return path
````

## lecturelens/backend/app/routes/listen.py

````python
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlmodel import Session

from app.ai.client import AIError
from app.ai.tts import VOICES, Voice
from app.models import Lecture, Notebook
from app.pipeline.listen import narration, readings
from app.routes.notes import view

router = APIRouter(prefix="/api/lectures/{lecture_id}/listen")


def catalog(engine, lecture_id):
    with Session(engine) as db:
        lecture = db.get(Lecture, lecture_id)
        if not lecture:
            raise HTTPException(404, "Lecture not found.")
        book = view(db, db.get(Notebook, lecture_id))
        return {"sections": readings(book["sections"]), "voices": VOICES, "language": lecture.language}


@router.get("")
def options(lecture_id: str, request: Request):
    return catalog(request.app.state.engine, lecture_id)


class Selection(BaseModel):
    section: int = Field(ge=0)
    version: str = Field(pattern=r"^[0-9a-f]{64}$")
    voice: Voice = "Kore"


@router.post("/audio")
def audio(lecture_id: str, body: Selection, request: Request):
    sections = catalog(request.app.state.engine, lecture_id)["sections"]
    section = next((s for s in sections if s["index"] == body.section), None)
    if not section or section["version"] != body.version:
        raise HTTPException(409, "The notes changed. Reload the sections to hear the saved version.")
    try:
        file = narration(request.app.state.settings, body.voice, section["text"])
    except AIError as exc:
        raise HTTPException(503, str(exc)) from None
    return FileResponse(file, media_type="audio/wav", filename=f"lecture-section-{body.section + 1}.wav")
````

## lecturelens/backend/tests/test_listen.py

````python
import base64
import io
import json
import wave
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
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
    with TestClient(create_app(settings, engine)) as api:
        with Session(engine) as db:
            db.add(Job(id="job", digest="test", source_path="recording.wav", status="done"))
            for key in ["one", "two"]:
                db.add(Lecture(id=key, job_id="job", title=key, type="lecture", language="en"))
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
````

## lecturelens/frontend/app/lectures/[id]/listen.css

````css
.listen-panel { min-width: 0; display: grid; gap: 1rem; }
.listen-heading, .listen-settings, .browser-reader { display: flex; align-items: center; flex-wrap: wrap; gap: .7rem; }
.listen-heading { color: #403468; }
.listen-panel label { display: grid; gap: .3rem; font-size: .9rem; font-weight: 600; min-width: 0; }
.listen-panel select { max-width: 100%; background: white; border: 1px solid #bcb4c9; border-radius: .45rem; padding: .4rem .65rem; }
.listen-panel button { justify-self: start; }
.listen-result { display: grid; gap: .65rem; justify-items: start; }
.listen-result audio { width: 100%; }
.listen-link, .listen-result a { color: #513d8a; text-underline-offset: 3px; text-decoration: underline; }
.listen-panel summary { cursor: pointer; color: #49366c; font-weight: 600; }
.listen-script { white-space: pre-wrap; overflow-wrap: anywhere; border-inline-start: 2px solid #b1a5cd; padding-inline-start: .8rem; margin-block: .65rem; }
.listen-hint { color: #51495d; font-size: .9rem; }
@media (prefers-reduced-motion: no-preference) { .listen-result, .browser-reader { animation: enter-view .25s var(--ease) backwards; } }
````

## lecturelens/frontend/app/lectures/[id]/page.tsx

````tsx
import { AudioLines } from "lucide-react";
import { TranscriptDesk } from "@/components/transcript-desk";
import "./transcript.css";
import "./notes.css";
import "./slides.css";
import "./study.css";
import "./chat.css";
import "./listen.css";

export default async function LecturePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <>
    <header><div className="shell mast">
      <a className="brand" href="/"><span className="logo"><AudioLines/></span>LectureLens</a>
      <a href="/new">New recording ↗</a>
    </div></header>
    <main className="shell intake transcript-desk">
      <nav aria-label="Breadcrumb"><a href="/">Workspace</a> / Recording</nav>
      <TranscriptDesk key={id} id={id}/>
    </main>
  </>;
}
````

## lecturelens/frontend/components/browser-reader.tsx

````tsx
"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";

function phrases(text: string) {
  // Short utterances also work with browser voices that stop on long passages.
  const words = text.split(/\s+/u);
  const parts: string[] = [];
  let buffer = "";
  for (const word of words) {
    if (buffer && buffer.length + word.length > 160) { parts.push(buffer); buffer = ""; }
    if (word.length > 160) {
      const letters = Array.from(word);
      for (let i = 0; i < letters.length; i += 160) parts.push(letters.slice(i, i + 160).join(""));
    } else { buffer = buffer ? buffer + " " + word : word; }
  }
  if (buffer) parts.push(buffer);
  return parts;
}

type Status = "idle" | "playing" | "paused" | "ended";

export function BrowserReader({ text, speed, language }: { text: string; speed: number; language: string }) {
  const [voices, setVoices] = useState<SpeechSynthesisVoice[]>([]);
  const [voice, setVoice] = useState("");
  const [status, setStatus] = useState<Status>("idle");
  const [error, setError] = useState("");
  const [supported, setSupported] = useState(true);
  const current = useRef<SpeechSynthesisUtterance | null>(null);
  const piece = useRef(0);
  const phase = useRef<Status>("idle");
  const sequence = useRef(0);
  const config = useRef({ speed, voice });
  const parts = useRef(phrases(text));
  const change = (next: Status) => { phase.current = next; setStatus(next); };

  const stop = useCallback(() => {
    sequence.current++;
    if (current.current) {
      current.current = null;
      window.speechSynthesis.cancel();
      if (window.speechSynthesis.paused) window.speechSynthesis.resume();
    }
  }, []);

  const speak = useCallback(() => {
    const synth = window.speechSynthesis;
    stop();
    const token = sequence.current;
    setError("");
    change("playing");
    function next() {
      if (sequence.current !== token) return;
      const content = parts.current[piece.current];
      if (!content) { current.current = null; change("ended"); return; }
      const utterance = new SpeechSynthesisUtterance(content);
      current.current = utterance;
      utterance.rate = config.current.speed;
      utterance.voice = synth.getVoices().find(v => v.voiceURI === config.current.voice) || null;
      if (utterance.voice) utterance.lang = utterance.voice.lang;
      else if (language === "hi" || language === "hinglish") utterance.lang = "hi-IN";
      else if (language === "en") utterance.lang = "en";
      utterance.onend = () => { if (sequence.current === token) { piece.current++; next(); } };
      utterance.onerror = event => {
        if (sequence.current === token) {
          current.current = null; change("idle");
          setError(event.error === "not-allowed" ? "Press Play browser voice to start." : "Browser speech could not play. Try another voice.");
        }
      };
      synth.speak(utterance);
    }
    next();
  }, [language, stop]);

  useEffect(() => {
    if (!("speechSynthesis" in window) || !("SpeechSynthesisUtterance" in window)) { setSupported(false); return; }
    const synth = window.speechSynthesis;
    const update = () => setVoices(synth.getVoices());
    update(); synth.addEventListener("voiceschanged", update);
    speak();
    return () => { synth.removeEventListener("voiceschanged", update); stop(); };
  }, [speak, stop]);

  useEffect(() => {
    const previous = config.current;
    config.current = { speed, voice };
    if (previous.speed !== speed || previous.voice !== voice) {
      if (phase.current === "playing") speak();
      else if (phase.current === "paused") stop();
    }
  }, [speed, voice, speak, stop]);

  if (!supported) return <p role="alert">This browser has no speech synthesis. Use a browser with speech support or retry Gemini audio.</p>;
  return <div className="browser-reader">
    <label>Browser voice<select value={voice} onChange={e => setVoice(e.target.value)}>
      <option value="">System default</option>
      {voices.map(v => <option key={v.voiceURI} value={v.voiceURI}>{v.name} ({v.lang})</option>)}
    </select></label>
    <Button onClick={() => {
      if (status === "playing") { window.speechSynthesis.pause(); change("paused"); }
      else if (status === "paused" && current.current) { window.speechSynthesis.resume(); change("playing"); }
      else {
        if (status === "ended") piece.current = 0;
        if (window.speechSynthesis.paused) window.speechSynthesis.resume();
        speak();
      }
    }}>{status === "playing" ? "Pause browser voice" : status === "paused" ? "Resume browser voice" : "Play browser voice"}</Button>
    {error && <p role="status">{error}</p>}
    <p className="listen-hint">WAV downloads are available with Gemini audio.</p>
  </div>;
}
````

## lecturelens/frontend/components/listen-panel.tsx

````tsx
"use client";

import { useEffect, useRef, useState } from "react";
import { Headphones } from "lucide-react";
import { Button } from "@/components/ui/button";
import { BrowserReader } from "./browser-reader";

type Reading = { index: number; title: string; category: string; version: string; text: string };
type Catalog = { sections: Reading[]; voices: string[]; language: string };

function Player({ base, section, voice, speed, language, reload }: {
  base: string; section: Reading; voice: string; speed: number; language: string; reload: () => void;
}) {
  const [mode, setMode] = useState<"idle" | "working" | "audio" | "browser" | "stale">("idle");
  const [message, setMessage] = useState("");
  const [src, setSrc] = useState("");
  const media = useRef<HTMLAudioElement>(null);
  const request = useRef<AbortController | null>(null);
  const objectUrl = useRef("");
  useEffect(() => () => {
    request.current?.abort();
    if (objectUrl.current) URL.revokeObjectURL(objectUrl.current);
  }, []);
  useEffect(() => {
    if (media.current) media.current.playbackRate = speed;
  }, [speed, src]);

  async function prepare() {
    if (mode === "working") return;
    const controller = new AbortController();
    request.current = controller;
    setMode("working"); setMessage("");
    try {
      const response = await fetch(base + "/listen/audio", { method: "POST", signal: controller.signal,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ section: section.index, version: section.version, voice }) });
      if (!response.ok) {
        const result = await response.json().catch(() => ({}));
        if (controller.signal.aborted) return;
        if (response.status === 409 || response.status === 404) {
          setMode("stale"); setMessage("The saved notes changed. Reload the sections before playing."); return;
        }
        throw new Error(typeof result.detail === "string" ? result.detail : "Gemini audio is unavailable.");
      }
      const audio = await response.blob();
      if (controller.signal.aborted) return;
      if (objectUrl.current) URL.revokeObjectURL(objectUrl.current);
      objectUrl.current = URL.createObjectURL(audio);
      setSrc(objectUrl.current); setMode("audio");
    } catch (err) {
      if (!controller.signal.aborted) {
        setMessage(err instanceof Error ? err.message : "Gemini audio is unavailable.");
        setMode("browser");
      }
    }
  }
  return <>
    {mode === "working" && <p role="status">Preparing audio…</p>}
    {message && <p role="status" className="listen-hint">{message}</p>}
    {mode === "stale" && <Button onClick={reload}>Reload sections</Button>}
    {mode === "idle" && <Button onClick={() => void prepare()}>Listen to section</Button>}
    {mode === "audio" && <div className="listen-result">
      <audio ref={media} aria-label="Section narration" controls src={src} onLoadedMetadata={e => {
        e.currentTarget.playbackRate = speed;
        void e.currentTarget.play().catch(() => { /* Native controls allow a user-initiated start. */ });
      }} onError={() => { setMessage("This browser could not play the prepared audio."); setMode("browser"); }}/>
      <a download={"lecture-section-" + (section.index + 1) + "-" + voice + ".wav"} href={src}>Download WAV</a>
    </div>}
    {mode === "browser" && <><h3>Browser narration</h3><BrowserReader text={section.text} speed={speed} language={language}/>
      <button className="listen-link" onClick={() => void prepare()}>Retry Gemini audio</button></>}
  </>;
}

export function ListenPanel({ base }: { base: string }) {
  const [data, setData] = useState<Catalog | null>(null);
  const [index, select] = useState(0);
  const [voice, setVoice] = useState("Kore");
  const [speed, setSpeed] = useState(1);
  const [error, setError] = useState("");
  const [epoch, refresh] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    setError(""); setData(null);
    async function read() {
      try {
        const response = await fetch(base + "/listen", { signal: controller.signal, cache: "no-store" });
        if (!response.ok) throw new Error();
        const result: Catalog = await response.json();
        if (controller.signal.aborted) return;
        const first = result.sections.find(s => s.category === "summary") || result.sections[0];
        select(first?.index ?? 0); setData(result);
      } catch {
        if (!controller.signal.aborted) setError("Could not load the saved notes.");
      }
    }
    void read();
    return () => controller.abort();
  }, [base, epoch]);
  const section = data?.sections.find(s => s.index === index);
  return <section className="panel listen-panel" aria-label="Listen mode">
    <div className="listen-heading"><Headphones size={22} aria-hidden/><h2>Listen mode</h2></div>
    {error && <p role="alert">{error} <button className="listen-link" onClick={() => refresh(n => n + 1)}>Reload sections</button></p>}
    {!error && !data && <p role="status">Loading sections…</p>}
    {data && !section && <p>Generate notes or add text to a notes section to listen.</p>}
    {data && section && <>
      <label>Notes section<select value={index} onChange={e => select(Number(e.target.value))}>
        {data.sections.map(s => <option key={s.index} value={s.index}>{s.title}</option>)}
      </select></label>
      <div className="listen-settings">
        <label>Gemini voice<select value={voice} onChange={e => setVoice(e.target.value)}>
          {data.voices.map(v => <option key={v}>{v}</option>)}</select></label>
        <label>Playback speed<select value={speed} onChange={e => setSpeed(Number(e.target.value))}>
          {[0.75, 1, 1.25, 1.5, 1.75, 2].map(rate => <option value={rate} key={rate}>{rate}×</option>)}
        </select></label>
      </div>
      <Player key={section.index + "-" + section.version + voice} base={base} section={section} voice={voice} speed={speed}
        language={data.language} reload={() => refresh(n => n + 1)}/>
      <details><summary>Read along</summary><p className="listen-script">{section.text}</p></details>
    </>}
  </section>;
}
````

## lecturelens/frontend/components/transcript-desk.tsx

````tsx
"use client";

import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { TranscriptPlayer } from "@/components/transcript-player";
import { NotePanel } from "@/components/note-panel";
import { SlidePanel } from "@/components/slide-panel";
import { StudyPanel } from "@/components/study-panel";
import { LectureChat } from "@/components/lecture-chat";
import { ListenPanel } from "@/components/listen-panel";

type Segment = { start_time: number; end_time: number; speaker: string; text: string };
type Data = {
  title: string; language: string; youtube: string | null; video: boolean; media_ready: boolean; media_status: string;
  status: "idle" | "working" | "failed" | "ready"; error: string | null; revision: number; segments: Segment[];
};
type Draft = { kind: "line"; index: number; value: string } | { kind: "speaker"; speaker: string; value: string };

function clock(seconds: number) {
  const n = Math.floor(seconds);
  return [Math.floor(n / 60), n % 60].map(v => String(v).padStart(2, "0")).join(":");
}
const languages: Record<string, string> = { auto: "Auto-detect", hi: "Hindi", en: "English", hinglish: "Hinglish" };

export function TranscriptDesk({ id }: { id: string }) {
  const base = "http://127.0.0.1:8000/api/lectures/" + encodeURIComponent(id);
  const [data, setData] = useState<Data | null>(null);
  const [epoch, refresh] = useState(0);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [time, setTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [search, setSearch] = useState("");
  const [draft, setDraft] = useState<Draft | null>(null);
  const [page, setPage] = useState<"transcript" | "notes" | "slides" | "study" | "chat" | "listen">("transcript");
  const seek = useRef<((seconds: number) => void) | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    async function read() {
      try {
        const res = await fetch(base + "/transcript", { signal: controller.signal, cache: "no-store" });
        if (!res.ok) throw new Error(res.status === 404 ? "Lecture not found." : "Could not load the transcript.");
        const next: Data = await res.json();
        if (controller.signal.aborted) return;
        setData(next); setError("");
        if (next.status === "working" || ["queued", "processing"].includes(next.media_status))
          timer = setTimeout(read, 1500);
      } catch (err) {
        if (!controller.signal.aborted) setError(err instanceof Error ? err.message : "Connection interrupted.");
      }
    }
    void read();
    return () => { controller.abort(); clearTimeout(timer); };
  }, [base, epoch]);

  async function submit(method: "POST" | "PATCH", payload: object) {
    if (busy) return;
    setBusy(true); setError("");
    try {
      const res = await fetch(base + "/transcript", { method, headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload) });
      const result = await res.json();
      if (!res.ok) throw new Error(typeof result.detail === "string" ? result.detail : "Check your entry and try again.");
      if (method === "PATCH") {
        setData(prev => prev && { ...prev, ...result }); setDraft(null);
      } else {
        setData(prev => prev && { ...prev, status: result.status, error: null }); refresh(n => n + 1);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Connection interrupted.");
    } finally { setBusy(false); }
  }
  const alert = error && <p className="notice" role="alert">{error} <button type="button"
    onClick={() => { setDraft(null); refresh(n => n + 1); }}>Reload transcript</button></p>;
  if (!data) return <section className="panel">{alert || <p role="status">Loading transcript…</p>}</section>;
  const query = search.trim().toLocaleLowerCase();
  const visible = data.segments.map((line, index) => ({ line, index })).filter(({ line }) =>
    (line.text + " " + line.speaker).toLocaleLowerCase().includes(query));
  const speakers = Array.from(new Set(data.segments.map(row => row.speaker)));
  function save() {
    if (!draft || !data) return;
    const change = draft.kind === "line" ? { index: draft.index, text: draft.value } : { speaker: draft.speaker, name: draft.value };
    void submit("PATCH", { revision: data.revision, ...change });
  }
  return <>
    <h1>{data.title}</h1>
    <p className="intro">{languages[data.language] || data.language}</p>
    <div className="desk-switch" role="group" aria-label="Lecture views">
      <button aria-pressed={page === "transcript"} onClick={() => setPage("transcript")}>Transcript</button>
      <button aria-pressed={page === "notes"} onClick={() => setPage("notes")}>Notes</button>
      <button aria-pressed={page === "slides"} onClick={() => setPage("slides")}>Slides</button>
      <button aria-pressed={page === "study"} onClick={() => setPage("study")}>Study</button>
      <button aria-pressed={page === "chat"} onClick={() => setPage("chat")}>Chat</button>
      <button aria-pressed={page === "listen"} onClick={() => setPage("listen")}>Listen</button>
    </div>
    <div className="transcript-layout">
      <aside className="panel playback"><h2>Playback</h2>
        {data.media_ready && <TranscriptPlayer base={base} youtube={data.youtube} video={data.video} seek={seek}
          onTime={setTime} onDuration={setDuration}/>}
        {page === "transcript" && speakers.length > 0 && <><h3>Speakers</h3><div className="speaker-list">
          {speakers.map(speaker => <button key={speaker} type="button" disabled={!!draft}
            aria-label={"Rename " + speaker} onClick={() => setDraft({ kind: "speaker", speaker, value: speaker })}>
            {speaker} <span aria-hidden="true">✎</span></button>)}
        </div></>}
      </aside>
      <section hidden={page !== "transcript"} className="panel transcript-panel"><h2>Transcript</h2>
        {alert}
        {data.error && <p role="alert" className="notice">{data.error}</p>}
        {data.status === "working" ? <p role="status">Transcribing speech… You can refresh this page.</p>
          : data.status !== "ready" ? <>
            <p>{data.media_ready ? "Generate timestamped lines by sending this recording to Gemini." : data.media_status === "failed" ? "Prepare the source again from New recording." : "Waiting for media processing."}</p>
            <Button disabled={busy || !data.media_ready} onClick={() => void submit("POST", {
              video_duration: data.youtube && duration > 0 && duration <= 43200 ? duration : null,
            })}>{data.status === "failed" ? "Retry transcription" : "Generate transcript"}</Button>
          </> : <>
            {draft && <form className="draft-form" onSubmit={e => { e.preventDefault(); save(); }}>
              <label htmlFor="transcript-edit">{draft.kind === "speaker" ? "Speaker name" : "Transcript text"}</label>
                <textarea id="transcript-edit" key={draft.kind} autoFocus required maxLength={draft.kind === "speaker" ? 80 : 20000}
                  value={draft.value} onChange={e => setDraft({ ...draft, value: e.target.value })}/>
              <div><Button type="submit" disabled={busy || !draft.value.trim()}>Save change</Button>
                <button type="button" disabled={busy} onClick={() => setDraft(null)}>Cancel</button></div>
            </form>}
            {data.segments.length > 0 && <label className="transcript-search">Search transcript
              <input type="search" value={search} placeholder="Find words or a speaker" onChange={e => setSearch(e.target.value)}/></label>}
            <p role="status" className="format-note">{!data.segments.length ? "No speech detected in this recording."
              : visible.length === 0 ? "No matching lines." : visible.length + (visible.length === 1 ? " line" : " lines")}</p>
            <ol className="transcript-lines">{visible.map(({ line, index }) => {
              const active = time >= line.start_time && time < line.end_time;
              return <li key={index} aria-current={active ? "time" : undefined}>
                <button className="seek-line" onClick={() => seek.current?.(line.start_time)}>
                  <span><time>{clock(line.start_time)}</time> {line.speaker}</span><span>{line.text}</span>
                </button>
                <button className="edit-line" disabled={!!draft} aria-label={"Edit line " + (index + 1)}
                  onClick={() => setDraft({ kind: "line", index, value: line.text })}>Edit</button>
              </li>;
            })}</ol>
          </>}
      </section>
      <div hidden={page !== "notes"}>
        <NotePanel base={base} active={page === "notes"} ready={data.status === "ready"}
          transcriptRevision={data.revision} segments={data.segments} seek={seek}/>
      </div>
      <div hidden={page !== "slides"}>
        <SlidePanel base={base} active={page === "slides"} current={time} seek={seek}/>
      </div>
      <div hidden={page !== "study"}>
        <StudyPanel base={base} active={page === "study"} ready={data.status === "ready"} hasSpeech={!!data.segments.length}
          revision={data.revision} onReview={seconds => { setSearch(""); setPage("transcript"); seek.current?.(seconds); }}/>
      </div>
      <div hidden={page !== "chat"}>
        <LectureChat base={base} active={page === "chat"} seek={seconds => seek.current?.(seconds)}/>
      </div>
      {page === "listen" && <ListenPanel base={base}/>}
    </div>
  </>;
}
````

## lecturelens/frontend/tests/transcript_smoke.py

````python
"""Run against the local Next.js site. Use a temporary real API and a fake speech provider."""
import io
import socket
import sys
import tempfile
import time
import wave
from pathlib import Path
from threading import Thread
from unittest.mock import patch

import uvicorn
from PIL import Image, ImageDraw
from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
from app.ai.stt import Segment
from app.ai.chat import Answer, SupportedPoint
from app.ai.client import AIError
from app.ai.study import Deck, Exam, MindMap, Quiz
from app.ai.vision import SlideReading
from app.ai.notes import Action, GROUPS, Section
from app.config import Settings
from app.db import open_database
from app.main import create_app

BASE = "http://127.0.0.1:3000"
LINES = [Segment(start_time=0, end_time=1, speaker="Speaker 1", text="Opening question"),
         Segment(start_time=2, end_time=4, speaker="Speaker 2", text="Mixed language answer")]


def recording():
    data = io.BytesIO()
    with wave.open(data, "wb") as audio:
        audio.setparams((1, 2, 16000, 0, "NONE", ""))
        audio.writeframes(bytes(16000 * 2 * 5))
    return data.getvalue()


def sample_notes(settings, kind, evidence, target=None):
    categories = [target["category"]] if target else GROUPS[kind]
    titles = {"formulas": "Velocity", "actions": "Follow-up"}
    sections = []
    for category in categories:
        points = ["Distance", "Time", "Velocity"] if category == "summary" else []
        if category == "formulas":
            points = ["Average velocity is $v=d/t$."]
        actions = [Action(task="Measure distance", owner="Asha", deadline="Friday")] if category == "actions" else []
        sections.append(Section(category=category, title="Revised" if target else titles.get(category, category),
                                line=2, points=points, actions=actions))
    return sections


def check_slides(page):
    page.get_by_role("button", name="Slides", exact=True).click()
    image = Image.new("RGB", (480, 270), "white")
    draw = ImageDraw.Draw(image)
    draw.text((25, 25), "Velocity", fill="black", font_size=32)
    draw.text((25, 110), "v = d / t", fill="navy", font_size=28)
    deck = io.BytesIO()
    image.save(deck, "PDF", save_all=True, append_images=[Image.new("RGB", (480, 270), "lightblue")])
    page.get_by_label("Slide files").set_input_files({"name": "Velocity.pdf", "mimeType": "application/pdf",
                                                       "buffer": deck.getvalue()})
    cards = page.locator(".slide-card")
    expect(cards).to_have_count(2, timeout=18000)
    first = cards.first
    expect(first.locator(".katex")).to_be_visible()
    assert first.locator("img").evaluate("img => img.complete && img.naturalWidth > 0")
    first.get_by_label("Recording time (seconds)").fill("3")
    first.get_by_role("button", name="Save time").click()
    first.get_by_role("button", name="Jump to 00:03").click()
    page.wait_for_function("Math.abs(document.querySelector('audio').currentTime - 3) < .1")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.get_by_role("button", name="Notes", exact=True).click()
    evidence = page.locator("article[data-category=topic] .note-slide")
    expect(evidence.get_by_role("button", name="Slide at 00:03")).to_be_visible()
    expect(evidence.get_by_text("Distance over time")).to_be_visible()


def sample_study(settings, tool, evidence, count, difficulty):
    if tool == "quiz":
        return Quiz(questions=[{"question": f"Which idea is discussed in example {i + 1}?",
                               "options": ["Velocity", "Area", "Volume", "Mass"], "answer": 0,
                               "explanation": "The example compares motion.", "line": 2} for i in range(count)])
    if tool == "flashcards":
        return Deck(cards=[{"front": "Define velocity.", "back": "Displacement per time."},
                           {"front": "Give the unit.", "back": "Metres per second."}])
    if tool == "exam":
        return Exam(questions=[{"marks": marks, "question": f"Explain motion for {marks} marks.",
                               "model_answer": "Use displacement divided by time."} for marks in (2, 5, 10)])
    return MindMap(title="Motion", topics=[{"title": "Velocity", "subtopics": [
        {"title": "Units", "details": ["Metres per second."]}]}])


def check_study(page):
    page.get_by_role("button", name="Study", exact=True).click()
    panel = page.get_by_role("region", name="Study tools")
    panel.get_by_role("combobox", name="Difficulty").select_option("medium")
    panel.get_by_role("button", name="Generate quiz").click()
    expect(panel.get_by_role("button", name="Next question")).to_be_disabled()
    for i in range(5):
        panel.get_by_role("radio").nth(1 if i == 0 else 0).check()
        panel.get_by_role("button", name="Finish quiz" if i == 4 else "Next question").click()
    expect(panel.get_by_role("heading", name="Score 4 / 5")).to_be_visible()
    panel.get_by_role("button", name="Review at 00:02").first.click()
    expect(page.locator("li[aria-current=time]")).to_be_visible()
    page.wait_for_function("Math.abs(document.querySelector('audio').currentTime - 2) < .1")
    page.get_by_role("button", name="Study", exact=True).click()
    expect(panel.get_by_role("heading", name="Score 4 / 5")).to_be_visible()
    panel.get_by_role("button", name="Flashcards", exact=True).click()
    panel.get_by_role("button", name="Generate flashcards").click()
    panel.get_by_role("button", name="Flip card").click()
    expect(panel.get_by_text("Displacement per time.")).to_be_visible()
    panel.get_by_role("button", name="Know it", exact=True).click()
    expect(panel.get_by_text("1 known · 0 to review · 1 unrated")).to_be_visible()
    panel.get_by_role("button", name="Shuffle").click()
    expect(panel.get_by_text("Give the unit.")).to_be_visible()
    page.reload()
    page.get_by_role("button", name="Study", exact=True).click()
    panel.get_by_role("button", name="Flashcards", exact=True).click()
    expect(panel.get_by_text("1 known · 0 to review · 1 unrated")).to_be_visible()
    panel.get_by_role("button", name="Don't know", exact=True).click()
    expect(panel.get_by_text("1 known · 1 to review · 0 unrated")).to_be_visible()
    panel.get_by_role("button", name="Exam questions", exact=True).click()
    panel.get_by_role("button", name="Generate exam questions").click()
    expect(panel.get_by_role("heading", name="10-mark questions")).to_be_visible()
    panel.get_by_text("Model answer", exact=True).first.click()
    expect(panel.get_by_text("Use displacement divided by time.").first).to_be_visible()
    panel.get_by_role("button", name="Mind map", exact=True).click()
    panel.get_by_role("button", name="Generate mind map").click()
    panel.get_by_text("Units", exact=True).click()
    expect(panel.get_by_text("Metres per second.")).to_be_visible()
    panel.get_by_text("Units", exact=True).click()
    expect(panel.get_by_text("Metres per second.")).to_be_hidden()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def sample_chat(settings, question, history, sources):
    if "unrelated" in question:
        return Answer(points=[])
    source = next(s for s in sources if s["label"] == "Velocity.pdf · slide 1")
    return Answer(points=[SupportedPoint(answer="The slide relates distance to time.", source=source["id"],
                                         quote="Distance over time")])


def check_chat(page):
    page.get_by_role("button", name="Chat", exact=True).click()
    chat = page.get_by_role("region", name="Chat with the lecture")
    ask = chat.get_by_role("button", name="Ask question")
    expect(ask).to_be_disabled()
    chat.get_by_label("Your question").fill("What does the first slide say?")
    ask.click()
    expect(chat.get_by_text("The slide relates distance to time.")).to_be_visible()
    chat.get_by_role("button", name="Velocity.pdf · slide 1 · 00:03").click()
    page.wait_for_function("Math.abs(document.querySelector('audio').currentTime - 3) < .1")
    chat.get_by_label("Your question").fill("Explain an unrelated concept.")
    ask.click()
    offer = chat.get_by_role("button", name="Get a general explanation")
    expect(offer).to_be_visible()
    expect(chat.get_by_role("heading", name="Not from this lecture")).to_be_hidden()
    offer.click()
    expect(chat.get_by_role("heading", name="Not from this lecture")).to_be_visible()
    page.reload()
    page.get_by_role("button", name="Chat", exact=True).click()
    expect(chat.get_by_text("The slide relates distance to time.")).to_be_visible()
    expect(chat.get_by_text("General background from the offline provider.")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def sample_audio(settings, text, voice):
    if voice == "Puck":
        raise AIError("Gemini speech quota reached.")
    return recording()


def check_listen(page):
    page.get_by_role("button", name="Listen", exact=True).click()
    panel = page.get_by_role("region", name="Listen mode")
    expect(panel.get_by_label("Notes section").locator("option:checked")).to_have_text("summary")
    panel.get_by_label("Notes section").select_option(label="My formula")
    panel.get_by_label("Playback speed").select_option("1.5")
    panel.get_by_role("button", name="Listen to section").click()
    audio = panel.get_by_label("Section narration")
    expect(audio).to_be_visible()
    page.wait_for_function("document.querySelector('[aria-label=\"Section narration\"]').readyState >= 1")
    assert audio.evaluate("e => e.playbackRate") == 1.5
    audio.evaluate("e => e.pause()")
    assert audio.evaluate("e => e.paused")
    panel.get_by_label("Playback speed").select_option("0.75")
    assert audio.evaluate("e => e.playbackRate") == .75
    with page.expect_download() as download:
        panel.get_by_role("link", name="Download WAV").click()
    assert download.value.path().read_bytes() == recording()

    # Headless Chrome may have no installed voices. Observe the browser speech calls deterministically.
    page.evaluate("""() => {
      const speech = Object.assign(new EventTarget(), {
        paused: false, getVoices: () => [],
        speak(u) { window.lastSpoken = { text: u.text, rate: u.rate }; },
        pause() { this.paused = true; }, resume() { this.paused = false; },
        cancel() { window.cancelledSpeech = true; }
      });
      Object.defineProperty(window, "speechSynthesis", { configurable: true, value: speech });
    }""")
    panel.get_by_label("Gemini voice").select_option("Puck")
    panel.get_by_role("button", name="Listen to section").click()
    pause = panel.get_by_role("button", name="Pause browser voice")
    expect(pause).to_be_visible()
    assert page.evaluate("lastSpoken.rate === .75 && lastSpoken.text.includes('My formula')")
    expect(panel.get_by_text("Gemini speech quota reached.")).to_be_visible()
    expect(panel.get_by_role("link", name="Download WAV")).to_have_count(0)
    pause.click()
    assert page.evaluate("speechSynthesis.paused")
    panel.get_by_role("button", name="Resume browser voice").click()
    assert not page.evaluate("speechSynthesis.paused")
    panel.get_by_label("Playback speed").select_option("2")
    assert page.evaluate("lastSpoken.rate === 2")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.evaluate("window.cancelledSpeech = false")
    page.get_by_role("button", name="Notes", exact=True).click()
    assert page.evaluate("window.cancelledSpeech")


def check_notes(page, port):
    page.get_by_role("button", name="Notes", exact=True).click()
    page.get_by_role("button", name="Generate notes", exact=True).click()
    formula = page.locator("article[data-category=formulas]")
    expect(formula.locator(".katex")).to_be_visible(timeout=15000)
    formula.get_by_role("button", name="Seek to 00:02 for Velocity").click()
    page.wait_for_function("Math.abs(document.querySelector('audio').currentTime - 2) < .1")
    formula.get_by_role("button", name="Edit section").click()
    formula.get_by_role("textbox", name="Heading").fill("My formula")
    formula.get_by_role("button", name="Save section").click()
    expect(formula.get_by_role("heading", name="My formula")).to_be_visible()
    topic = page.locator("article[data-category=topic]")
    topic.get_by_role("button", name="Regenerate section").click()
    expect(topic.get_by_role("heading", name="Revised")).to_be_visible()
    page.reload()
    page.get_by_role("button", name="Notes", exact=True).click()
    expect(formula.get_by_role("heading", name="My formula")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    check_listen(page)
    check_slides(page)
    check_chat(page)
    check_study(page)
    page.get_by_role("button", name="Transcript", exact=True).click()
    page.get_by_label("Edit line 1").click()
    page.get_by_label("Transcript text", exact=True).fill("One more correction")
    page.get_by_role("button", name="Save change").click()
    expect(page.get_by_text("One more correction", exact=True)).to_be_visible()
    page.get_by_role("button", name="Notes", exact=True).click()
    expect(page.get_by_role("button", name="Refresh all notes")).to_be_visible()

    # The same source can also back an independent meeting with structured actions.
    receipt = page.request.post(f"http://127.0.0.1:{port}/api/uploads?kind=meeting&language=en",
                                data=recording(), headers={"X-File-Name": "meeting.wav", "Content-Type": "application/octet-stream"})
    assert receipt.status == 202
    lecture = receipt.json()["lecture_id"]
    assert page.request.post(f"http://127.0.0.1:{port}/api/lectures/{lecture}/transcript").status == 202
    page.goto(BASE + "/lectures/" + lecture)
    page.get_by_role("button", name="Chat", exact=True).click()
    expect(page.get_by_text("Ask about a passage, an edited note, or a slide.", exact=False)).to_be_visible()
    expect(page.get_by_text("The slide relates distance to time.")).to_be_hidden()
    page.get_by_role("button", name="Notes", exact=True).click()
    page.get_by_role("button", name="Generate notes", exact=True).click()
    actions = page.locator("article[data-category=actions]")
    expect(actions.get_by_text("Measure distance", exact=True)).to_be_visible()
    actions.get_by_role("button", name="Edit section").click()
    actions.get_by_role("textbox", name="owner").fill("Mira")
    actions.get_by_role("button", name="Save section").click()
    expect(actions.get_by_text("Mira", exact=True)).to_be_visible()


def check(browser, port):
    page = browser.new_page(viewport={"width": 375, "height": 800}, reduced_motion="reduce")
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.route("http://127.0.0.1:8000/api/**", lambda route: route.continue_(
        url=route.request.url.replace(":8000/", f":{port}/")))
    page.goto(BASE + "/new")
    expect(page.get_by_role("button", name="Drop your recording here or choose a file")).to_be_enabled()
    page.locator('input[type="file"]').set_input_files({"name": "Transcript test.wav", "mimeType": "audio/wav",
                                                        "buffer": recording()})
    page.get_by_role("combobox", name="Language").select_option("hinglish")
    page.get_by_role("button", name="Upload recording").click()
    page.get_by_role("link", name="Open transcript").click(timeout=30000)
    page.get_by_role("button", name="Generate transcript").click()
    second = page.get_by_role("button", name="00:02 Speaker 2 Mixed language answer")
    expect(second).to_be_visible(timeout=15000)
    media = page.get_by_label("Recording playback")
    page.wait_for_function("document.querySelector('audio')?.readyState >= 1")
    second.click()
    expect(page.locator("li[aria-current=time]")).to_contain_text("Mixed language answer")
    assert 1.95 <= media.evaluate("e => e.currentTime") <= 2.05
    media.evaluate("async e => { e.currentTime = 0; await e.play(); }")
    expect(page.locator("li[aria-current=time]")).to_contain_text("Opening question")
    media.evaluate("e => e.pause()")
    page.get_by_label("Search transcript").fill("missing")
    expect(page.get_by_text("No matching lines.")).to_be_visible()
    page.get_by_label("Search transcript").fill("mixed")
    page.get_by_label("Edit line 2").click()
    page.get_by_label("Transcript text", exact=True).fill("Corrected answer")
    page.get_by_role("button", name="Save change").click()
    expect(page.get_by_text("No matching lines.")).to_be_visible()
    page.get_by_label("Search transcript").fill("")
    page.get_by_label("Rename Speaker 2").click()
    page.get_by_label("Speaker name", exact=True).fill("Asha")
    page.get_by_role("button", name="Save change").click()
    expect(page.get_by_role("button", name="00:02 Asha Corrected answer")).to_be_visible()
    page.reload()
    expect(page.get_by_role("button", name="00:02 Asha Corrected answer")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    check_notes(page, port)
    assert not errors, errors
    page.close()


def check_youtube(browser, port):
    page = browser.new_page()
    page.route("http://127.0.0.1:8000/api/**", lambda route: route.continue_(
        url=route.request.url.replace(":8000/", f":{port}/")))
    # Model the iframe API's callbacks deterministically without contacting YouTube.
    page.route("https://www.youtube.com/iframe_api", lambda route: route.fulfill(
        content_type="application/javascript", body="""
        window.YT = { Player: class {
          constructor(node, options) { this.seconds = 0; setTimeout(options.events.onReady, 0); }
          seekTo(seconds) { this.seconds = seconds; }
          getCurrentTime() { return this.seconds; }
          getDuration() { return 5; }
          destroy() {}
        }};
        window.onYouTubeIframeAPIReady();
    """))
    page.goto(BASE + "/new#youtube")
    page.get_by_label("Public YouTube link").fill("https://www.youtube.com/watch?v=aBcD_12-xYz")
    page.get_by_role("button", name="Add YouTube video").click()
    page.get_by_role("link", name="Open transcript").click()
    page.get_by_role("button", name="Generate transcript").click()
    page.get_by_role("button", name="00:02 Speaker 2 Mixed language answer").click()
    expect(page.locator("li[aria-current=time]")).to_contain_text("Mixed language answer")
    page.close()


def main():
    with tempfile.TemporaryDirectory() as folder, socket.socket() as sock:
        settings = Settings(_env_file=None, upload_dir=Path(folder) / "media", stt_model="offline-test",
                            llm_model="offline-test", tts_model="offline-test")
        engine = open_database(Path(folder) / "test.db")
        sock.bind(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config(create_app(settings, engine), log_level="error"))
        thread = Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(.05)
            assert server.started, "Temporary API failed to start"
            with patch("app.pipeline.transcribe.transcribe_chunk", return_value=LINES), \
                    patch("app.routes.youtube.describe_youtube", return_value="Sample video"), \
                    patch("app.pipeline.notes.compose", side_effect=sample_notes), \
                    patch("app.pipeline.listen.synthesize", side_effect=sample_audio), \
                    patch("app.pipeline.study.generate_material", side_effect=sample_study), \
                    patch("app.pipeline.chat.embed", side_effect=lambda settings, texts: [[1., 0.] for _ in texts]), \
                    patch("app.pipeline.chat.answer", side_effect=sample_chat), \
                    patch("app.pipeline.chat.general_explanation", return_value="General background from the offline provider."), \
                    patch("app.pipeline.slides.read_slide", return_value=SlideReading(title="Velocity",
                          text="Distance over time", bullets=[], visual="", formulas=["v=d/t"])), sync_playwright() as pw:
                browser = pw.chromium.launch(channel="chrome", headless=True)
                try:
                    check(browser, sock.getsockname()[1])
                    check_youtube(browser, sock.getsockname()[1])
                finally:
                    browser.close()
        finally:
            server.should_exit = True
            thread.join(10)
            engine.dispose()


if __name__ == "__main__":
    main()
    print("Passed capture, notes, narration, WAV download, browser speech fallback, slides, study tools, chat and mobile layout.")
````
