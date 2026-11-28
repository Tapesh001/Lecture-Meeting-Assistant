# F12 source notebook

Complete files added or changed for Export & Share and verification.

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
- [x] F10 — Translation
- [x] F11 — Library & Accounts
- [x] F12 — Export & Share
- [ ] F13 — Polish & Deploy
````

## lecturelens/README.md

````markdown
<p align="center"><img src="frontend/public/signal.svg" width="100%" alt="LectureLens — AI lecture and meeting assistant"></p>

# LectureLens

A student-built workspace for revisiting the moment a lecturer explained a concept or a team made a decision. The planned multimodal pipeline connects speech, slide visuals, and generated notes through timestamps.

**Current milestone · F12 — Export & Share**

Open the [local recording studio](http://127.0.0.1:3000/new#record) to record, pause, review, and upload a take. You can also drop a lecture or meeting file into the [upload page](http://127.0.0.1:3000/new). Capture and media processing run locally.

[Quick start](#quick-start) · [Gemini setup](#try-your-fast-model) · [Offline tests](#verify-the-setup) · [Feature checklist](PROGRESS.md) · [Full specification](SPEC.md) · [F0 file-by-file source](docs/F0-source.md)

## Export and share a recording’s study material

Open a recording in your library and select **Export & share**. Choose notes, summary, transcript or flashcards. Preview the selected material, then download a PDF, Markdown or plain-text file, or choose **Copy text**. The notes and study language selector also applies to exports. Transcripts use the original saved wording and speaker timestamps. Meeting summaries include discussion and decisions.

PDFs use local Chromium or Chrome and the frontend’s installed KaTeX assets to typeset equations. Install the pinned backend dependencies and run `npm.cmd ci` inside `frontend`. If the computer has no supported browser installed, run `.\.venv\Scripts\python.exe -m playwright install chromium` from the project root. [Playwright PDF documentation](https://playwright.dev/python/docs/api/class-page#page-pdf)

Choose **Create share link** to publish the preview as a read-only snapshot. Each lecture can have one active link. Replacing it, turning it off or deleting the lecture invalidates the earlier link. Saved edits stay private until you publish a new snapshot. Revocation stops future reads. A recipient can keep copies they already downloaded. The local server binds to `127.0.0.1`, so a link from this setup opens on this computer. Sharing across devices requires a reachable deployment. [Complete F12 source changes](docs/F12-source.md)

## Your recording library

[Open the library](http://127.0.0.1:3000/library) and create an account with an email and password. Upload a recording or add a YouTube link. Search your titles, transcript text and notes, move cards into subject folders, mark favourites, or sort by date, title or duration. Folder names can be created when moving a card. With `GEMINI_API_KEY` and `FAST_MODEL` configured, new recordings receive suggested tags. **Suggest tags** refreshes them from the available transcript and notes.

Passwords use bcrypt. A signed JWT in an HttpOnly cookie identifies a revocable seven-day session. The API checks ownership for lecture content, job status and media. Deletion asks for confirmation and removes the lecture and its files. When two titles in one account use the same underlying recording, its audio stays available until the last title is deleted. Files locked by the operating system are queued for cleanup. [bcrypt documentation](https://pypi.org/project/bcrypt/) · [PyJWT documentation](https://pyjwt.readthedocs.io/en/stable/usage.html)

### Import a pre-account library

Recordings created before F11 have no owner. On the computer that holds the database, create the destination account, then run the following from **backend** with that account’s email. This assigns all previously unowned recordings to that account. Older recordings with no saved date show their import date. Running it again skips already assigned recordings.

```powershell
..\.venv\Scripts\python.exe -m scripts.import_legacy_library --email "your-account@example.com"
```

[Complete F11 source changes](docs/F11-source.md)

## Study in another language

Open a lecture or meeting and choose **Notes & study language**. Hindi, English, Tamil, Telugu, Bengali and Marathi are available. Open **Notes** to read the summary, sections and attached slide readings. In **Study**, the selection applies to the current quiz or flashcard deck. You can switch languages halfway through a quiz or after flipping a card. Your selected answers, review timestamps and card ratings stay attached to the same items.

Translation uses the root `.env` settings `GEMINI_API_KEY` and `LLM_MODEL`. Restart FastAPI after changing them. The first request sends the visible activity’s saved material to Gemini in bounded batches. The prompt asks for the language’s usual script and retains familiar English technical terms where clearer. Equations in math delimiters, inline code and slide formulas are preserved by the backend. SQLite caches each translated section, question or card by its content, language and model.

Select **Original** to edit your notes. After you save an edit, the next translation uses the new text. If a translation fails, the original stays available and **Retry translation** tries again. [Complete F10 source changes](docs/F10-source.md)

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

From the **backend** folder, run `..\.venv\Scripts\python.exe -m pytest -q` (macOS/Linux: `../.venv/bin/python -m pytest -q`). With ffmpeg, ffprobe and the PDF export dependencies installed, expect **130 passed**. Export tests cover all four materials, formatting, empty documents, stale previews, account isolation, token rotation and revocation.

With Chrome installed, run `.\.venv\Scripts\python.exe frontend\tests\transcript_smoke.py` from the project root while Next.js is running. A temporary API and simulated providers exercise the lecture workspace, downloads in all three formats, clipboard handling, the guest reader and link revocation.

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

## lecturelens/backend/app/main.py

````python
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import SQLModel, Session, select

from app.config import Settings
from app.db import engine
from app.models import ChatTurn, Job, Notebook, SlideSource, StudySet, Transcript
from app.routes import chat, jobs, lectures, listen, notes, slides, study, transcripts, translation, uploads, youtube
from app.routes import auth, export, library


def create_app(settings: Settings, database=engine) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        settings.upload_dir.mkdir(parents=True, exist_ok=True)
        SQLModel.metadata.create_all(database)
        app.state.signing_key = auth.initialize(database)
        library.remove_pending(database, settings.upload_dir)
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

    app = FastAPI(title="LectureLens", version="0.12.0", lifespan=lifespan)
    app.state.settings = settings
    app.state.engine = database
    # Send large files straight to the local API so Next.js does not buffer the upload.
    app.add_middleware(CORSMiddleware, allow_origins=auth.ORIGINS, allow_credentials=True,
                       allow_methods=["GET", "POST", "PATCH", "DELETE"], allow_headers=["Content-Type", "X-File-Name", "X-Title"])

    @app.middleware("http")
    async def private_responses(request: Request, call_next):
        origin = request.headers.get("origin")
        if request.method not in {"GET", "HEAD", "OPTIONS"} and origin and origin not in auth.ORIGINS:
            return JSONResponse({"detail": "Untrusted request origin."}, status_code=403)
        response = await call_next(request)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "private, no-store"
        return response

    app.include_router(auth.router)
    app.include_router(export.public)
    app.include_router(library.router)
    app.include_router(uploads.router)
    app.include_router(youtube.router)
    app.include_router(jobs.router)
    for module in (lectures, transcripts, notes, slides, study, chat, listen, translation, export):
        app.include_router(module.router, dependencies=[Depends(auth.owned_lecture)])

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "service": "LectureLens"}

    return app


app = create_app(Settings())
````

## lecturelens/backend/app/models.py

````python
import time
from uuid import uuid4

from sqlalchemy import UniqueConstraint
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
    owner_id: str | None = Field(default=None, foreign_key="account.id", index=True)
    created_at: int = Field(default_factory=lambda: int(time.time()))
    subject: str = ""
    favourite: bool = False
    tags_json: str = "[]"


class Account(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    email: str = Field(unique=True, index=True)
    password_hash: str


class LoginSession(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    owner_id: str = Field(foreign_key="account.id", index=True)
    expires: int


class SigningKey(SQLModel, table=True):
    id: int = Field(primary_key=True)
    secret: str


class PendingRemoval(SQLModel, table=True):
    path: str = Field(primary_key=True)


class SharedExport(SQLModel, table=True):
    lecture_id: str = Field(foreign_key="lecture.id", primary_key=True)
    token: str = Field(unique=True, index=True)
    version: str
    snapshot: str


class AudioChunk(SQLModel, table=True):
    job_id: str = Field(foreign_key="job.id", primary_key=True)
    number: int = Field(primary_key=True)
    path: str
    start_seconds: float
    end_seconds: float


class YouTubeSource(SQLModel, table=True):
    # A separate table keeps existing local-file jobs compatible without a migration.
    job_id: str = Field(foreign_key="job.id", primary_key=True)
    url: str
    label: str | None = None


class Transcript(SQLModel, table=True):
    lecture_id: str = Field(foreign_key="lecture.id", primary_key=True)
    status: str = "working"
    error: str | None = None
    segments_json: str = "[]"
    revision: int = 0


class TranscribedChunk(SQLModel, table=True):
    job_id: str = Field(foreign_key="job.id", primary_key=True)
    language: str = Field(primary_key=True)
    model: str = Field(primary_key=True)
    window: str = Field(primary_key=True)
    segments_json: str


class LinkedVideo(SQLModel):
    url: str
    label: str | None


class SlideSource(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("lecture_id", "digest"),)
    id: str = Field(default_factory=new_id, primary_key=True)
    lecture_id: str = Field(foreign_key="lecture.id", index=True)
    digest: str
    kind: str
    name: str
    path: str
    status: str = "working"
    error: str | None = None


class Slide(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    source_id: str = Field(foreign_key="slidesource.id", index=True)
    number: int
    seconds: float | None = None
    path: str
    analysis: str | None = None


class Notebook(SQLModel, table=True):
    lecture_id: str = Field(foreign_key="lecture.id", primary_key=True)
    status: str = "working"
    revision: int = 0
    sections_json: str = "[]"
    error: str | None = None


class NoteCache(SQLModel, table=True):
    digest: str = Field(primary_key=True)
    result: str


class StudySet(SQLModel, table=True):
    lecture_id: str = Field(foreign_key="lecture.id", primary_key=True)
    variant: str = Field(primary_key=True)
    status: str = "working"
    source_revision: int = 0
    content: str | None = None
    ratings: str = "{}"
    error: str | None = None


class JobView(SQLModel):
    id: str
    status: str
    step: str
    percent: int
    error: str | None
    duration_seconds: float | None
    chunk_count: int
    lecture_id: str | None = None
    youtube: LinkedVideo | None = None


class ChatEmbedding(SQLModel, table=True):
    digest: str = Field(primary_key=True)
    vector_json: str


class ChatTurn(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("lecture_id", "request_id"),)
    id: int | None = Field(default=None, primary_key=True)
    lecture_id: str = Field(foreign_key="lecture.id", index=True)
    request_id: str
    question: str
    status: str = "working"
    passages_json: str = "[]"
    general: str | None = None
    error: str | None = None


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

## lecturelens/backend/app/pipeline/export.py

````python
import hashlib
import json
import re
from typing import Literal

from markdown_it import MarkdownIt
from mdit_py_plugins.dollarmath import dollarmath_plugin
from pydantic import BaseModel
from sqlmodel import Session

from app.ai.translation import Language
from app.models import Lecture, Notebook, StudySet, Transcript
from app.pipeline.translation import translated_unit
from app.routes.notes import view

Material = Literal["notes", "summary", "transcript", "flashcards"]
Kind = Literal["heading", "caption", "body", "bullet", "literal", "formula"]
markdown = MarkdownIt("commonmark", {"html": False}).use(dollarmath_plugin)


class Block(BaseModel):
    kind: Kind
    text: str


class Document(BaseModel):
    title: str
    material: Material
    language: Language | None
    blocks: list[Block]

    def version(self):
        return hashlib.sha256(self.model_dump_json().encode()).hexdigest()


def stamp(seconds):
    seconds = int(seconds)
    hours, rest = divmod(seconds, 3600)
    minutes, seconds = divmod(rest, 60)
    return (f"{hours}:" if hours else "") + f"{minutes:02}:{seconds:02}"


def build(engine, settings, lecture_id, material, language=None):
    with Session(engine) as db:
        lecture = db.get(Lecture, lecture_id)
        title, meeting = lecture.title, lecture.type == "meeting"
        transcript = db.get(Transcript, lecture_id)
        rows = json.loads(transcript.segments_json) if transcript else []
        if material == "flashcards":
            deck = db.get(StudySet, (lecture_id, "flashcards"))
            items = json.loads(deck.content)["cards"] if deck and deck.content else []
        elif material == "transcript":
            items = rows
            language = None
        else:
            book = db.get(Notebook, lecture_id)
            items = view(db, book)["sections"] if transcript else []
            if book and not transcript:
                items = json.loads(book.sections_json)
            if material == "summary":
                categories = {"discussion", "decisions"} if meeting else {"summary"}
                items = [s for s in items if s["category"] in categories]

    blocks = []
    def add(kind, value):
        if value and value.strip():
            blocks.append(Block(kind=kind, text=value))

    for i, item in enumerate(items):
        if language:
            item = translated_unit(engine, settings, language, item)
        if material == "transcript":
            add("caption", stamp(item["start_time"]) + " · " + item["speaker"])
            add("literal", item["text"])
        elif material == "flashcards":
            add("heading", f"Card {i + 1}")
            add("body", item["front"])
            add("caption", "Answer")
            add("body", item["back"])
        else:
            add("heading", item["title"])
            line = item.get("line", 0)
            if 1 <= line <= len(rows):
                add("caption", stamp(rows[line - 1]["start_time"]))
            for point in item["points"]:
                add("bullet", point)
            for action in item["actions"]:
                add("bullet", action["task"])
                add("literal", f"Owner: {action['owner']} · Deadline: {action['deadline']}")
            for slide in item.get("slides", []):
                reading = slide["reading"]
                add("caption", "Slide · " + stamp(slide["seconds"]))
                add("body", reading["title"])
                add("body", reading["text"])
                for bullet in reading["bullets"]:
                    add("bullet", bullet)
                add("body", reading["visual"])
                for formula in reading["formulas"]:
                    add("formula", formula)
            if not item["points"] and not item["actions"] and not item.get("slides"):
                add("literal", "Not mentioned in this recording.")
    return Document(title=title, material=material, language=language, blocks=blocks)


def literal_md(value):
    return re.sub(r"([\\`*_{}\[\]()<>#+!|$~.>\-])", r"\\\1", value)


def plain_prose(value):
    parts = []
    for token in markdown.parse(value):
        if token.type == "inline":
            for child in token.children or []:
                if child.type in {"text", "code_inline", "math_inline", "math_inline_double", "image"}:
                    parts.append(child.content)
                elif child.type in {"softbreak", "hardbreak"}:
                    parts.append("\n")
            parts.append("\n")
        elif token.type in {"math_block", "math_block_label", "fence", "code_block"}:
            parts.extend([token.content, "\n"])
    return "".join(parts).strip()


def text_export(doc, md=False):
    title = literal_md(doc.title) if md else doc.title
    lines = [("# " if md else "") + title, doc.material.title()]
    for block in doc.blocks:
        text = block.text
        if block.kind in {"body", "bullet"}:
            text = text if md else plain_prose(text)
        elif block.kind == "formula":
            text = "$$\n" + text + "\n$$" if md else text
        elif md:
            text = literal_md(text)
        prefix = {"heading": "## " if md else "", "bullet": "- " if md else "• "}.get(block.kind, "")
        lines.append(prefix + text)
    return "\n\n".join(lines) + "\n"
````

## lecturelens/backend/app/pipeline/export_pdf.py

````python
from html import escape
from threading import BoundedSemaphore

from playwright.sync_api import Error as BrowserError, sync_playwright

from app.config import PROJECT_ROOT
from app.pipeline.export import markdown

ASSETS = PROJECT_ROOT / "frontend" / "node_modules" / "katex" / "dist"
slots = BoundedSemaphore(2)
CSS = """
* { box-sizing: border-box } body { width:172mm; margin:0; color:#201c31; font:11pt/1.55 'Segoe UI',Arial,sans-serif;
  overflow-wrap:anywhere } header { border-bottom:2pt solid #6350a3; padding-bottom:10pt; margin-bottom:14pt }
header small { font-size:9pt; letter-spacing:.08em; color:#544483 } h1 { font-size:24pt; line-height:1.15; margin:7pt 0 }
h2 { font-size:15pt; color:#433468; margin:16pt 0 4pt; break-after:avoid } p {margin:4pt 0}
.caption { color:#565069; font-size:9pt; font-weight:600; margin:8pt 0 1pt; break-after:avoid }
.literal, pre { white-space:pre-wrap } pre {font-size:9pt} .bullet { padding-left:13pt; position:relative }
.bullet:before {content:'•';position:absolute;left:2pt;color:#6350a3} .katex-display {margin:6pt 0; text-align:left}
p {orphans:2; widows:2} .math {break-inside:avoid}
"""


def html_document(doc):
    sections = []
    for block in doc.blocks:
        text = escape(block.text)
        if block.kind in {"body", "bullet"}:
            sections.append(f'<div class="{block.kind}">{markdown.render(block.text)}</div>')
        elif block.kind == "formula":
            sections.append(f'<div class="math block">{text}</div>')
        elif block.kind == "heading":
            sections.append(f"<h2>{text}</h2>")
        else:
            sections.append(f'<p class="{block.kind}">{text}</p>')
    return ("<!doctype html><meta charset=utf-8><link rel=stylesheet href='https://pdf.invalid/katex.min.css'>"
            f"<style>{CSS}</style><header><small>LectureLens · {doc.material.title()}</small>"
            f"<h1>{escape(doc.title)}</h1></header>" + "".join(sections))


def render_pdf(doc):
    if not (ASSETS / "katex.min.js").is_file():
        raise RuntimeError("Install the frontend packages to enable PDF formulas.")
    with slots, sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except BrowserError:
            try:
                browser = pw.chromium.launch(channel="chrome")
            except BrowserError:
                raise RuntimeError("Install Chromium with python -m playwright install chromium to enable PDF export.") from None
        try:
            page = browser.new_page()
            # The renderer can load only installed KaTeX assets. All other resource requests are blocked.
            assets = {"https://pdf.invalid/katex.min.css": ASSETS / "katex.min.css"}
            assets.update({"https://pdf.invalid/fonts/" + f.name: f for f in (ASSETS / "fonts").glob("*.woff2")})
            def asset(route):
                path = assets.get(route.request.url)
                if path:
                    route.fulfill(path=path, headers={"Access-Control-Allow-Origin": "*"})
                else:
                    route.abort()
            page.route("**/*", asset)
            page.set_content(html_document(doc))
            page.add_script_tag(content=(ASSETS / "katex.min.js").read_text(encoding="utf-8"))
            page.evaluate("""async () => {
              for (const el of document.querySelectorAll('.math')) {
                katex.render(el.textContent, el, {displayMode: el.tagName === 'DIV', throwOnError:false,
                                                 trust:false, maxExpand:300});
              }
              await document.fonts.ready;
              for (const el of document.querySelectorAll('.katex')) {
                const width = el.getBoundingClientRect().width;
                if (width > document.body.clientWidth) el.style.fontSize = (document.body.clientWidth / width) + 'em';
              }
            }""")
            return page.pdf(format="A4", print_background=True, display_header_footer=True,
                            margin={"top":"17mm", "bottom":"18mm", "left":"19mm", "right":"19mm"},
                            header_template="<span></span>", footer_template=(
                                '<div style="width:100%;text-align:right;margin-right:19mm;font:9px sans-serif;color:#575168">'
                                'LectureLens &nbsp; · &nbsp; <span class="pageNumber"></span> / <span class="totalPages"></span></div>'))
        finally:
            browser.close()
````

## lecturelens/backend/app/routes/export.py

````python
import re
import secrets
from typing import Literal
from urllib.parse import quote

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlmodel import Session, select

from app.ai.client import AIError
from app.ai.translation import Language
from app.models import SharedExport
from app.pipeline.export import Document, Material, build, text_export
from app.pipeline.export_pdf import render_pdf

router = APIRouter(prefix="/api/lectures/{lecture_id}/export")
public = APIRouter(prefix="/api/shared")


class Selection(BaseModel):
    material: Material
    language: Language | None = None


class Version(Selection):
    version: str = Field(pattern=r"^[a-f0-9]{64}$")


class Publish(Version):
    previous: str | None = Field(default=None, max_length=64)


class Link(BaseModel):
    token: str = Field(min_length=43, max_length=43)


def document(request, lecture_id, body):
    try:
        doc = build(request.app.state.engine, request.app.state.settings, lecture_id, body.material, body.language)
    except AIError as exc:
        raise HTTPException(503, str(exc)) from None
    if isinstance(body, Version) and doc.version() != body.version:
        raise HTTPException(409, "The saved material changed. Reload the preview before continuing.")
    return doc


@router.post("/preview")
def preview(lecture_id: str, body: Selection, request: Request):
    doc = document(request, lecture_id, body)
    return {"document": doc, "version": doc.version(), "plain": text_export(doc) if doc.blocks else ""}


@router.post("/download/{format}")
def download(lecture_id: str, format: Literal["pdf", "md", "txt"], body: Version, request: Request):
    doc = document(request, lecture_id, body)
    if not doc.blocks:
        raise HTTPException(409, "Generate or save this material first.")
    try:
        data = render_pdf(doc) if format == "pdf" else text_export(doc, md=format == "md")
    except RuntimeError as exc:
        raise HTTPException(503, str(exc)) from None
    title = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "-", doc.title).strip(" .")[:90] or "Lecture"
    filename = f"{title} - {doc.material}.{format}"
    return Response(data, media_type={"pdf":"application/pdf", "md":"text/markdown", "txt":"text/plain"}[format],
                    headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename, safe='')}"})


def info(row):
    if not row:
        return None
    doc = Document.model_validate_json(row.snapshot)
    return {"token": row.token, "material": doc.material, "language": doc.language, "version": row.version}


@router.get("/share")
def share_status(lecture_id: str, request: Request):
    with Session(request.app.state.engine) as db:
        return info(db.get(SharedExport, lecture_id))


@router.post("/share")
def publish(lecture_id: str, body: Publish, request: Request):
    doc = document(request, lecture_id, body)
    if not doc.blocks:
        raise HTTPException(409, "Generate or save this material first.")
    with Session(request.app.state.engine) as db:
        db.execute(text("BEGIN IMMEDIATE"))
        row = db.get(SharedExport, lecture_id)
        if row and row.version == body.version:
            return info(row)
        if (row.token if row else None) != body.previous:
            raise HTTPException(409, "The active link changed. Reload the preview and share settings.")
        row = row or SharedExport(lecture_id=lecture_id)
        row.token, row.version, row.snapshot = secrets.token_urlsafe(32), body.version, doc.model_dump_json()
        db.add(row)
        db.commit()
        return info(row)


@router.delete("/share")
def revoke(lecture_id: str, body: Link, request: Request):
    with Session(request.app.state.engine) as db:
        db.execute(text("BEGIN IMMEDIATE"))
        row = db.get(SharedExport, lecture_id)
        if row and row.token != body.token:
            raise HTTPException(409, "The active link changed. Reload the share settings.")
        if row:
            db.delete(row)
        db.commit()
    return {"revoked": True}


@public.post("/read", response_model=Document)
def shared(body: Link, request: Request):
    # A fragment in the browser URL keeps the bearer token out of navigation and API access logs.
    with Session(request.app.state.engine) as db:
        row = db.exec(select(SharedExport).where(SharedExport.token == body.token)).first()
        if not row:
            raise HTTPException(404, "This share link is unavailable.")
        return Document.model_validate_json(row.snapshot)
````

## lecturelens/backend/app/routes/library.py

````python
import json
import shutil
from pathlib import Path
from threading import Lock
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import delete, text
from sqlmodel import Session, select

from app.ai.client import AIError
from app.ai.tags import suggest
from app.models import (AudioChunk, ChatTurn, Job, Lecture, Notebook, PendingRemoval, Slide, SlideSource,
                        SharedExport, StudySet, TranscribedChunk, Transcript, YouTubeSource)
from app.pipeline.notes import cached
from app.routes.auth import active_reads, current_account, access_lock

router = APIRouter(prefix="/api/library")
cleanup_lock = Lock()


def owned(db, lecture_id, owner):
    row = db.get(Lecture, lecture_id)
    if not row or row.owner_id != owner:
        raise HTTPException(404, "Lecture not found.")
    return row


def card(row, job):
    return dict(id=row.id, title=row.title, subject=row.subject, type=row.type, date=row.created_at,
                favourite=row.favourite, tags=json.loads(row.tags_json), duration=job.duration_seconds, status=job.status)


def searchable(segments, sections):
    for segment in json.loads(segments or "[]"):
        yield segment.get("text", "")
    for section in json.loads(sections or "[]"):
        yield section.get("title", "")
        yield from section.get("points", [])
        for action in section.get("actions", []):
            yield from action.values()


@router.get("")
def library(request: Request, q: str = "", subject: str = "", favourites: bool = False,
            sort: Literal["newest", "oldest", "title", "duration"] = "newest", owner: str = Depends(current_account)):
    with Session(request.app.state.engine) as db:
        subjects = db.exec(select(Lecture.subject).where(Lecture.owner_id == owner, Lecture.subject != "")
                           .distinct().order_by(Lecture.subject)).all()
        query = select(Lecture, Job).join(Job).where(Lecture.owner_id == owner)
        if subject:
            query = query.where(Lecture.subject == subject)
        if favourites:
            query = query.where(Lecture.favourite.is_(True))
        needle = q.strip().casefold()
        if needle:
            query = query.add_columns(Transcript.segments_json, Notebook.sections_json).outerjoin(
                Transcript, Transcript.lecture_id == Lecture.id).outerjoin(Notebook, Notebook.lecture_id == Lecture.id)
        rows = []
        order = {"oldest": Lecture.created_at, "newest": Lecture.created_at.desc(),
                 "duration": Job.duration_seconds.desc(), "title": Lecture.title.collate("NOCASE")}
        for row, job, *content in db.exec(query.order_by(order[sort], Lecture.id)):
            if needle and needle not in row.title.casefold() and not any(needle in s.casefold() for s in searchable(*content)):
                continue
            rows.append(card(row, job))
        return {"lectures": rows, "subjects": subjects}


class Change(BaseModel):
    subject: str | None = Field(default=None, max_length=80)
    favourite: bool | None = None


@router.patch("/{lecture_id}")
def organize(lecture_id: str, body: Change, request: Request, owner: str = Depends(current_account)):
    with Session(request.app.state.engine) as db:
        db.execute(text("BEGIN IMMEDIATE"))
        row = owned(db, lecture_id, owner)
        if body.subject is not None:
            row.subject = body.subject.strip()
        if body.favourite is not None:
            row.favourite = body.favourite
        db.commit()
        return card(row, db.get(Job, row.job_id))


def tags_for(engine, settings, lecture_id, owner, automatic=False):
    with Session(engine) as db:
        row = owned(db, lecture_id, owner)
        if automatic and row.tags_json != "[]":
            return
        title = row.title
        book, transcript = db.get(Notebook, lecture_id), db.get(Transcript, lecture_id)
        evidence = " ".join(searchable(transcript.segments_json if transcript else None,
                                       book.sections_json if book else None))[:4500]
    tags = cached(engine, ["tags-v1", settings.fast_model, title, evidence], lambda: suggest(settings, title, evidence))
    with Session(engine) as db:
        row = owned(db, lecture_id, owner)
        row.tags_json = json.dumps(tags, ensure_ascii=False)
        db.commit()
        return tags


def auto_tags(engine, settings, lecture_id, owner):
    if settings.fast_model and settings.gemini_api_key.get_secret_value():
        try:
            tags_for(engine, settings, lecture_id, owner, automatic=True)
        except Exception:
            # Tagging is optional. The dashboard can retry independently of a successful upload.
            return


@router.post("/{lecture_id}/tags")
def refresh_tags(lecture_id: str, request: Request, owner: str = Depends(current_account)):
    try:
        return tags_for(request.app.state.engine, request.app.state.settings, lecture_id, owner)
    except AIError as exc:
        raise HTTPException(503, str(exc)) from None


def remove_pending(engine, root):
    # After a Windows file lock or interrupted shutdown, retry the committed cleanup on startup.
    with cleanup_lock, Session(engine) as db:
        for item in db.exec(select(PendingRemoval)).all():
            target = (root / item.path).resolve()
            if target == root or not target.is_relative_to(root):
                raise RuntimeError("Unsafe cleanup path.")
            try:
                if target.is_dir():
                    shutil.rmtree(target)
                else:
                    target.unlink(missing_ok=True)
            except OSError:
                continue
            db.delete(item)
        db.commit()


@router.delete("/{lecture_id}")
def remove(lecture_id: str, request: Request, confirm: bool = False, owner: str = Depends(current_account)):
    engine, root = request.app.state.engine, request.app.state.settings.upload_dir
    with access_lock, Session(engine) as db:
        db.execute(text("BEGIN IMMEDIATE"))
        row = owned(db, lecture_id, owner)
        if not confirm:
            raise HTTPException(409, "Confirm deletion of this recording.")
        job = db.get(Job, row.job_id)
        if active_reads.get(lecture_id) or job.status in {"queued", "processing"}:
            raise HTTPException(409, "This recording is in use. Try again after processing or playback finishes.")
        folders = [Path("narration") / lecture_id]
        for source in db.exec(select(SlideSource).where(SlideSource.lecture_id == lecture_id)).all():
            folders.append(Path("slides") / source.id)
            db.execute(delete(Slide).where(Slide.source_id == source.id))
        for model in [SharedExport, SlideSource, ChatTurn, StudySet, Notebook, Transcript]:
            db.execute(delete(model).where(model.lecture_id == lecture_id))
        db.delete(row)
        db.flush()
        if not db.exec(select(Lecture.id).where(Lecture.job_id == job.id)).first():
            if job.source_path:
                folder = Path(job.source_path).parent
                if len(folder.parts) != 1 or not folder.name.startswith("media-"):
                    raise HTTPException(409, "Unexpected recording storage path. Files were preserved.")
                folders.append(folder)
            for model in [AudioChunk, TranscribedChunk, YouTubeSource]:
                db.execute(delete(model).where(model.job_id == job.id))
            db.delete(job)
        for folder in folders:
            target = (root / folder).resolve()
            if target == root or not target.is_relative_to(root):
                raise HTTPException(409, "Unexpected recording storage path.")
            db.merge(PendingRemoval(path=folder.as_posix()))
        db.commit()
    remove_pending(engine, root)
    return {"deleted": True}
````

## lecturelens/backend/requirements.txt

````text
fastapi==0.165.0
bcrypt==5.0.0
PyJWT==2.15.1
uvicorn==0.54.0
sqlmodel==0.0.50
pydantic==2.14.4
pydantic-settings==2.16.3
google-genai==3.6.1
pytest==9.2.0
httpx==0.29.0
pillow==13.0.0
pypdfium2==5.15.2
playwright==1.65.2
markdown-it-py==4.3.0
mdit-py-plugins==0.7.0
````

## lecturelens/backend/tests/test_exports.py

````python
import json
from contextlib import closing
from unittest.mock import patch

import pypdfium2 as pdfium
import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.config import Settings
from app.db import open_database
from app.main import create_app
from app.models import Job, Lecture, Notebook, StudySet, Transcript
from signed_client import OWNER, signed_client

ROOT = "/api/lectures/one/export"
SECRET = "private transcript phrase"


@pytest.fixture
def api(tmp_path):
    engine = open_database(tmp_path / "export.db")
    settings = Settings(_env_file=None, upload_dir=tmp_path / "media", llm_model="offline", gemini_api_key="")
    with signed_client(create_app(settings, engine)) as client:
        with Session(engine) as db:
            db.add(Job(id="job", digest="job", source_path="", status="done"))
            for key in ["one", "empty"]:
                db.add(Lecture(id=key, owner_id=OWNER, job_id="job", title="Motion / गति", type="lecture", language="hi"))
            db.add(Transcript(lecture_id="one", status="ready", segments_json=json.dumps([
                dict(start_time=65, end_time=70, speaker="Mira", text=SECRET)])))
            sections = [dict(title="Overview", category="summary", line=1, points=["A **saved** point."], actions=[]),
                        dict(title="Velocity", category="formulas", line=1, points=["Use $v=d/t$."], actions=[])]
            db.add(Notebook(lecture_id="one", status="ready", sections_json=json.dumps(sections)))
            db.add(StudySet(lecture_id="one", variant="flashcards", status="ready",
                            content=json.dumps({"cards": [dict(front="Define velocity", back="Displacement per time.")]})))
            db.commit()
        yield client
    engine.dispose()


def selection(api, material="notes", **extra):
    body = dict(material=material, **extra)
    res = api.post(ROOT + "/preview", json=body)
    assert res.is_success, res.text
    return dict(body, version=res.json()["version"])


@pytest.mark.parametrize("kind,visible,absent", [
    ("summary", "saved point", "Velocity"), ("notes", "Velocity", SECRET),
    ("transcript", SECRET, "saved point"), ("flashcards", "Displacement per time.", SECRET)])
def test_formats_and_clipboard(api, kind, visible, absent):
    body = selection(api, kind)
    preview = api.post(ROOT + "/preview", json=body).json()
    plain = api.post(ROOT + "/download/txt", json=body)
    assert plain.text == preview["plain"] and visible in plain.text and absent not in plain.text
    md = api.post(ROOT + "/download/md", json=body)
    assert md.text.startswith("# ") and "attachment;" in md.headers["content-disposition"]
    if kind == "notes":
        assert "**saved**" in md.text and "$v=d/t$" in md.text and "01:05" in md.text
    if kind == "transcript":
        assert "01:05 · Mira" in plain.text


def test_pdf_readable(api):
    res = api.post(ROOT + "/download/pdf", json=selection(api))
    assert res.headers["content-type"] == "application/pdf" and res.content.startswith(b"%PDF")
    with pdfium.PdfDocument(res.content) as doc, closing(doc[0]) as page, closing(page.get_textpage()) as text:
        content = text.get_text_bounded()
        assert "Motion" in content and "Velocity" in content and "saved point" in content


def test_translated_cards_meeting_summary_and_empty(api):
    def substitute(settings, language, phrases):
        return ["हिन्दी " + p for p in phrases]
    with patch("app.pipeline.translation.translate", side_effect=substitute):
        body = selection(api, "flashcards", language="hi")
        assert "हिन्दी" in api.post(ROOT + "/download/txt", json=body).text
    other = ROOT.replace("one", "empty")
    empty = api.post(other + "/preview", json={"material": "summary"}).json()
    assert empty["document"]["blocks"] == [] and empty["plain"] == ""
    assert api.post(other + "/share", json=dict(material="summary", version=empty["version"])).status_code == 409
    with Session(api.app.state.engine) as db:
        db.get(Lecture, "one").type = "meeting"
        rows = [dict(title="Agreed", category="decisions", line=1, points=["Publish Friday"], actions=[]),
                dict(title="Follow up", category="actions", line=1, points=[],
                     actions=[dict(task="Review", owner="Mira", deadline="Thursday")])]
        db.get(Notebook, "one").sections_json = json.dumps(rows)
        db.commit()
    assert "Publish Friday" in api.post(ROOT + "/download/txt", json=selection(api, "summary")).text
    assert "Owner: Mira" in api.post(ROOT + "/download/txt", json=selection(api)).text


def test_snapshot_revocation_rotation_stale_and_access(api):
    preview = selection(api, "summary")
    first = api.post(ROOT + "/share", json=preview).json()
    assert len(first["token"]) == 43 and api.post(ROOT + "/share", json=preview).json() == first
    read = lambda token: api.post("/api/shared/read", json={"token": token})
    with Session(api.app.state.engine) as db:
        book = db.get(Notebook, "one")
        rows = json.loads(book.sections_json)
        rows[0]["points"] = ["New version"]
        book.sections_json = json.dumps(rows)
        db.commit()
    assert api.post(ROOT + "/download/txt", json=preview).status_code == 409
    assert "New version" not in read(first["token"]).text
    with TestClient(api.app) as guest:
        assert guest.get(ROOT + "/share").status_code == 401
        public = guest.post("/api/shared/read", json={"token": first["token"]})
        assert public.is_success and "no-store" in public.headers["cache-control"] and SECRET not in public.text
        assert set(public.json()) == {"title", "material", "language", "blocks"}
        assert guest.post("/api/auth/signup", json={"email": "guest@example.test", "password": "local-second-user"}).is_success
        assert guest.post(ROOT + "/preview", json=preview).status_code == 404
        assert guest.request("DELETE", ROOT + "/share", json={"token": first["token"]}).status_code == 404
    second = api.post(ROOT + "/share", json=dict(selection(api, "summary"), previous=first["token"])).json()
    assert second["token"] != first["token"] and read(first["token"]).status_code == 404
    assert api.request("DELETE", ROOT + "/share", json={"token": first["token"]}).status_code == 409
    assert api.request("DELETE", ROOT + "/share", json={"token": second["token"]}).is_success
    assert read(second["token"]).status_code == 404
    last = api.post(ROOT + "/share", json=selection(api)).json()
    assert api.delete("/api/library/one?confirm=true").is_success
    assert read(last["token"]).status_code == 404
````

## lecturelens/frontend/app/api/shared/read/route.ts

````typescript
import { NextResponse } from "next/server";

// Forward only the public read operation, without a visitor's account cookies.
export async function POST(request: Request) {
  const data = await request.json().catch(() => null);
  if (!data || typeof data.token !== "string" || !/^[A-Za-z0-9_-]{43}$/.test(data.token))
    return NextResponse.json({ detail: "Invalid share link." }, { status: 404 });
  try {
    const result = await fetch("http://127.0.0.1:8000/api/shared/read", { method: "POST", cache: "no-store",
      headers: { "Content-Type": "application/json" }, body: JSON.stringify({ token: data.token }) });
    return new Response(result.body, { status: result.status, headers: { "Content-Type": "application/json", "Cache-Control": "no-store" } });
  } catch {
    return NextResponse.json({ detail: "The sharing service is unavailable." }, { status: 503 });
  }
}
````

## lecturelens/frontend/app/shared/page.tsx

````tsx
import type { Metadata } from "next";
import { SharedDocument } from "@/components/shared-document";

export const metadata: Metadata = { title: "Shared document | LectureLens", robots: { index: false, follow: false }, referrer: "no-referrer" };

export default function SharedPage() {
  return <main className="shared-page"><a className="brand" href="/">LectureLens</a><SharedDocument/></main>;
}
````

## lecturelens/frontend/components/export-document.tsx

````tsx
import { NoteText } from "./note-text";

export const materials = { notes: "Notes", summary: "Summary", transcript: "Transcript", flashcards: "Flashcards" };
export type Material = keyof typeof materials;
export type DocumentData = { title: string; material: Material; language: string | null;
  blocks: { kind: "heading" | "caption" | "body" | "bullet" | "literal" | "formula"; text: string }[] };

export function ExportDocument({ doc }: { doc: DocumentData }) {
  return <article className="export-document" aria-label="Document preview" lang={doc.language || undefined}>
    <header><p>{materials[doc.material]}</p><h2>{doc.title}</h2></header>
    {doc.blocks.map(({ kind, text }, i) => {
      if (kind === "heading") return <h3 key={i}>{text}</h3>;
      if (kind === "caption" || kind === "literal") return <p className={kind} key={i}>{text}</p>;
      return <div className={kind} key={i}><NoteText text={kind === "formula" ? "$$\n" + text + "\n$$" : text}/></div>;
    })}
  </article>;
}
````

## lecturelens/frontend/components/export-panel.tsx

````tsx
"use client";

import { useEffect, useState } from "react";
import { Download, Share2 } from "lucide-react";
import { Button } from "./ui/button";
import { ExportDocument, materials, type DocumentData, type Material } from "./export-document";
import { apiFetch } from "@/lib/api";
import "./export.css";

type Preview = { document: DocumentData; version: string; plain: string };
type Share = { token: string; version: string; material: Material; language: string | null };

async function request(url: string, method = "GET", body?: object, signal?: AbortSignal) {
  const response = await apiFetch(url, { method, signal, headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined });
  if (!response.ok) {
    const detail = (await response.json().catch(() => ({}))).detail;
    throw new Error(typeof detail === "string" ? detail : "Could not complete this request.");
  }
  return response;
}

export function ExportPanel({ base, language }: { base: string; language: string }) {
  const [material, select] = useState<Material>("notes");
  const [format, setFormat] = useState("pdf");
  const [preview, setPreview] = useState<Preview | null>(null);
  const [share, setShare] = useState<Share | null>(null);
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [manual, setManual] = useState("");
  const [epoch, reload] = useState(0);
  const target = material === "transcript" ? null : language || null;
  const url = base + "/export";
  useEffect(() => {
    const abort = new AbortController();
    setLoaded(false); setPreview(null); setShare(null); setError(""); setMessage(""); setManual("");
    async function read() {
      try {
        const link: Share | null = await (await request(url + "/share", "GET", undefined, abort.signal)).json();
        if (abort.signal.aborted) return;
        setShare(link); setLoaded(true);
        const result: Preview = await (await request(url + "/preview", "POST", { material, language: target }, abort.signal)).json();
        if (!abort.signal.aborted) setPreview(result);
      } catch (e) {
        if (!abort.signal.aborted) setError(e instanceof Error ? e.message : "Could not load this material.");
      }
    }
    void read();
    return () => abort.abort();
  }, [url, material, target, epoch]);

  const link = share ? location.origin + "/shared#" + share.token : "";
  const ready = !!preview?.document.blocks.length && preview.document.material === material && preview.document.language === target;
  async function act(action: "download" | "copy" | "publish" | "revoke" | "link") {
    setBusy(true); setError(""); setMessage(""); setManual("");
    const selection = { material, language: target, version: preview?.version };
    try {
      if (action === "copy" || action === "link") {
        const value = action === "link" ? link : preview!.plain;
        try { await navigator.clipboard.writeText(value); setMessage(action === "link" ? "Link copied." : "Plain text copied."); }
        catch { setManual(value); setMessage("Select the text below and copy it."); }
      } else if (action === "download") {
        const res = await request(url + "/download/" + format, "POST", selection);
        const href = URL.createObjectURL(await res.blob());
        const anchor = document.createElement("a");
        anchor.href = href;
        anchor.download = preview!.document.title.replace(/[<>:"/\\|?*\u0000-\u001f]/g, "-").slice(0, 90) + " - " + material + "." + format;
        document.body.append(anchor); anchor.click(); anchor.remove();
        window.setTimeout(() => URL.revokeObjectURL(href), 30000);
        setMessage("Download started.");
      } else if (action === "publish") {
        const res = await request(url + "/share", "POST", { ...selection, previous: share?.token ?? null });
        setShare(await res.json()); setMessage("Read-only link ready.");
      } else if (share) {
        await request(url + "/share", "DELETE", { token: share.token });
        setShare(null); setMessage("Share link turned off.");
      }
    } catch (e) { setError(e instanceof Error ? e.message : "Request failed."); }
    finally { setBusy(false); }
  }
  return <section className="panel export-panel" aria-label="Export and share">
    <h2><Download size={21}/>Export &amp; share</h2>
    <div className="export-controls">
      <label><span id="export-material-label">Material</span><select aria-labelledby="export-material-label" disabled={busy} value={material} onChange={e => select(e.target.value as Material)}>
        {(Object.keys(materials) as Material[]).map(key => <option key={key} value={key}>{materials[key]}</option>)}</select></label>
      <label><span id="export-format-label">File format</span><select aria-labelledby="export-format-label" disabled={busy} value={format} onChange={e => setFormat(e.target.value)}>
        <option value="pdf">PDF</option><option value="md">Markdown</option><option value="txt">Plain text</option></select></label>
      <Button disabled={!ready || busy} onClick={() => void act("download")}>Download file</Button>
      <button disabled={!ready || busy} onClick={() => void act("copy")}>Copy text</button>
    </div>
    {error && <p role="alert">{error} <button onClick={() => reload(n => n + 1)}>Reload preview</button></p>}
    {message && <p role="status">{message}</p>}
    {manual && <label>Copy manually<textarea readOnly value={manual} onFocus={e => e.currentTarget.select()}/></label>}
    {!preview && !error && <p role="status">Loading saved material…</p>}
    {preview && !ready && <p>There is no saved {materials[material].toLowerCase()} to export yet.</p>}
    {ready && preview && <div className="preview-frame" tabIndex={0} aria-label="Scrollable preview"><ExportDocument doc={preview.document}/></div>}
    <div className="share-controls"><h3><Share2 size={17}/>Read-only link</h3>
      <p>Anyone with the link can read the selected snapshot. Later edits stay private.</p>
      {share && <><label>Active link · {materials[share.material]}<input readOnly value={link} onFocus={e => e.currentTarget.select()}/></label>
        <button disabled={busy} onClick={() => void act("link")}>Copy link</button>
        <button disabled={busy} onClick={() => void act("revoke")}>Turn off link</button></>}
      {(!share || share.version !== preview?.version) && <Button disabled={!ready || busy || !loaded}
        onClick={() => void act("publish")}>{share ? "Replace active link with this snapshot" : "Create share link"}</Button>}
    </div>
  </section>;
}
````

## lecturelens/frontend/components/export.css

````css
.export-panel { display: grid; align-content: start; gap: 1rem; min-width: 0; }
.export-panel h2, .share-controls h3 { display: flex; align-items: center; gap: .55rem; }
.export-controls, .share-controls { display: flex; flex-wrap: wrap; align-items: end; gap: .65rem; }
.export-panel label { display: grid; gap: .3rem; font-size: .9rem; font-weight: 600; min-width: 0; }
.export-panel select, .export-panel input, .export-panel textarea { padding: .42rem .65rem; border: 1px solid #bdb4cd; border-radius: .45rem; background: white; max-width: 100%; }
.export-controls button, .share-controls button { border: 1px solid #bdb4cd; border-radius: .5rem; padding: .45rem .8rem; }
.export-panel button:disabled { opacity: .55; }
.share-controls h3, .share-controls p, .share-controls label { flex-basis: 100%; }
.preview-frame { max-height: 56vh; overflow: auto; border: 1px solid #d5cede; border-radius: .65rem; }
.export-document { min-width: 0; padding: clamp(1rem, 4vw, 2.5rem); background: white; color: #282135; overflow-wrap: anywhere; line-height: 1.55; }
.export-document header { border-bottom: 2px solid #7663a8; margin-bottom: 1.2rem; padding-bottom: .7rem; position: static; }
.export-document header p, .export-document .caption { color: #594d70; font-weight: 600; font-size: .88rem; }
.export-document h2 { font-size: 1.65rem; line-height: 1.2; }
.export-document h3 { font-size: 1.14rem; margin: 1.1rem 0 .3rem; font-weight: 650; }
.export-document .bullet { position: relative; padding-left: 1rem; margin: .3rem 0; }
.export-document .bullet::before { content: "•"; position: absolute; left: 0; color: #65508d; }
.export-document .literal { white-space: pre-wrap; }
.export-document .caption { margin-top: .6rem; }
.export-document pre, .export-document .katex-display { overflow: auto; }
.shared-page { max-width: 53rem; margin: 2rem auto; padding: 0 1rem; }
.shared-page .export-document { margin-top: 1rem; border: 1px solid #d5cede; border-radius: .8rem; }
````

## lecturelens/frontend/components/shared-document.tsx

````tsx
"use client";

import { useEffect, useState } from "react";
import { ExportDocument, type DocumentData } from "./export-document";
import "./export.css";

export function SharedDocument() {
  const [doc, setDoc] = useState<DocumentData | null>(null);
  const [message, setMessage] = useState("Opening shared document…");
  useEffect(() => {
    let request: AbortController | undefined;
    let current = "";
    async function read() {
      request?.abort();
      const controller = new AbortController();
      request = controller;
      const token = location.hash.slice(1);
      if (token !== current) { setDoc(null); current = token; }
      if (!/^[A-Za-z0-9_-]{43}$/.test(token)) { setMessage("This share link is unavailable."); return; }
      try {
        const res = await fetch("/api/shared/read", { method: "POST", cache: "no-store", credentials: "omit",
          headers: { "Content-Type": "application/json" }, body: JSON.stringify({ token }), signal: controller.signal });
        if (!res.ok) throw new Error(res.status === 404 ? "This share link is unavailable." : "Could not load this shared document.");
        const data = await res.json();
        if (!controller.signal.aborted) { setDoc(data); setMessage(""); }
      } catch (e) {
        if (!controller.signal.aborted) { setDoc(null); setMessage(e instanceof Error ? e.message : "Could not open this link."); }
      }
    }
    void read();
    const refresh = () => { if (!document.hidden) void read(); };
    const timer = window.setInterval(refresh, 30000);
    window.addEventListener("hashchange", read); document.addEventListener("visibilitychange", refresh);
    return () => { request?.abort(); clearInterval(timer); window.removeEventListener("hashchange", read); document.removeEventListener("visibilitychange", refresh); };
  }, []);
  return doc ? <ExportDocument doc={doc}/> : <p role="status">{message}</p>;
}
````

## lecturelens/frontend/components/transcript-desk.tsx

````tsx
"use client";

import { apiFetch, apiRoot } from "@/lib/api";

import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { TranscriptPlayer } from "@/components/transcript-player";
import { NotePanel } from "@/components/note-panel";
import { SlidePanel } from "@/components/slide-panel";
import { StudyPanel } from "@/components/study-panel";
import { LectureChat } from "@/components/lecture-chat";
import { ListenPanel } from "@/components/listen-panel";
import { ExportPanel } from "@/components/export-panel";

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
  const base = apiRoot() + "/lectures/" + encodeURIComponent(id);
  const [data, setData] = useState<Data | null>(null);
  const [epoch, refresh] = useState(0);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [time, setTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [search, setSearch] = useState("");
  const [draft, setDraft] = useState<Draft | null>(null);
  const [language, setLanguage] = useState("");
  const [page, setPage] = useState<"transcript" | "notes" | "slides" | "study" | "chat" | "listen" | "export">("transcript");
  const seek = useRef<((seconds: number) => void) | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    async function read() {
      try {
        const res = await apiFetch(base + "/transcript", { signal: controller.signal, cache: "no-store" });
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
      const res = await apiFetch(base + "/transcript", { method, headers: { "Content-Type": "application/json" },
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
    <label className="material-language">Notes &amp; study language
      <select value={language} onChange={event => setLanguage(event.target.value)}>
        <option value="">Original</option>
        <option value="hi">हिन्दी · Hindi</option><option value="en">English</option>
        <option value="ta">தமிழ் · Tamil</option><option value="te">తెలుగు · Telugu</option>
        <option value="bn">বাংলা · Bengali</option><option value="mr">मराठी · Marathi</option>
      </select>
    </label>
    <div className="desk-switch" role="group" aria-label="Lecture views">
      <button aria-pressed={page === "transcript"} onClick={() => setPage("transcript")}>Transcript</button>
      <button aria-pressed={page === "notes"} onClick={() => setPage("notes")}>Notes</button>
      <button aria-pressed={page === "slides"} onClick={() => setPage("slides")}>Slides</button>
      <button aria-pressed={page === "study"} onClick={() => setPage("study")}>Study</button>
      <button aria-pressed={page === "chat"} onClick={() => setPage("chat")}>Chat</button>
      <button aria-pressed={page === "listen"} onClick={() => setPage("listen")}>Listen</button>
      <button aria-pressed={page === "export"} onClick={() => setPage("export")}>Export &amp; share</button>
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
        <NotePanel base={base} language={language} active={page === "notes"} ready={data.status === "ready"}
          transcriptRevision={data.revision} segments={data.segments} seek={seek}/>
      </div>
      <div hidden={page !== "slides"}>
        <SlidePanel base={base} active={page === "slides"} current={time} seek={seek}/>
      </div>
      <div hidden={page !== "study"}>
        <StudyPanel base={base} language={language} active={page === "study"} ready={data.status === "ready"} hasSpeech={!!data.segments.length}
          revision={data.revision} onReview={seconds => { setSearch(""); setPage("transcript"); seek.current?.(seconds); }}/>
      </div>
      <div hidden={page !== "chat"}>
        <LectureChat base={base} active={page === "chat"} seek={seconds => seek.current?.(seconds)}/>
      </div>
      {page === "listen" && <ListenPanel base={base}/>}
      {page === "export" && <ExportPanel key={language} base={base} language={language}/>}
    </div>
  </>;
}
````

## lecturelens/frontend/tests/transcript_smoke.py

````python
"""Run against the local Next.js site. Use a temporary real API and a fake speech provider."""
import io
import sys
import wave
from pathlib import Path
from unittest.mock import patch

from local_api import temporary_api, route_api
from PIL import Image, ImageDraw
from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
from app.ai.stt import Segment
from app.ai.chat import Answer, SupportedPoint
from app.ai.client import AIError
from app.ai.study import Deck, Exam, MindMap, Quiz
from app.ai.vision import SlideReading
from app.ai.notes import Action, GROUPS, Section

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
    language = page.get_by_label("Notes & study language")
    panel.get_by_role("radio").nth(1).check()
    language.select_option("hi")
    expect(panel.get_by_text("क्षेत्रफल", exact=True)).to_be_visible()
    expect(panel.get_by_role("radio").nth(1)).to_be_checked()
    for i in range(5):
        panel.get_by_role("radio").nth(1 if i == 0 else 0).check()
        panel.get_by_role("button", name="Finish quiz" if i == 4 else "Next question").click()
    expect(panel.get_by_role("heading", name="Score 4 / 5")).to_be_visible()
    language.select_option("")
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
    language.select_option("ta")
    expect(panel.get_by_text("காலத்திற்கான இடப்பெயர்ச்சி.")).to_be_visible()
    panel.get_by_role("button", name="Know it", exact=True).click()
    expect(panel.get_by_text("1 known · 0 to review · 1 unrated")).to_be_visible()
    language.select_option("")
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


def sample_translation(settings, language, phrases):
    if language == "te":
        raise AIError("Gemini quota reached. Wait and retry generation.")
    words = {"hi": {"Area": "क्षेत्रफल"}, "ta": {"Displacement per time.": "காலத்திற்கான இடப்பெயர்ச்சி."},
             "bn": {"My formula": "আমার সূত্র", "Distance": "দূরত্ব"}}
    return [words.get(language, {}).get(phrase, phrase) for phrase in phrases]


def check_translation(page):
    language = page.get_by_label("Notes & study language")
    language.select_option("bn")
    expect(page.get_by_role("heading", name="আমার সূত্র")).to_be_visible()
    expect(page.locator("article[data-category=summary]").get_by_text("দূরত্ব")).to_be_visible()
    formula = page.locator("article[data-category=formulas]")
    expect(formula.locator(".katex")).to_be_visible()
    formula.get_by_role("button", name="Seek to 00:02 for আমার সূত্র").click()
    page.wait_for_function("Math.abs(document.querySelector('audio').currentTime - 2) < .1")
    language.select_option("te")
    expect(page.get_by_role("button", name="Retry translation")).to_be_visible()
    expect(formula.get_by_role("heading", name="My formula")).to_be_visible()
    language.select_option("")
    expect(formula.get_by_role("button", name="Edit section")).to_be_visible()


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


def check_export(page, port):
    page.get_by_role("button", name="Export & share").click()
    panel = page.get_by_role("region", name="Export and share")
    expect(panel.locator(".katex").first).to_be_visible()
    panel.get_by_label("Material", exact=True).select_option("summary")
    expect(panel.get_by_role("heading", name="summary", exact=True)).to_be_visible()
    # Exercise the copy handler without overwriting the user's operating-system clipboard.
    page.evaluate("Object.defineProperty(navigator, 'clipboard', { configurable:true, value:{writeText: async t => window.copiedText=t} })")
    panel.get_by_role("button", name="Copy text", exact=True).click()
    assert "Distance" in page.evaluate("window.copiedText")
    for value in ["md", "txt", "pdf"]:
        panel.get_by_label("File format").select_option(value)
        with page.expect_download(timeout=45000) as download:
            panel.get_by_role("button", name="Download file").click()
        data = download.value.path().read_bytes()
        assert download.value.suggested_filename.endswith("." + value)
        if value == "pdf":
            assert data.startswith(b"%PDF")
        else:
            assert b"Distance" in data
    panel.get_by_role("button", name="Create share link").click()
    link = panel.get_by_label("Active link", exact=False)
    expect(link).to_be_visible()
    guest = page.context.browser.new_page()
    # Route the public reader to the same disposable API as the owner.
    guest.route("**/api/shared/read", lambda route: route.fulfill(response=route.fetch(
        url=f"http://127.0.0.1:{port}/api/shared/read")))
    guest.goto(link.input_value())
    expect(guest.get_by_text("Distance", exact=True)).to_be_visible()
    expect(guest.get_by_role("button")).to_have_count(0)
    panel.get_by_role("button", name="Turn off link").click()
    expect(link).to_have_count(0)
    guest.reload()
    expect(guest.get_by_text("This share link is unavailable.")).to_be_visible()
    guest.close()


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
    check_translation(page)
    check_slides(page)
    check_chat(page)
    check_study(page)
    check_export(page, port)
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
    route_api(page, port)
    page.goto(BASE + "/new")
    page.get_by_role("link", name="Create an account").click()
    page.get_by_label("Email", exact=True).fill("reader@example.test")
    page.get_by_label("Password", exact=True).fill("test-browser-password")
    expect(page.locator("form")).to_have_attribute("method", "post")
    page.get_by_role("button", name="Create account").click()
    page.wait_for_url(BASE + "/new", timeout=20000)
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
    page.goto(BASE + "/library")
    card = page.locator("article").filter(has=page.get_by_role("link", name="Transcript test", exact=True))
    card.get_by_role("button", name="Move to folder").click()
    card.get_by_label("Folder name").fill("Physics")
    card.get_by_role("button", name="Save folder").click()
    expect(card.get_by_text("Physics", exact=True)).to_be_visible()
    card.get_by_role("button", name="Favourite Transcript test").click()
    expect(card.get_by_role("button", name="Favourite Transcript test")).to_have_attribute("aria-pressed", "true")
    page.get_by_label("Search recordings").fill("One more correction")
    page.get_by_role("button", name="Favourites", exact=True).click()
    expect(card).to_be_visible()
    page.once("dialog", lambda dialog: dialog.dismiss())
    card.get_by_role("button", name="Delete").click()
    expect(card).to_be_visible()
    page.once("dialog", lambda dialog: dialog.accept())
    card.get_by_role("button", name="Delete").click()
    expect(card).to_have_count(0)
    page.get_by_role("button", name="Sign out").click()
    expect(page.get_by_role("heading", name="Sign in")).to_be_visible()
    assert not errors, errors
    page.close()


def check_youtube(browser, port):
    page = browser.new_page()
    assert page.request.post(f"http://127.0.0.1:{port}/api/auth/login",
                             data=dict(email="reader@example.test", password="test-browser-password")).ok
    route_api(page, port)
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
    with temporary_api(stt_model="offline-test", llm_model="offline-test", tts_model="offline-test") as port:
        with patch("app.pipeline.transcribe.transcribe_chunk", return_value=LINES), \
                patch("app.routes.youtube.describe_youtube", return_value="Sample video"), \
                patch("app.pipeline.notes.compose", side_effect=sample_notes), \
                patch("app.pipeline.listen.synthesize", side_effect=sample_audio), \
                patch("app.pipeline.translation.translate", side_effect=sample_translation), \
                patch("app.pipeline.study.generate_material", side_effect=sample_study), \
                patch("app.pipeline.chat.embed", side_effect=lambda settings, texts: [[1., 0.] for _ in texts]), \
                patch("app.pipeline.chat.answer", side_effect=sample_chat), \
                patch("app.pipeline.chat.general_explanation", return_value="General background from the offline provider."), \
                patch("app.pipeline.slides.read_slide", return_value=SlideReading(title="Velocity",
                      text="Distance over time", bullets=[], visual="", formulas=["v=d/t"])), sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chrome", headless=True)
            try:
                check(browser, port)
                check_youtube(browser, port)
            finally:
                browser.close()


if __name__ == "__main__":
    main()
    print("Passed lecture workspace, three export downloads, clipboard handling, guest sharing, link revocation and library checks.")
````
