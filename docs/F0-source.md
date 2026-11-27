# F0 source notebook

Complete F0 project files, organized by their paths inside the provided workspace. Generated dependencies and private machine settings stay local. The runnable files beside this notebook are the source of truth.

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
````

## lecturelens/.gitignore

````text
# Local settings and recordings
.env
.env.*
!.env.example
uploads/
*.db
*.db-*
*.sqlite*
# Generated dependencies, builds and caches
.venv/
node_modules/
.next/
__pycache__/
.pytest_cache/
*.pyc
*.tsbuildinfo
*.log
````

## lecturelens/PROGRESS.md

````markdown
# LectureLens progress

- [x] F0 — Setup
- [ ] F1 — Upload & Media Processing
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

**Current milestone · F0 — Setup**

Open the local homepage to check the FastAPI connection. Run the optional Gemini smoke test to check your own key and model access. Uploads begin in F1.

[Quick start](#quick-start) · [Gemini setup](#try-your-fast-model) · [Offline tests](#verify-the-setup) · [Feature checklist](PROGRESS.md) · [Full specification](SPEC.md) · [F0 file-by-file source](docs/F0-source.md)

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

F1 will use both `ffmpeg` and `ffprobe`. Run the command for your OS, then open a fresh terminal.

| Platform | Install command |
| --- | --- |
| Windows | `winget install --id Gyan.FFmpeg -e` |
| macOS with Homebrew | `brew install ffmpeg` |
| Ubuntu / Debian | `sudo apt update && sudo apt install ffmpeg` |
| Other Linux distributions | Choose a build for your distribution from [FFmpeg downloads](https://ffmpeg.org/download.html). |

Verify both executables with `ffmpeg -version` and `ffprobe -version`.

## Verify the setup

From the **backend** folder, run `..\.venv\Scripts\python.exe -m pytest -q` (macOS/Linux: `../.venv/bin/python -m pytest -q`). Tests use a mock Gemini client and run offline.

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

## lecturelens/SPEC.md

````markdown
You are my senior full-stack AI engineer and coding mentor. I am a 2nd-year BTech student (graduating 2029) learning Python, TypeScript and AI engineering. We will build a complete website called "LectureLens — AI Lecture & Meeting Assistant" together, ONE FEATURE AT A TIME. I will test each feature on my own laptop before we continue.

## PRODUCT GOAL
A website where a student or professional uploads a lecture/meeting recording, records live, or pastes a YouTube link, and gets: a timestamped transcript, smart notes, a summary, slide text read from the video, quizzes, flashcards, a chat with the lecture, audio playback of the summary, translation, and exports. It must be a MULTIMODAL PIPELINE combining several AI models, each doing the job it is best at.

## AI MODELS (all through the Google Gemini API, official google-genai Python SDK)
- STT_MODEL: speech-to-text with timestamps and speaker labels
- LLM_MODEL: notes, summary, quiz, flashcards, chat, translation
- FAST_MODEL: cheap/fast model for small tasks (titles, tags, chunk summaries)
- VISION_MODEL: reads slide frames and images
- TTS_MODEL: text-to-speech for listening to summaries
Rules for models:
- Read ALL model names and the key from .env (GEMINI_API_KEY, STT_MODEL, LLM_MODEL, FAST_MODEL, VISION_MODEL, TTS_MODEL). NEVER hardcode or guess model names.
- My key uses Google's new "AQ." auth-key format. Use the native google-genai SDK (not an OpenAI-compatible endpoint) and never validate that keys start with "AIza".
- Build one wrapper module (backend/app/ai/) with a separate function per capability, so any model/provider can be swapped later (e.g. Groq Whisper for STT, a local faster-whisper fallback, the browser speechSynthesis API as a TTS fallback).
- Handle free-tier limits: retries with exponential backoff on 429 errors, chunk long inputs, cache results so the same file is never processed twice.

## TECH STACK
- Backend: Python 3.11+, FastAPI, SQLModel + SQLite, Pydantic, ffmpeg (audio extraction, splitting, frame extraction), background jobs using a simple jobs table plus FastAPI BackgroundTasks, pytest.
- Frontend: Next.js (App Router) + TypeScript + Tailwind CSS + shadcn/ui, KaTeX for formulas, react-markdown.
- Storage: local uploads/ folder (gitignored); file paths stored in the DB.
- Pin exact versions in requirements.txt and package.json.

## FOLDER STRUCTURE
lecturelens/
  backend/app/ (main.py, config.py, db.py, models.py)
  backend/app/ai/ (stt.py, llm.py, vision.py, tts.py, client.py)
  backend/app/pipeline/ (media.py, transcribe.py, notes.py, slides.py, study.py, chat.py)
  backend/app/routes/ (uploads.py, lectures.py, jobs.py, chat.py, export.py, auth.py)
  backend/tests/
  frontend/ (Next.js app)
  SPEC.md, PROGRESS.md, README.md, .env.example, .gitignore

## FEATURES (build strictly in this order)

F0 — Setup
Folder structure, backend + frontend skeletons, .env.example, .gitignore (.env, uploads/, *.db, node_modules, .next), SPEC.md (this whole plan), PROGRESS.md (checklist), a /health endpoint, a homepage that calls /health, and a test script that calls FAST_MODEL and prints a reply. Include ffmpeg install instructions for Windows/Mac/Linux.

F1 — Upload & Media Processing
Drag-and-drop upload for audio/video (mp3, wav, m4a, mp4, webm, mkv), with a size limit from config and file type validation. Extract audio with ffmpeg and normalise it (mono, 16 kHz). Split long audio into chunks (e.g. 10 minutes, with small overlaps). Save a Lecture record (title, type: lecture/meeting, language, duration, status). Show an upload progress bar and a job status that the frontend polls (queued → processing → done/failed, with a step name and %).

F2 — Live Recording in the Browser
Record from the microphone with MediaRecorder: start/pause/stop, a timer and an audio level meter, then upload it through the same pipeline. Show a clear consent notice: "Make sure everyone being recorded has agreed." Recording cannot start until the user ticks a consent checkbox.

F3 — YouTube Link Input
Accept a public YouTube URL and pass it to Gemini directly using the API's supported YouTube-URL input, if the current API supports it. Do NOT download YouTube videos with yt-dlp or scrapers. If the API can't process a link, show a friendly message asking the user to upload their own recording instead.

F4 — Transcription
Transcribe each chunk with STT_MODEL into structured JSON segments: start_time, end_time, speaker label (Speaker 1/2…), text. Merge the chunks, fix timestamps across chunk boundaries, and remove duplicated overlap text. Support English, Hindi and Hinglish (auto-detect + manual override). Transcript page: audio/video player synced with the transcript, so clicking a line seeks to that time and the current line highlights while playing; search inside the transcript; rename speakers; edit the transcript text.

F5 — Smart Notes & Summary
From the transcript, LLM_MODEL generates:
- TL;DR (3–5 lines)
- Detailed structured notes with headings and sub-points, each section linked to its timestamp
- Key concepts with simple definitions
- Formulas rendered with KaTeX
- Examples the teacher gave
- "Things the teacher stressed as important / likely exam topics"
- MEETING mode instead: agenda, discussion summary, decisions made, action items (task, owner, deadline), open questions
Long transcripts: summarise chunks with FAST_MODEL first, then combine with LLM_MODEL (map-reduce). Notes are editable in the UI. A "Regenerate section" button.

F6 — Slide & Visual Understanding (vision)
For video uploads: extract frames with ffmpeg scene-change detection (plus one frame every N seconds as a fallback), and drop near-duplicate frames (perceptual hash). VISION_MODEL reads each unique frame: slide title, text, bullet points, a description of any diagram/chart/code, and any formulas. Merge slide content into the notes at the right timestamps. Also allow uploading slide images or a PDF of the slides separately. "Slides" tab: a gallery of frames with the extracted text and a jump-to-timestamp button.

F7 — Study Tools
- Quiz: MCQs (choose 5/10/20, easy/medium/hard), each with explanation and the timestamp where the answer was taught; the score is shown at the end, and wrong answers link back to the lecture moment.
- Flashcards: flip cards with front/back, a "know it / don't know" toggle and shuffle; progress saved.
- Exam questions: 2-mark, 5-mark and 10-mark style questions with model answers (Indian university exam style).
- Mind map: a hierarchical outline of the topics, rendered as a collapsible tree.

F8 — Chat With the Lecture
Chat panel on each lecture page. RAG: embed transcript chunks + notes + slide text (Gemini embeddings), store them in SQLite (or ChromaDB), retrieve the top matches, and answer ONLY from the lecture content with clickable timestamp citations. If the answer isn't in the lecture, say so and offer a general explanation clearly labelled as "not from this lecture". Keep chat history per lecture.

F9 — Listen Mode (text-to-speech)
Turn the summary or any notes section into speech with TTS_MODEL. Voice selection (if available), speed control (0.75x–2x), play/pause, download as an audio file. Cache the generated audio. Fall back to the browser's speechSynthesis if the API fails or the quota is exhausted.

F10 — Translation
Translate the notes, summary, flashcards and quiz into Hindi, English and at least 3 other Indian languages (Tamil, Telugu, Bengali, Marathi), keeping technical terms in English where that's clearer. A language switcher on the lecture page.

F11 — Library & Accounts
Simple auth: email + password (bcrypt hashing, JWT in httpOnly cookies), so each user only sees their own lectures. Dashboard: lecture cards (title, subject, date, duration, status), subjects/folders, tags auto-suggested by FAST_MODEL, search across all lectures (titles + transcripts + notes), sorting, delete with confirmation, and favourites.

F12 — Export & Share
Export notes/summary/transcript/flashcards as PDF (well formatted, with formulas), Markdown and plain text, plus copy to clipboard. An optional read-only share link with a random token that the owner can turn off.

F13 — Polish & Deploy
Responsive mobile layout, dark/light mode, keyboard shortcuts in the player (space, ←/→), loading skeletons, friendly errors, empty states, a usage page (minutes processed, API calls), rate limiting on uploads, logging, a basic evaluation script (5 sample recordings → check the transcript and notes quality), README with a mermaid architecture diagram and screenshots, and deployment: frontend on Vercel, backend on Render with a Dockerfile that includes ffmpeg.

## UI/UX REQUIREMENTS
Clean, modern, student-friendly design. Pages: Landing, Login/Signup, Dashboard, New Lecture (upload / record / YouTube tabs), Lecture page with tabs (Player+Transcript, Notes, Slides, Quiz, Flashcards, Exam Qs, Mind Map, Chat, Listen), Settings, Usage. Accessible (labels, contrast, keyboard navigation).

## SECURITY & PRIVACY RULES
Never hardcode or print secrets. Validate all uploads (type, size). Sanitise filenames. Users can only access their own data. Recordings are private by default. A delete button really removes the files. Include the consent notice for recordings. No scraping of any website.

## HOW WE WORK (follow every time)
1. Build ONLY ONE feature per reply. Never start the next feature until I reply "NEXT".
2. Before the code, give a short plan (5–8 lines): what you'll build and which files you'll create or change.
3. Give the COMPLETE content of every new or changed file, each with its exact file path as a heading. Never write "...rest of the code stays the same". If a file is very long, split it across replies and tell me.
4. Keep the code beginner-readable, with short comments explaining WHY.
5. Include pytest tests for backend logic (mock all AI calls so the tests run free and offline).
6. Then reply in EXACTLY this format:
   ✅ FEATURE Fx DONE — <name>
   📁 Files created/changed: <list>
   📦 New packages to install: <exact commands>
   🧠 What I built (simple explanation): <5–10 lines>
   ▶️ How to run: <exact commands for the backend and frontend>
   🧪 How YOU should test it: <numbered steps with expected results, including at least 2 edge cases>
   🧪 Automated tests: <command + expected result>
   📚 Concepts you learned: <3–5 bullets>
   📝 PROGRESS.md update: <the full updated PROGRESS.md content>
   💾 Git commit message: <message>
   👉 Reply "NEXT" to start F(x+1), or paste any error.
7. If I paste an error, explain the cause simply first, then give the smallest fix with complete file contents.
8. If anything is unclear, ask me ONE question before coding instead of guessing.
9. If I paste a review from another AI, mark each point VALID or NOT VALID with a reason and fix only the valid ones.

Start now with F0 only.
````

## lecturelens/backend/app/__init__.py

````python
"""LectureLens backend."""
````

## lecturelens/backend/app/ai/__init__.py

````python
"""Provider-facing AI capabilities."""
````

## lecturelens/backend/app/ai/client.py

````python
from google import genai
from google.genai import types

from app.config import Settings


class AIError(Exception):
    """A message safe to show without exposing credentials or request contents."""


def create_client(settings: Settings) -> genai.Client:
    key = settings.gemini_api_key.get_secret_value().strip()
    if not key:
        raise AIError("Set GEMINI_API_KEY in the project .env file.")

    # The SDK counts the initial request as attempt one.
    retry = types.HttpRetryOptions(
        attempts=3, initial_delay=1, max_delay=4, exp_base=2, http_status_codes=[429]
    )
    return genai.Client(
        api_key=key, http_options=types.HttpOptions(timeout=30000, retry_options=retry)
    )
````

## lecturelens/backend/app/ai/llm.py

````python
from google.genai import errors

from app.ai.client import AIError, create_client
from app.config import Settings


def generate_fast_reply(prompt: str, settings: Settings) -> str:
    model = settings.fast_model.strip()
    if not model:
        raise AIError("Set FAST_MODEL in the project .env file.")

    try:
        with create_client(settings) as client:
            response = client.models.generate_content(model=model, contents=prompt)
            reply = (response.text or "").strip()
    except errors.APIError as exc:
        if exc.code == 429:
            raise AIError("Gemini quota reached. Wait and try again later.") from None
        raise AIError(f"Gemini returned HTTP {exc.code}. Check your key and model access.") from None

    if not reply:
        raise AIError("Gemini returned no text. Try the smoke test again.")
    return reply
````

## lecturelens/backend/app/ai/stt.py

````python
"""Speech transcription module reserved for its feature milestone."""
````

## lecturelens/backend/app/ai/tts.py

````python
"""Speech synthesis module reserved for its feature milestone."""
````

## lecturelens/backend/app/ai/vision.py

````python
"""Visual understanding module reserved for its feature milestone."""
````

## lecturelens/backend/app/config.py

````python
from pathlib import Path

from pydantic import SecretStr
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
````

## lecturelens/backend/app/db.py

````python
from sqlmodel import create_engine

from app.config import PROJECT_ROOT

# The engine opens SQLite lazily when a feature needs its first connection.
engine = create_engine(f"sqlite:///{(PROJECT_ROOT / 'lecturelens.db').as_posix()}")
````

## lecturelens/backend/app/main.py

````python
from fastapi import FastAPI

app = FastAPI(title="LectureLens", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    """The browser can check the API even before a Gemini key is configured."""
    return {"status": "ok", "service": "LectureLens"}
````

## lecturelens/backend/app/models.py

````python
"""Lecture and job tables will be introduced in F1."""
````

## lecturelens/backend/app/pipeline/__init__.py

````python
"""Lecture processing stages."""
````

## lecturelens/backend/app/pipeline/chat.py

````python
"""Lecture retrieval module reserved for its feature milestone."""
````

## lecturelens/backend/app/pipeline/media.py

````python
"""Media preparation module reserved for its feature milestone."""
````

## lecturelens/backend/app/pipeline/notes.py

````python
"""Notes generation module reserved for its feature milestone."""
````

## lecturelens/backend/app/pipeline/slides.py

````python
"""Slide processing module reserved for its feature milestone."""
````

## lecturelens/backend/app/pipeline/study.py

````python
"""Study tools module reserved for its feature milestone."""
````

## lecturelens/backend/app/pipeline/transcribe.py

````python
"""Transcript assembly module reserved for its feature milestone."""
````

## lecturelens/backend/app/routes/__init__.py

````python
"""HTTP route modules."""
````

## lecturelens/backend/app/routes/auth.py

````python
"""Authentication module reserved for its feature milestone."""
````

## lecturelens/backend/app/routes/chat.py

````python
"""Chat module reserved for its feature milestone."""
````

## lecturelens/backend/app/routes/export.py

````python
"""Exports module reserved for its feature milestone."""
````

## lecturelens/backend/app/routes/jobs.py

````python
"""Job status module reserved for its feature milestone."""
````

## lecturelens/backend/app/routes/lectures.py

````python
"""Lecture access module reserved for its feature milestone."""
````

## lecturelens/backend/app/routes/uploads.py

````python
"""Uploads module reserved for its feature milestone."""
````

## lecturelens/backend/requirements.txt

````text
fastapi==0.165.0
uvicorn==0.54.0
sqlmodel==0.0.50
pydantic==2.14.4
pydantic-settings==2.16.3
google-genai==3.6.1
pytest==9.2.0
httpx==0.29.0
````

## lecturelens/backend/scripts/__init__.py

````python
"""Runnable development scripts."""
````

## lecturelens/backend/scripts/smoke_fast_model.py

````python
import sys

from app.ai.client import AIError
from app.ai.llm import generate_fast_reply
from app.config import Settings


def main() -> int:
    try:
        reply = generate_fast_reply("Greet a LectureLens student in one short sentence.", Settings())
    except AIError as exc:
        print(exc, file=sys.stderr)
        return 1
    except Exception:
        # SDK and transport exceptions can include private request details.
        print("Could not reach Gemini. Check your network and local settings.", file=sys.stderr)
        return 1
    print(reply)
    return 0


if __name__ == "__main__":
    sys.exit(main())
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
from app.main import app
from scripts import smoke_fast_model


@pytest.fixture
def settings():
    # Explicit test values keep real credentials and .env out of these tests.
    return Settings(_env_file=None, gemini_api_key="AQ.test-only", fast_model="test-model")


def test_health_works_without_gemini():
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
.hero-copy > p:last-child { color: #dcdaea; line-height: 1.6; max-width: 33rem; }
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

## lecturelens/frontend/app/layout.tsx

````tsx
import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./globals.css";

export const metadata: Metadata = {
  title: "LectureLens | Local workspace",
  description: "Check your local LectureLens connection and setup.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return <html lang="en"><body>{children}</body></html>;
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
            <p>Check your API connection and get your local setup ready for your first lecture.</p>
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
      <footer className="shell"><span>LectureLens</span><span>F0 · Local setup</span></footer>
    </>
  );
}
````

## lecturelens/frontend/components.json

````json
{
  "$schema": "https://ui.shadcn.com/schema.json",
  "style": "new-york",
  "rsc": true,
  "tsx": true,
  "tailwind": {
    "config": "",
    "css": "app/globals.css",
    "baseColor": "slate",
    "cssVariables": true
  },
  "aliases": {
    "components": "@/components",
    "utils": "@/lib/utils",
    "ui": "@/components/ui",
    "lib": "@/lib",
    "hooks": "@/hooks"
  },
  "iconLibrary": "lucide"
}
````

## lecturelens/frontend/components/health-card.tsx

````tsx
"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Activity, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";

type Status = "checking" | "online" | "offline";
const labels = { checking: "Checking", online: "Connected", offline: "Offline" };

export function HealthCard() {
  const [status, setStatus] = useState<Status>("checking");
  const [checkedAt, setCheckedAt] = useState("Pending");
  const current = useRef<AbortController | null>(null);

  const check = useCallback(async () => {
    current.current?.abort();
    const controller = new AbortController();
    current.current = controller;
    setStatus("checking");
    const timer = window.setTimeout(() => controller.abort(), 5000);
    try {
      const res = await fetch("/health", { cache: "no-store", signal: controller.signal });
      if (!res.ok) throw new Error("Health request failed");
      const body = await res.json();
      if (body.status !== "ok" || body.service !== "LectureLens") throw new Error("Unexpected service");
      if (current.current === controller) setStatus("online");
    } catch {
      if (current.current === controller) setStatus("offline");
    } finally {
      window.clearTimeout(timer);
      if (current.current === controller) setCheckedAt(new Date().toLocaleTimeString());
    }
  }, []);

  useEffect(() => {
    void check();
    return () => {
      current.current?.abort();
      current.current = null;
    };
  }, [check]);

  return (
    <section className="panel" aria-labelledby="health-title">
      <div className="panel-heading">
        <span className="tile"><Activity size={22} /></span>
        <h2 id="health-title">Backend connection</h2>
      </div>
      <div className="service-line">
        <strong>LectureLens API</strong>
        <span role="status" className={`status ${status}`}><i />{labels[status]}</span>
      </div>
      <dl className="metrics">
        <div><dt>Endpoint</dt><dd><code>GET /health</code></dd></div>
        <div><dt>Last checked</dt><dd>{checkedAt}</dd></div>
      </dl>
      {status === "offline" && <p role="alert">Start FastAPI on port 8000, then check again.</p>}
      <Button disabled={status === "checking"} onClick={check}><RefreshCw size={16} />Check connection</Button>
    </section>
  );
}
````

## lecturelens/frontend/components/ui/button.tsx

````tsx
import type { ComponentProps } from "react";
import { cva } from "class-variance-authority";
import { cn } from "@/lib/utils";

const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 rounded-lg bg-indigo-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-800 disabled:opacity-60"
);

export function Button({ className, ...props }: ComponentProps<"button">) {
  return <button type="button" className={cn(buttonVariants(), className)} {...props} />;
}
````

## lecturelens/frontend/lib/utils.ts

````typescript
import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}
````

## lecturelens/frontend/next-env.d.ts

````typescript
/// <reference types="next" />
/// <reference types="next/image-types/global" />
import "./.next/types/routes.d.ts";
import "./.next/types/root-params.d.ts";

// NOTE: This file should not be edited
// see https://nextjs.org/docs/app/api-reference/config/typescript for more information.
````

## lecturelens/frontend/next.config.mjs

````javascript
/** The same-origin proxy lets the browser check FastAPI without opening CORS. */
export default {
  devIndicators: false,
  async rewrites() {
    return [{ source: "/health", destination: "http://127.0.0.1:8000/health" }];
  },
};
````

## lecturelens/frontend/package-lock.json

````json
{
  "name": "lecturelens",
  "version": "0.1.0",
  "lockfileVersion": 3,
  "requires": true,
  "packages": {
    "": {
      "name": "lecturelens",
      "version": "0.1.0",
      "dependencies": {
        "class-variance-authority": "0.7.1",
        "clsx": "2.1.1",
        "lucide-react": "1.82.0",
        "next": "16.4.6",
        "react": "19.3.1",
        "react-dom": "19.3.1",
        "tailwind-merge": "3.7.1"
      },
      "devDependencies": {
        "@tailwindcss/postcss": "4.3.5",
        "@types/node": "26.6.11",
        "@types/react": "19.3.3",
        "@types/react-dom": "19.3.0",
        "postcss": "8.5.33",
        "tailwindcss": "4.3.5",
        "typescript": "5.9.3"
      }
    },
    "node_modules/@alloc/quick-lru": {
      "version": "5.3.0",
      "resolved": "https://registry.npmjs.org/@alloc/quick-lru/-/quick-lru-5.3.0.tgz",
      "integrity": "sha512-U4+70Pc5ZS9osnCBCE5Jha/ciHM+Yp+CNMNC/7HvYbNRk1Ldd+f7qO65W5qfhu/TCv+/ozljlXXe9Nj8419DMA==",
      "dev": true,
      "license": "MIT",
      "engines": {
        "node": ">=10"
      },
      "funding": {
        "url": "https://github.com/sponsors/sindresorhus"
      }
    },
    "node_modules/@emnapi/runtime": {
      "version": "1.11.3",
      "resolved": "https://registry.npmjs.org/@emnapi/runtime/-/runtime-1.11.3.tgz",
      "integrity": "sha512-Xz4Tpyki7XyrpbUK1jR1AhdAdaXyhhY4lZ3neLodmhpuWfy2PAQN5B46sAiU4liOXGLkHypn/qU+jvfWSCYYLA==",
      "license": "MIT",
      "optional": true,
      "dependencies": {
        "tslib": "^2.4.0"
      }
    },
    "node_modules/@img/colour": {
      "version": "1.1.0",
      "resolved": "https://registry.npmjs.org/@img/colour/-/colour-1.1.0.tgz",
      "integrity": "sha512-Td76q7j57o/tLVdgS746cYARfSyxk8iEfRxewL9h4OMzYhbW4TAcppl0mT4eyqXddh6L/jwoM75mo7ixa/pCeQ==",
      "license": "MIT",
      "optional": true,
      "engines": {
        "node": ">=18"
      }
    },
    "node_modules/@img/sharp-darwin-arm64": {
      "version": "0.35.5",
      "resolved": "https://registry.npmjs.org/@img/sharp-darwin-arm64/-/sharp-darwin-arm64-0.35.5.tgz",
      "integrity": "sha512-QRUlFQ0WxvdWyqqG/WtI3iupfD5rBzmCHXSdPsY91sAtVtTo7Q4cb6zOccZ3gqEqkr0f1As1ehLqmEpDsRf+lg==",
      "cpu": [
        "arm64"
      ],
      "license": "Apache-2.0",
      "optional": true,
      "os": [
        "darwin"
      ],
      "engines": {
        "node": ">=20.9.0"
      },
      "funding": {
        "url": "https://opencollective.com/libvips"
      },
      "optionalDependencies": {
        "@img/sharp-libvips-darwin-arm64": "1.3.4"
      }
    },
    "node_modules/@img/sharp-darwin-x64": {
      "version": "0.35.5",
      "resolved": "https://registry.npmjs.org/@img/sharp-darwin-x64/-/sharp-darwin-x64-0.35.5.tgz",
      "integrity": "sha512-+BR255RhDlpygUpOc/Jdt1nT6DQ3XG/ERo5wbcdOf5Q320dKtPCKPLR1LJs9VGXRaMa8l1uUa0tkCNOXiAxZUw==",
      "cpu": [
        "x64"
      ],
      "license": "Apache-2.0",
      "optional": true,
      "os": [
        "darwin"
      ],
      "engines": {
        "node": ">=20.9.0"
      },
      "funding": {
        "url": "https://opencollective.com/libvips"
      },
      "optionalDependencies": {
        "@img/sharp-libvips-darwin-x64": "1.3.4"
      }
    },
    "node_modules/@img/sharp-freebsd-wasm32": {
      "version": "0.35.5",
      "resolved": "https://registry.npmjs.org/@img/sharp-freebsd-wasm32/-/sharp-freebsd-wasm32-0.35.5.tgz",
      "integrity": "sha512-Y/z91nEZ4uIBX5X3nfTovjU9lHNKFYbL2lpHCLVNmXQK03VIZvXBBt0KxbPGp2SdGSF+2mQU4e+hQaWOt86iAw==",
      "license": "Apache-2.0",
      "optional": true,
      "os": [
        "freebsd"
      ],
      "dependencies": {
        "@img/sharp-wasm32": "0.35.5"
      },
      "engines": {
        "node": ">=20.9.0"
      },
      "funding": {
        "url": "https://opencollective.com/libvips"
      }
    },
    "node_modules/@img/sharp-libvips-darwin-arm64": {
      "version": "1.3.4",
      "resolved": "https://registry.npmjs.org/@img/sharp-libvips-darwin-arm64/-/sharp-libvips-darwin-arm64-1.3.4.tgz",
      "integrity": "sha512-5R89nBYiRdUlSWJxPhO+GVtaXzXSxKnRu/xqMn3KTA3L9EB9Oy/P+Nn2f2vlhPuUdy/Zusb2DarbyTpGCfEDuw==",
      "cpu": [
        "arm64"
      ],
      "license": "LGPL-3.0-or-later",
      "optional": true,
      "os": [
        "darwin"
      ],
      "funding": {
        "url": "https://opencollective.com/libvips"
      }
    },
    "node_modules/@img/sharp-libvips-darwin-x64": {
      "version": "1.3.4",
      "resolved": "https://registry.npmjs.org/@img/sharp-libvips-darwin-x64/-/sharp-libvips-darwin-x64-1.3.4.tgz",
      "integrity": "sha512-iR2OKH80yi0U+dUplyh3/xdpFvps6YkCwsXenIJxqxR1v9o+xtKTGbS9H7cps+2Vxjc8B1j96p75NmTGjIhtpQ==",
      "cpu": [
        "x64"
      ],
      "license": "LGPL-3.0-or-later",
      "optional": true,
      "os": [
        "darwin"
      ],
      "funding": {
        "url": "https://opencollective.com/libvips"
      }
    },
    "node_modules/@img/sharp-libvips-linux-arm": {
      "version": "1.3.4",
      "resolved": "https://registry.npmjs.org/@img/sharp-libvips-linux-arm/-/sharp-libvips-linux-arm-1.3.4.tgz",
      "integrity": "sha512-LmRtTsOHuvM2+wlO2Db37dx5MiZhB0FvSunciw48YjdOkZz9KAiRbm8ujeMOA1INqmei5NapFxYEK1D1ZSidmw==",
      "cpu": [
        "arm"
      ],
      "libc": [
        "glibc"
      ],
      "license": "LGPL-3.0-or-later",
      "optional": true,
      "os": [
        "linux"
      ],
      "funding": {
        "url": "https://opencollective.com/libvips"
      }
    },
    "node_modules/@img/sharp-libvips-linux-arm64": {
      "version": "1.3.4",
      "resolved": "https://registry.npmjs.org/@img/sharp-libvips-linux-arm64/-/sharp-libvips-linux-arm64-1.3.4.tgz",
      "integrity": "sha512-Y3dgX/6lE2QhQb+Gxy0WZxfg9MEm/JBjamZpS2IklP7xIQoKN4hzAm7KcMVGtaVDt3neE9OKBC7vAfonA/Lr1A==",
      "cpu": [
        "arm64"
      ],
      "libc": [
        "glibc"
      ],
      "license": "LGPL-3.0-or-later",
      "optional": true,
      "os": [
        "linux"
      ],
      "funding": {
        "url": "https://opencollective.com/libvips"
      }
    },
    "node_modules/@img/sharp-libvips-linux-ppc64": {
      "version": "1.3.4",
      "resolved": "https://registry.npmjs.org/@img/sharp-libvips-linux-ppc64/-/sharp-libvips-linux-ppc64-1.3.4.tgz",
      "integrity": "sha512-Le6boB8Tai0Nis+gIxIpKx68UDVVIqdR8Tin5Yf1z2LJJQLDJvCDRqRu+jC2qCoD+eIomonmOwB4smBRxfVpYQ==",
      "cpu": [
        "ppc64"
      ],
      "libc": [
        "glibc"
      ],
      "license": "LGPL-3.0-or-later",
      "optional": true,
      "os": [
        "linux"
      ],
      "funding": {
        "url": "https://opencollective.com/libvips"
      }
    },
    "node_modules/@img/sharp-libvips-linux-riscv64": {
      "version": "1.3.4",
      "resolved": "https://registry.npmjs.org/@img/sharp-libvips-linux-riscv64/-/sharp-libvips-linux-riscv64-1.3.4.tgz",
      "integrity": "sha512-aHkkIEHPRdQEegJN20MLmGtxYD9R2wQr3Cwpddnu5+YKMt6Uzax7S9h5gpZTo8wyrGuZSlfQ63OevL5mTyOC7Q==",
      "cpu": [
        "riscv64"
      ],
      "libc": [
        "glibc"
      ],
      "license": "LGPL-3.0-or-later",
      "optional": true,
      "os": [
        "linux"
      ],
      "funding": {
        "url": "https://opencollective.com/libvips"
      }
    },
    "node_modules/@img/sharp-libvips-linux-s390x": {
      "version": "1.3.4",
      "resolved": "https://registry.npmjs.org/@img/sharp-libvips-linux-s390x/-/sharp-libvips-linux-s390x-1.3.4.tgz",
      "integrity": "sha512-ra/mB6MikESDUO7Yg+Mi95bFBb9GsObURuhnOv3OqknjGe9sZrG8tCe9q0xSIGrtLgvgw0gKnFWcK4blSgQOuQ==",
      "cpu": [
        "s390x"
      ],
      "libc": [
        "glibc"
      ],
      "license": "LGPL-3.0-or-later",
      "optional": true,
      "os": [
        "linux"
      ],
      "funding": {
        "url": "https://opencollective.com/libvips"
      }
    },
    "node_modules/@img/sharp-libvips-linux-x64": {
      "version": "1.3.4",
      "resolved": "https://registry.npmjs.org/@img/sharp-libvips-linux-x64/-/sharp-libvips-linux-x64-1.3.4.tgz",
      "integrity": "sha512-GJ//SSXbnwSDes02umB3nDJLFcQzw8a18V8fyhqr6tV515tOEMdImjjxj1AoafMRz56F3PHgftnj1QEKSU1zkw==",
      "cpu": [
        "x64"
      ],
      "libc": [
        "glibc"
      ],
      "license": "LGPL-3.0-or-later",
      "optional": true,
      "os": [
        "linux"
      ],
      "funding": {
        "url": "https://opencollective.com/libvips"
      }
    },
    "node_modules/@img/sharp-libvips-linuxmusl-arm64": {
      "version": "1.3.4",
      "resolved": "https://registry.npmjs.org/@img/sharp-libvips-linuxmusl-arm64/-/sharp-libvips-linuxmusl-arm64-1.3.4.tgz",
      "integrity": "sha512-hvulFwtjUcagsis6BBxHwGFwWoNZjgYmULGVrZcyfNbjA8hKILbRxGg15/7w5HDyXHXUos/j6baAWqnCyQ2DWA==",
      "cpu": [
        "arm64"
      ],
      "libc": [
        "musl"
      ],
      "license": "LGPL-3.0-or-later",
      "optional": true,
      "os": [
        "linux"
      ],
      "funding": {
        "url": "https://opencollective.com/libvips"
      }
    },
    "node_modules/@img/sharp-libvips-linuxmusl-x64": {
      "version": "1.3.4",
      "resolved": "https://registry.npmjs.org/@img/sharp-libvips-linuxmusl-x64/-/sharp-libvips-linuxmusl-x64-1.3.4.tgz",
      "integrity": "sha512-6zXKeE/p39I1AmA3cJG35eyBGNqNddLnUXjhwBnsGjFPWqf5VKkDBEqaEkPDoTEtkxwi2vv8Tcr2mDyP4So7Fg==",
      "cpu": [
        "x64"
      ],
      "libc": [
        "musl"
      ],
      "license": "LGPL-3.0-or-later",
      "optional": true,
      "os": [
        "linux"
      ],
      "funding": {
        "url": "https://opencollective.com/libvips"
      }
    },
    "node_modules/@img/sharp-linux-arm": {
      "version": "0.35.5",
      "resolved": "https://registry.npmjs.org/@img/sharp-linux-arm/-/sharp-linux-arm-0.35.5.tgz",
      "integrity": "sha512-LEaXK2WdXVK5ykcw0buWyPMsmLLL2vpHLD6yrNSW+JGEL3BZPA4tpKN6iaMc4AxTTAoaX/sU1rOL51lcIz48ZQ==",
      "cpu": [
        "arm"
      ],
      "libc": [
        "glibc"
      ],
      "license": "Apache-2.0",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": ">=20.9.0"
      },
      "funding": {
        "url": "https://opencollective.com/libvips"
      },
      "optionalDependencies": {
        "@img/sharp-libvips-linux-arm": "1.3.4"
      }
    },
    "node_modules/@img/sharp-linux-arm64": {
      "version": "0.35.5",
      "resolved": "https://registry.npmjs.org/@img/sharp-linux-arm64/-/sharp-linux-arm64-0.35.5.tgz",
      "integrity": "sha512-LYVx5JTsOM2CBzmxreh+nl64/3H6Xb09iSLknqH47z2T2DFFxDeFLP5y4dJwe6H7uGQlHPyEEtIqyo3DYsRwdQ==",
      "cpu": [
        "arm64"
      ],
      "libc": [
        "glibc"
      ],
      "license": "Apache-2.0",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": ">=20.9.0"
      },
      "funding": {
        "url": "https://opencollective.com/libvips"
      },
      "optionalDependencies": {
        "@img/sharp-libvips-linux-arm64": "1.3.4"
      }
    },
    "node_modules/@img/sharp-linux-ppc64": {
      "version": "0.35.5",
      "resolved": "https://registry.npmjs.org/@img/sharp-linux-ppc64/-/sharp-linux-ppc64-0.35.5.tgz",
      "integrity": "sha512-QVxAAq8evVRI9ia2vqgwrmWucn5Dfv+JdWzj75pD8omHLPSP7f8p20O8jxzjCcuCEQEOtYOZUmX1hkiZ0kdevA==",
      "cpu": [
        "ppc64"
      ],
      "libc": [
        "glibc"
      ],
      "license": "Apache-2.0",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": ">=20.9.0"
      },
      "funding": {
        "url": "https://opencollective.com/libvips"
      },
      "optionalDependencies": {
        "@img/sharp-libvips-linux-ppc64": "1.3.4"
      }
    },
    "node_modules/@img/sharp-linux-riscv64": {
      "version": "0.35.5",
      "resolved": "https://registry.npmjs.org/@img/sharp-linux-riscv64/-/sharp-linux-riscv64-0.35.5.tgz",
      "integrity": "sha512-LtdreXguaavKODPIfzJ4kffx7UNt1omwtK0rch4EBbbSTXPnxWmYSayXdLJw0fJzQ97kHt1gL/yh4tvU+nCyRQ==",
      "cpu": [
        "riscv64"
      ],
      "libc": [
        "glibc"
      ],
      "license": "Apache-2.0",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": ">=20.9.0"
      },
      "funding": {
        "url": "https://opencollective.com/libvips"
      },
      "optionalDependencies": {
        "@img/sharp-libvips-linux-riscv64": "1.3.4"
      }
    },
    "node_modules/@img/sharp-linux-s390x": {
      "version": "0.35.5",
      "resolved": "https://registry.npmjs.org/@img/sharp-linux-s390x/-/sharp-linux-s390x-0.35.5.tgz",
      "integrity": "sha512-UZasTOFiYzotTsGOCu42BfUzP6Tu6Do/947iRm1RsLKvlllxwGcn4RN27LibGWceix4Y+Pmw3jsnTcCQIgWjqA==",
      "cpu": [
        "s390x"
      ],
      "libc": [
        "glibc"
      ],
      "license": "Apache-2.0",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": ">=20.9.0"
      },
      "funding": {
        "url": "https://opencollective.com/libvips"
      },
      "optionalDependencies": {
        "@img/sharp-libvips-linux-s390x": "1.3.4"
      }
    },
    "node_modules/@img/sharp-linux-x64": {
      "version": "0.35.5",
      "resolved": "https://registry.npmjs.org/@img/sharp-linux-x64/-/sharp-linux-x64-0.35.5.tgz",
      "integrity": "sha512-SxFtLTeJInhAA9Q836kux2vZNeOBQEx658qvbboZScr0wIARym3IcGmW7KpVD5sbVg0Ojy+udFQdayYIZyoNog==",
      "cpu": [
        "x64"
      ],
      "libc": [
        "glibc"
      ],
      "license": "Apache-2.0",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": ">=20.9.0"
      },
      "funding": {
        "url": "https://opencollective.com/libvips"
      },
      "optionalDependencies": {
        "@img/sharp-libvips-linux-x64": "1.3.4"
      }
    },
    "node_modules/@img/sharp-linuxmusl-arm64": {
      "version": "0.35.5",
      "resolved": "https://registry.npmjs.org/@img/sharp-linuxmusl-arm64/-/sharp-linuxmusl-arm64-0.35.5.tgz",
      "integrity": "sha512-9HbMclmI1zlNkFRs3z9/eBtDjfD0sGlrX1z6b1qwmiFY5ElDLh4BC0LPBdVp7z1DXFiKlIcznf+ZlsuZzLxQqg==",
      "cpu": [
        "arm64"
      ],
      "libc": [
        "musl"
      ],
      "license": "Apache-2.0",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": ">=20.9.0"
      },
      "funding": {
        "url": "https://opencollective.com/libvips"
      },
      "optionalDependencies": {
        "@img/sharp-libvips-linuxmusl-arm64": "1.3.4"
      }
    },
    "node_modules/@img/sharp-linuxmusl-x64": {
      "version": "0.35.5",
      "resolved": "https://registry.npmjs.org/@img/sharp-linuxmusl-x64/-/sharp-linuxmusl-x64-0.35.5.tgz",
      "integrity": "sha512-4KOphqB035HrVdqLZfCgMzzERrQkkzOwRhl4OAkRO1YCldbaFjySXMaK534Mo0V+LndnlJk+sbUyLeU0ULyD1A==",
      "cpu": [
        "x64"
      ],
      "libc": [
        "musl"
      ],
      "license": "Apache-2.0",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": ">=20.9.0"
      },
      "funding": {
        "url": "https://opencollective.com/libvips"
      },
      "optionalDependencies": {
        "@img/sharp-libvips-linuxmusl-x64": "1.3.4"
      }
    },
    "node_modules/@img/sharp-wasm32": {
      "version": "0.35.5",
      "resolved": "https://registry.npmjs.org/@img/sharp-wasm32/-/sharp-wasm32-0.35.5.tgz",
      "integrity": "sha512-Ptsga1su4tQx+LLF1ECS9U6nz5kmrXKo6XVbtR48Ke3ZRxxgaWBu7IDtEe1quo8hiupwm6WFqxVlXaSf7IINGQ==",
      "license": "Apache-2.0 AND LGPL-3.0-or-later AND MIT",
      "optional": true,
      "dependencies": {
        "@emnapi/runtime": "^1.11.3"
      },
      "engines": {
        "node": ">=20.9.0"
      },
      "funding": {
        "url": "https://opencollective.com/libvips"
      }
    },
    "node_modules/@img/sharp-webcontainers-wasm32": {
      "version": "0.35.5",
      "resolved": "https://registry.npmjs.org/@img/sharp-webcontainers-wasm32/-/sharp-webcontainers-wasm32-0.35.5.tgz",
      "integrity": "sha512-hfhF/FmoQyTUkA0bIKFOtw536BQSeBMe6BF6QyWlrPxT754+TFLaZ7sKKTfvvM0yJgKgaYTwnFCIZ/GuDw5SUA==",
      "cpu": [
        "wasm32"
      ],
      "license": "Apache-2.0",
      "optional": true,
      "dependencies": {
        "@img/sharp-wasm32": "0.35.5"
      },
      "engines": {
        "node": ">=20.9.0"
      },
      "funding": {
        "url": "https://opencollective.com/libvips"
      }
    },
    "node_modules/@img/sharp-win32-arm64": {
      "version": "0.35.5",
      "resolved": "https://registry.npmjs.org/@img/sharp-win32-arm64/-/sharp-win32-arm64-0.35.5.tgz",
      "integrity": "sha512-X4t7g+7ZA5DKblCBEXGjUqqemj4vczING/5viFwAL8h4N3qYeyjwdCvRLHi4EdOUI+2Z7UFlp1VM+p/AuEtm6Q==",
      "cpu": [
        "arm64"
      ],
      "license": "Apache-2.0 AND LGPL-3.0-or-later",
      "optional": true,
      "os": [
        "win32"
      ],
      "engines": {
        "node": ">=20.9.0"
      },
      "funding": {
        "url": "https://opencollective.com/libvips"
      }
    },
    "node_modules/@img/sharp-win32-ia32": {
      "version": "0.35.5",
      "resolved": "https://registry.npmjs.org/@img/sharp-win32-ia32/-/sharp-win32-ia32-0.35.5.tgz",
      "integrity": "sha512-5Zm82LoBc43nhwNybZlG7Y1KO//Zhsn306fQl29ZOuStHLGTo3BWL83q3cznX0poxSAMuYL1On/BHBxkBeKr6A==",
      "cpu": [
        "ia32"
      ],
      "license": "Apache-2.0 AND LGPL-3.0-or-later",
      "optional": true,
      "os": [
        "win32"
      ],
      "engines": {
        "node": "^20.9.0"
      },
      "funding": {
        "url": "https://opencollective.com/libvips"
      }
    },
    "node_modules/@img/sharp-win32-x64": {
      "version": "0.35.5",
      "resolved": "https://registry.npmjs.org/@img/sharp-win32-x64/-/sharp-win32-x64-0.35.5.tgz",
      "integrity": "sha512-x76eH0vEiHlcMQu8Y8IenntaACtddpT6W0wmXtWrnKcnKI7ME5DdgqhAD6SEWOEl1v2zDvkZDhFA9KnURwpfqg==",
      "cpu": [
        "x64"
      ],
      "license": "Apache-2.0 AND LGPL-3.0-or-later",
      "optional": true,
      "os": [
        "win32"
      ],
      "engines": {
        "node": ">=20.9.0"
      },
      "funding": {
        "url": "https://opencollective.com/libvips"
      }
    },
    "node_modules/@jridgewell/gen-mapping": {
      "version": "0.3.13",
      "resolved": "https://registry.npmjs.org/@jridgewell/gen-mapping/-/gen-mapping-0.3.13.tgz",
      "integrity": "sha512-2kkt/7niJ6MgEPxF0bYdQ6etZaA+fQvDcLKckhy1yIQOzaoKjBBjSj63/aLVjYE3qhRt5dvM+uUyfCg6UKCBbA==",
      "dev": true,
      "license": "MIT",
      "dependencies": {
        "@jridgewell/sourcemap-codec": "^1.5.0",
        "@jridgewell/trace-mapping": "^0.3.24"
      }
    },
    "node_modules/@jridgewell/remapping": {
      "version": "2.3.5",
      "resolved": "https://registry.npmjs.org/@jridgewell/remapping/-/remapping-2.3.5.tgz",
      "integrity": "sha512-LI9u/+laYG4Ds1TDKSJW2YPrIlcVYOwi2fUC6xB43lueCjgxV4lffOCZCtYFiH6TNOX+tQKXx97T4IKHbhyHEQ==",
      "dev": true,
      "license": "MIT",
      "dependencies": {
        "@jridgewell/gen-mapping": "^0.3.5",
        "@jridgewell/trace-mapping": "^0.3.24"
      }
    },
    "node_modules/@jridgewell/resolve-uri": {
      "version": "3.1.3",
      "resolved": "https://registry.npmjs.org/@jridgewell/resolve-uri/-/resolve-uri-3.1.3.tgz",
      "integrity": "sha512-lhTtjtoEArWBjismtfS761S9Hlyn+nIZqOZVYoZ1Xn82PMNMVnk+jj/NhC4fAXGTs7ydONcJiR5vyQBTMDu27g==",
      "dev": true,
      "license": "MIT",
      "engines": {
        "node": ">=6.0.0"
      }
    },
    "node_modules/@jridgewell/sourcemap-codec": {
      "version": "1.6.0",
      "resolved": "https://registry.npmjs.org/@jridgewell/sourcemap-codec/-/sourcemap-codec-1.6.0.tgz",
      "integrity": "sha512-T7jf+5zgsZHwNJ4lvQ7/aezbyk0nNX+zJVWpmHA7VYsEx7a7qr5Rg5IbtJFqkgze5Y2sruq1RUY8Q837Od7iFw==",
      "dev": true,
      "license": "MIT"
    },
    "node_modules/@jridgewell/trace-mapping": {
      "version": "0.3.31",
      "resolved": "https://registry.npmjs.org/@jridgewell/trace-mapping/-/trace-mapping-0.3.31.tgz",
      "integrity": "sha512-zzNR+SdQSDJzc8joaeP8QQoCQr8NuYx2dIIytl1QeBEZHJ9uW6hebsrYgbz8hJwUQao3TWCMtmfV8Nu1twOLAw==",
      "dev": true,
      "license": "MIT",
      "dependencies": {
        "@jridgewell/resolve-uri": "^3.1.0",
        "@jridgewell/sourcemap-codec": "^1.4.14"
      }
    },
    "node_modules/@next/env": {
      "version": "16.4.6",
      "resolved": "https://registry.npmjs.org/@next/env/-/env-16.4.6.tgz",
      "integrity": "sha512-SunBjJ6t+oBtecS3dTjdVuMhUogP5wD/vrGL5EVuQYM1iS4O5ilL51HkiJ3sPjMzRHiCChvr4dbaSJbR7F3lxA==",
      "license": "MIT"
    },
    "node_modules/@next/swc-darwin-arm64": {
      "version": "16.4.6",
      "resolved": "https://registry.npmjs.org/@next/swc-darwin-arm64/-/swc-darwin-arm64-16.4.6.tgz",
      "integrity": "sha512-kJ4VVZkley17xKaJx72QN2IBqjrj7zenCQZaUF0l9ShS/1Mt2kW4+Z5KGG6vgr3L/J562xTOizVyM1iA/u5nlg==",
      "cpu": [
        "arm64"
      ],
      "license": "MIT",
      "optional": true,
      "os": [
        "darwin"
      ],
      "engines": {
        "node": ">= 10"
      }
    },
    "node_modules/@next/swc-darwin-x64": {
      "version": "16.4.6",
      "resolved": "https://registry.npmjs.org/@next/swc-darwin-x64/-/swc-darwin-x64-16.4.6.tgz",
      "integrity": "sha512-eIPGZIqC+8JKaeZmvnCANJQF4xWkkHqSnAAajtFxgwDMAOnCgxNvP52SeWZ41PyVwoe+Le/NQuZSaQ8j7YshSA==",
      "cpu": [
        "x64"
      ],
      "license": "MIT",
      "optional": true,
      "os": [
        "darwin"
      ],
      "engines": {
        "node": ">= 10"
      }
    },
    "node_modules/@next/swc-linux-arm64-gnu": {
      "version": "16.4.6",
      "resolved": "https://registry.npmjs.org/@next/swc-linux-arm64-gnu/-/swc-linux-arm64-gnu-16.4.6.tgz",
      "integrity": "sha512-9nI6O8vvczH2D9ZNdMGqb/3NuT15T9ksOZnAmx9/gjF2cOi74+xxyf1Hk96uIMfm14c9y6wHeBq6SH8g6udvcA==",
      "cpu": [
        "arm64"
      ],
      "libc": [
        "glibc"
      ],
      "license": "MIT",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": ">= 10"
      }
    },
    "node_modules/@next/swc-linux-arm64-musl": {
      "version": "16.4.6",
      "resolved": "https://registry.npmjs.org/@next/swc-linux-arm64-musl/-/swc-linux-arm64-musl-16.4.6.tgz",
      "integrity": "sha512-7/qPhTxDp2ScluOJOhLuhWmlA17o1yZ0SIgpISBCpBxXgtnK4+KGywBpFkfLPiU1rnSM1faFGzYkH6i7JdTrqA==",
      "cpu": [
        "arm64"
      ],
      "libc": [
        "musl"
      ],
      "license": "MIT",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": ">= 10"
      }
    },
    "node_modules/@next/swc-linux-x64-gnu": {
      "version": "16.4.6",
      "resolved": "https://registry.npmjs.org/@next/swc-linux-x64-gnu/-/swc-linux-x64-gnu-16.4.6.tgz",
      "integrity": "sha512-oOpbNa8XOW1qCGd9VvzC4fbkkRxEls7/WI6tz+YHC0xRA7KpV1U7DrAnCPjzVyOk/karzWEepCOcTIDmwK8FwQ==",
      "cpu": [
        "x64"
      ],
      "libc": [
        "glibc"
      ],
      "license": "MIT",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": ">= 10"
      }
    },
    "node_modules/@next/swc-linux-x64-musl": {
      "version": "16.4.6",
      "resolved": "https://registry.npmjs.org/@next/swc-linux-x64-musl/-/swc-linux-x64-musl-16.4.6.tgz",
      "integrity": "sha512-aM8CZ+OR2EwXaAYw7KGkW2GDmNDsLBIRe1MMRZCJPTdw/xhTD0IMUVO4sf3KqrzuRouGzwwLZn34+gFeVXiUQA==",
      "cpu": [
        "x64"
      ],
      "libc": [
        "musl"
      ],
      "license": "MIT",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": ">= 10"
      }
    },
    "node_modules/@next/swc-win32-arm64-msvc": {
      "version": "16.4.6",
      "resolved": "https://registry.npmjs.org/@next/swc-win32-arm64-msvc/-/swc-win32-arm64-msvc-16.4.6.tgz",
      "integrity": "sha512-U0p7/tEtqvHX2crhd841CDwKtp5CFkKXVjOhmfccR3Pvp64sj8KBwRqsvltqLOwVBbj0NtkxwXSDpEHYGbxeXQ==",
      "cpu": [
        "arm64"
      ],
      "license": "MIT",
      "optional": true,
      "os": [
        "win32"
      ],
      "engines": {
        "node": ">= 10"
      }
    },
    "node_modules/@next/swc-win32-x64-msvc": {
      "version": "16.4.6",
      "resolved": "https://registry.npmjs.org/@next/swc-win32-x64-msvc/-/swc-win32-x64-msvc-16.4.6.tgz",
      "integrity": "sha512-3ZG15/5WIdlTQsIEvc9sPTTSL5XFrlLklIKmfF4fwsDnoAhu6NcBDXsk3mbGxNyo6aVLEGex+fHCv2MahY7a9g==",
      "cpu": [
        "x64"
      ],
      "license": "MIT",
      "optional": true,
      "os": [
        "win32"
      ],
      "engines": {
        "node": ">= 10"
      }
    },
    "node_modules/@swc/helpers": {
      "version": "0.5.23",
      "resolved": "https://registry.npmjs.org/@swc/helpers/-/helpers-0.5.23.tgz",
      "integrity": "sha512-5lSsMOTXURePglDfvuAQUqkGek9Hg2kksOYay2m0+XR++b2NWYL/4sWyuvVBIs8oKnJaxkdi9whaL/sqN13afw==",
      "license": "Apache-2.0",
      "dependencies": {
        "tslib": "^2.8.0"
      }
    },
    "node_modules/@tailwindcss/node": {
      "version": "4.3.5",
      "resolved": "https://registry.npmjs.org/@tailwindcss/node/-/node-4.3.5.tgz",
      "integrity": "sha512-yT53FzV4ke0cr/BguDxhWMpm5MJu1O2muzk+tKw6lKHjODAsYArBbWwFbJiaksfzFv1tpkO9QHGzmfs1hJT66g==",
      "dev": true,
      "license": "MIT",
      "dependencies": {
        "@jridgewell/remapping": "^2.3.5",
        "enhanced-resolve": "^5.24.5",
        "jiti": "^2.7.0",
        "lightningcss": "1.33.0",
        "magic-string": "^1.1.0",
        "source-map-js": "^1.2.1",
        "tailwindcss": "4.3.5"
      }
    },
    "node_modules/@tailwindcss/oxide": {
      "version": "4.3.5",
      "resolved": "https://registry.npmjs.org/@tailwindcss/oxide/-/oxide-4.3.5.tgz",
      "integrity": "sha512-PynqGLZsZvwM9tqD/CUxkOIfyd6K5elZ2MooauzJryP/UqXYgi3yYbtt3N0Xe+MHV/eFKPFQCEfIKAqlAS1CBg==",
      "dev": true,
      "license": "MIT",
      "engines": {
        "node": ">= 20"
      },
      "optionalDependencies": {
        "@tailwindcss/oxide-android-arm64": "4.3.5",
        "@tailwindcss/oxide-darwin-arm64": "4.3.5",
        "@tailwindcss/oxide-darwin-x64": "4.3.5",
        "@tailwindcss/oxide-freebsd-x64": "4.3.5",
        "@tailwindcss/oxide-linux-arm-gnueabihf": "4.3.5",
        "@tailwindcss/oxide-linux-arm64-gnu": "4.3.5",
        "@tailwindcss/oxide-linux-arm64-musl": "4.3.5",
        "@tailwindcss/oxide-linux-x64-gnu": "4.3.5",
        "@tailwindcss/oxide-linux-x64-musl": "4.3.5",
        "@tailwindcss/oxide-wasm32-wasi": "4.3.5",
        "@tailwindcss/oxide-win32-arm64-msvc": "4.3.5",
        "@tailwindcss/oxide-win32-x64-msvc": "4.3.5"
      }
    },
    "node_modules/@tailwindcss/oxide-android-arm64": {
      "version": "4.3.5",
      "resolved": "https://registry.npmjs.org/@tailwindcss/oxide-android-arm64/-/oxide-android-arm64-4.3.5.tgz",
      "integrity": "sha512-Se0z5xMqcSQanJD1IYmO0cGpK3iv0fp3ZsIT7xRJZ1Da5PghvNoc46zz4jIQn+aan3dV9T8AermFNN9QPmsh0Q==",
      "cpu": [
        "arm64"
      ],
      "dev": true,
      "license": "MIT",
      "optional": true,
      "os": [
        "android"
      ],
      "engines": {
        "node": ">= 20"
      }
    },
    "node_modules/@tailwindcss/oxide-darwin-arm64": {
      "version": "4.3.5",
      "resolved": "https://registry.npmjs.org/@tailwindcss/oxide-darwin-arm64/-/oxide-darwin-arm64-4.3.5.tgz",
      "integrity": "sha512-UPrgTDuUbvmqGMZuCnmI3FKee/tYKzKdp00/kuB4oSGB213VYg8QTdF7lVhnPoBXq/mIfJ+ILoBFqNOboWcMwQ==",
      "cpu": [
        "arm64"
      ],
      "dev": true,
      "license": "MIT",
      "optional": true,
      "os": [
        "darwin"
      ],
      "engines": {
        "node": ">= 20"
      }
    },
    "node_modules/@tailwindcss/oxide-darwin-x64": {
      "version": "4.3.5",
      "resolved": "https://registry.npmjs.org/@tailwindcss/oxide-darwin-x64/-/oxide-darwin-x64-4.3.5.tgz",
      "integrity": "sha512-E+p7HEtjI0b8D7kbbWxH067cGui6d4c79COGko9fAPVE3rwc1E7ld2HFCbaG86AOGWS5VKQYqZOaf38ya4uxTQ==",
      "cpu": [
        "x64"
      ],
      "dev": true,
      "license": "MIT",
      "optional": true,
      "os": [
        "darwin"
      ],
      "engines": {
        "node": ">= 20"
      }
    },
    "node_modules/@tailwindcss/oxide-freebsd-x64": {
      "version": "4.3.5",
      "resolved": "https://registry.npmjs.org/@tailwindcss/oxide-freebsd-x64/-/oxide-freebsd-x64-4.3.5.tgz",
      "integrity": "sha512-yWEWcWyAG7rWOcTpJTjdhQ3pcaFY2h+0bqTRfgU3G2fz87ZU3AKdvdZKhslD+kyHnjBUWKvNdRYwIYC5dI1tIg==",
      "cpu": [
        "x64"
      ],
      "dev": true,
      "license": "MIT",
      "optional": true,
      "os": [
        "freebsd"
      ],
      "engines": {
        "node": ">= 20"
      }
    },
    "node_modules/@tailwindcss/oxide-linux-arm-gnueabihf": {
      "version": "4.3.5",
      "resolved": "https://registry.npmjs.org/@tailwindcss/oxide-linux-arm-gnueabihf/-/oxide-linux-arm-gnueabihf-4.3.5.tgz",
      "integrity": "sha512-WmeVjtJhZlr+smpqcdR2kQkkn6arHIJnUIBxTO2EJcTLGY1ecVXNo2hbSn8xc0IH2aEtys936iMWKGyj0GaKnA==",
      "cpu": [
        "arm"
      ],
      "dev": true,
      "license": "MIT",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": ">= 20"
      }
    },
    "node_modules/@tailwindcss/oxide-linux-arm64-gnu": {
      "version": "4.3.5",
      "resolved": "https://registry.npmjs.org/@tailwindcss/oxide-linux-arm64-gnu/-/oxide-linux-arm64-gnu-4.3.5.tgz",
      "integrity": "sha512-DTCSyucc6ShMp1QMqV5R94Z7xlgNgUzkGmFF1rL5HH2Qjy4eSmEqy+YLGkqqYvWa4sILtgrBt1JjRKbneQtiFQ==",
      "cpu": [
        "arm64"
      ],
      "dev": true,
      "libc": [
        "glibc"
      ],
      "license": "MIT",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": ">= 20"
      }
    },
    "node_modules/@tailwindcss/oxide-linux-arm64-musl": {
      "version": "4.3.5",
      "resolved": "https://registry.npmjs.org/@tailwindcss/oxide-linux-arm64-musl/-/oxide-linux-arm64-musl-4.3.5.tgz",
      "integrity": "sha512-H9lsvO4x9E4nE4Hi8h7NHHw0O/kcVSu+iOyFHNGdYzazGgDjFHZbE6S3hQ8kMcbNXSBlMdNi67LV5EVqtpaJtw==",
      "cpu": [
        "arm64"
      ],
      "dev": true,
      "libc": [
        "musl"
      ],
      "license": "MIT",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": ">= 20"
      }
    },
    "node_modules/@tailwindcss/oxide-linux-x64-gnu": {
      "version": "4.3.5",
      "resolved": "https://registry.npmjs.org/@tailwindcss/oxide-linux-x64-gnu/-/oxide-linux-x64-gnu-4.3.5.tgz",
      "integrity": "sha512-4uxQvtBvPuIdl13WfUBj9xMZHH14PtHZ8OZdtLmdyDtG66sCa1t599NZT+jagkUzRtWhuul1qRZQ1nAJscXN5g==",
      "cpu": [
        "x64"
      ],
      "dev": true,
      "libc": [
        "glibc"
      ],
      "license": "MIT",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": ">= 20"
      }
    },
    "node_modules/@tailwindcss/oxide-linux-x64-musl": {
      "version": "4.3.5",
      "resolved": "https://registry.npmjs.org/@tailwindcss/oxide-linux-x64-musl/-/oxide-linux-x64-musl-4.3.5.tgz",
      "integrity": "sha512-0JQAzs7jwbA7O6+z/adU+Jk3AXwsu3npAhtr5escXS7TqEqWcaDV7qHuI+0Vy/KQRuVGnLQREcSJWYauyV3oqg==",
      "cpu": [
        "x64"
      ],
      "dev": true,
      "libc": [
        "musl"
      ],
      "license": "MIT",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": ">= 20"
      }
    },
    "node_modules/@tailwindcss/oxide-wasm32-wasi": {
      "version": "4.3.5",
      "resolved": "https://registry.npmjs.org/@tailwindcss/oxide-wasm32-wasi/-/oxide-wasm32-wasi-4.3.5.tgz",
      "integrity": "sha512-OJhFmlEfdzMr+avACdi40RPtnkW0B6hXyxL/8r+tnEHBWZji36CYRjEXrrvgBmaYsD3oEOBqwYFRKsYvzFe7Bw==",
      "bundleDependencies": [
        "@napi-rs/wasm-runtime",
        "@emnapi/core",
        "@emnapi/runtime",
        "@tybys/wasm-util",
        "@emnapi/wasi-threads",
        "tslib"
      ],
      "dev": true,
      "license": "MIT",
      "optional": true,
      "dependencies": {
        "@emnapi/core": "^1.11.3",
        "@emnapi/runtime": "^1.11.3",
        "@emnapi/wasi-threads": "^1.2.3",
        "@napi-rs/wasm-runtime": "^1.2.2",
        "@tybys/wasm-util": "^0.10.3",
        "tslib": "^2.8.1"
      },
      "engines": {
        "node": "^20.19.0 || ^22.13.0 || >=23.5.0"
      }
    },
    "node_modules/@tailwindcss/oxide-wasm32-wasi/node_modules/@emnapi/core": {
      "version": "1.11.3",
      "dev": true,
      "inBundle": true,
      "license": "MIT",
      "optional": true,
      "dependencies": {
        "@emnapi/wasi-threads": "1.2.3",
        "tslib": "^2.4.0"
      }
    },
    "node_modules/@tailwindcss/oxide-wasm32-wasi/node_modules/@emnapi/runtime": {
      "version": "1.11.3",
      "dev": true,
      "inBundle": true,
      "license": "MIT",
      "optional": true,
      "dependencies": {
        "tslib": "^2.4.0"
      }
    },
    "node_modules/@tailwindcss/oxide-wasm32-wasi/node_modules/@emnapi/wasi-threads": {
      "version": "1.2.3",
      "dev": true,
      "inBundle": true,
      "license": "MIT",
      "optional": true,
      "dependencies": {
        "tslib": "^2.4.0"
      }
    },
    "node_modules/@tailwindcss/oxide-wasm32-wasi/node_modules/@napi-rs/wasm-runtime": {
      "version": "1.2.2",
      "dev": true,
      "inBundle": true,
      "license": "MIT",
      "optional": true,
      "dependencies": {
        "@tybys/wasm-util": "^0.10.3"
      },
      "engines": {
        "node": "^20.19.0 || ^22.13.0 || >=23.5.0"
      },
      "funding": {
        "type": "github",
        "url": "https://github.com/sponsors/Brooooooklyn"
      },
      "peerDependencies": {
        "@emnapi/core": "^1.7.1 || ^2.0.0-alpha.3",
        "@emnapi/runtime": "^1.7.1 || ^2.0.0-alpha.3"
      }
    },
    "node_modules/@tailwindcss/oxide-wasm32-wasi/node_modules/@tybys/wasm-util": {
      "version": "0.10.3",
      "dev": true,
      "inBundle": true,
      "license": "MIT",
      "optional": true,
      "dependencies": {
        "tslib": "^2.4.0"
      }
    },
    "node_modules/@tailwindcss/oxide-wasm32-wasi/node_modules/tslib": {
      "version": "2.8.1",
      "dev": true,
      "inBundle": true,
      "license": "0BSD",
      "optional": true
    },
    "node_modules/@tailwindcss/oxide-win32-arm64-msvc": {
      "version": "4.3.5",
      "resolved": "https://registry.npmjs.org/@tailwindcss/oxide-win32-arm64-msvc/-/oxide-win32-arm64-msvc-4.3.5.tgz",
      "integrity": "sha512-9o8jgthi+QE5eandnboiJT64VQfnIArfZzSTdgbhEK5aafdiu2jTW9Honi/mwYHxBZuH1vAC57IFyrh+0iK5Gg==",
      "cpu": [
        "arm64"
      ],
      "dev": true,
      "license": "MIT",
      "optional": true,
      "os": [
        "win32"
      ],
      "engines": {
        "node": ">= 20"
      }
    },
    "node_modules/@tailwindcss/oxide-win32-x64-msvc": {
      "version": "4.3.5",
      "resolved": "https://registry.npmjs.org/@tailwindcss/oxide-win32-x64-msvc/-/oxide-win32-x64-msvc-4.3.5.tgz",
      "integrity": "sha512-XiKFfIy1RWe7qK4WqByxNW7Oz1/nkOy8o/BWhHminyV1PmpUd8Eedj5v2A8h2kpqeVlz6xRnwk9Fr/ZXNLcZfg==",
      "cpu": [
        "x64"
      ],
      "dev": true,
      "license": "MIT",
      "optional": true,
      "os": [
        "win32"
      ],
      "engines": {
        "node": ">= 20"
      }
    },
    "node_modules/@tailwindcss/postcss": {
      "version": "4.3.5",
      "resolved": "https://registry.npmjs.org/@tailwindcss/postcss/-/postcss-4.3.5.tgz",
      "integrity": "sha512-FAV37Tlx9wBiT/hkfgVD0Q6CWsP2oUX3lf28nrfjW8+ksILjnpuFulUqWDfNR4/ZiEHHDRBX8DUTzD1Rys687A==",
      "dev": true,
      "license": "MIT",
      "dependencies": {
        "@alloc/quick-lru": "^5.2.0",
        "@tailwindcss/node": "4.3.5",
        "@tailwindcss/oxide": "4.3.5",
        "postcss": "^8.5.25",
        "tailwindcss": "4.3.5"
      }
    },
    "node_modules/@types/node": {
      "version": "26.6.11",
      "resolved": "https://registry.npmjs.org/@types/node/-/node-26.6.11.tgz",
      "integrity": "sha512-uUyQ2XLEz+EXh34lmS3GhKrkqn/8FU7KUiKRpk347At2bmnMVWss45yz8b4FG/tUtmV1tV/+TVkITItPROyeeQ==",
      "dev": true,
      "license": "MIT",
      "dependencies": {
        "undici-types": "~8.9.0"
      }
    },
    "node_modules/@types/react": {
      "version": "19.3.3",
      "resolved": "https://registry.npmjs.org/@types/react/-/react-19.3.3.tgz",
      "integrity": "sha512-K8uWpJc4teiuOPdiP1umjeA9rGMgVPiXuoL66fcS1QlwBT1WMqY8PORmub9FadopIs+RCW6siYEs7Lpq+vDlog==",
      "devOptional": true,
      "license": "MIT",
      "dependencies": {
        "csstype": "^3.2.2"
      }
    },
    "node_modules/@types/react-dom": {
      "version": "19.3.0",
      "resolved": "https://registry.npmjs.org/@types/react-dom/-/react-dom-19.3.0.tgz",
      "integrity": "sha512-ZI7bU42mZXXKHn/qNLEw2IrbiINU7X5+vfgdixBHkCNpYWXjKgfQ/P+uyGb5CjOLB9UcnTeg3rylQtV2hym44Q==",
      "dev": true,
      "license": "MIT",
      "peerDependencies": {
        "@types/react": "^19.3.0"
      }
    },
    "node_modules/baseline-browser-mapping": {
      "version": "2.11.40",
      "resolved": "https://registry.npmjs.org/baseline-browser-mapping/-/baseline-browser-mapping-2.11.40.tgz",
      "integrity": "sha512-WJhaQ3kW5+5BpOduI64ewvykhCyK/IHHG5jCIzivmW2nkYPRowUjs0DbBXY4CAr1LLrN7QEzZGL9727aXH9sJA==",
      "license": "Apache-2.0",
      "bin": {
        "baseline-browser-mapping": "dist/cli.cjs"
      },
      "engines": {
        "node": ">=6.0.0"
      }
    },
    "node_modules/caniuse-lite": {
      "version": "1.0.30001828",
      "resolved": "https://registry.npmjs.org/caniuse-lite/-/caniuse-lite-1.0.30001828.tgz",
      "integrity": "sha512-7MWeT+3DlrpuDybTWHl4Zb1Z80Z1fLLnOXuBjDXebzDVcqnEWUlV8JcbASg8B8BhcW8QT2UiR1KAtzYFIZHZYA==",
      "funding": [
        {
          "type": "opencollective",
          "url": "https://opencollective.com/browserslist"
        },
        {
          "type": "tidelift",
          "url": "https://tidelift.com/funding/github/npm/caniuse-lite"
        },
        {
          "type": "github",
          "url": "https://github.com/sponsors/ai"
        }
      ],
      "license": "CC-BY-4.0"
    },
    "node_modules/class-variance-authority": {
      "version": "0.7.1",
      "resolved": "https://registry.npmjs.org/class-variance-authority/-/class-variance-authority-0.7.1.tgz",
      "integrity": "sha512-Ka+9Trutv7G8M6WT6SeiRWz792K5qEqIGEGzXKhAE6xOWAY6pPH8U+9IY3oCMv6kqTmLsv7Xh/2w2RigkePMsg==",
      "license": "Apache-2.0",
      "dependencies": {
        "clsx": "^2.1.1"
      },
      "funding": {
        "url": "https://polar.sh/cva"
      }
    },
    "node_modules/client-only": {
      "version": "0.0.1",
      "resolved": "https://registry.npmjs.org/client-only/-/client-only-0.0.1.tgz",
      "integrity": "sha512-IV3Ou0jSMzZrd3pZ48nLkT9DA7Ag1pnPzaiQhpW7c3RbcqqzvzzVu+L8gfqMp/8IM2MQtSiqaCxrrcfu8I8rMA==",
      "license": "MIT"
    },
    "node_modules/clsx": {
      "version": "2.1.1",
      "resolved": "https://registry.npmjs.org/clsx/-/clsx-2.1.1.tgz",
      "integrity": "sha512-eYm0QWBtUrBWZWG0d386OGAw16Z995PiOVo2B7bjWSbHedGl5e0ZWaq65kOGgUSNesEIDkB9ISbTg/JK9dhCZA==",
      "license": "MIT",
      "engines": {
        "node": ">=6"
      }
    },
    "node_modules/csstype": {
      "version": "3.2.4",
      "resolved": "https://registry.npmjs.org/csstype/-/csstype-3.2.4.tgz",
      "integrity": "sha512-PoKaoPzQapnEoqUSnHx1u6W6ku8CVEgKsnpmmzU3m1nwkidpPBQ8V/Zq2+bWNrsOKoKLwTGdbx6xF7BXP1zLVQ==",
      "devOptional": true,
      "license": "MIT"
    },
    "node_modules/detect-libc": {
      "version": "2.1.2",
      "resolved": "https://registry.npmjs.org/detect-libc/-/detect-libc-2.1.2.tgz",
      "integrity": "sha512-Btj2BOOO83o3WyH59e8MgXsxEQVcarkUOpEYrubB0urwnN10yQ364rsiByU11nZlqWYZm05i/of7io4mzihBtQ==",
      "devOptional": true,
      "license": "Apache-2.0",
      "engines": {
        "node": ">=8"
      }
    },
    "node_modules/enhanced-resolve": {
      "version": "5.27.0",
      "resolved": "https://registry.npmjs.org/enhanced-resolve/-/enhanced-resolve-5.27.0.tgz",
      "integrity": "sha512-Do6BB2xzlcc/odFg+XEYyneAx4T/WfywO71yw9ePS2tVfRsf7JVR4mUeELadIeHzixkzbG5DpluiEFPi2WGfYQ==",
      "dev": true,
      "license": "MIT",
      "dependencies": {
        "graceful-fs": "^4.2.4",
        "tapable": "^2.3.3"
      },
      "engines": {
        "node": ">=10.13.0"
      }
    },
    "node_modules/graceful-fs": {
      "version": "4.2.12",
      "resolved": "https://registry.npmjs.org/graceful-fs/-/graceful-fs-4.2.12.tgz",
      "integrity": "sha512-iuyGF2E4oafQfPsRrG2wtY2ILupMhvtdrhzrxB+0VcjsPpSPttpfYdjnGFGsTi5MaJFjI1jOKHPQ6UTbTj9TAw==",
      "dev": true,
      "license": "BlueOak-1.0.0"
    },
    "node_modules/jiti": {
      "version": "2.7.0",
      "resolved": "https://registry.npmjs.org/jiti/-/jiti-2.7.0.tgz",
      "integrity": "sha512-AC/7JofJvZGrrneWNaEnJeOLUx+JlGt7tNa0wZiRPT4MY1wmfKjt2+6O2p2uz2+skll8OZZmJMNqeke7kKbNgQ==",
      "dev": true,
      "license": "MIT",
      "bin": {
        "jiti": "lib/jiti-cli.mjs"
      }
    },
    "node_modules/lightningcss": {
      "version": "1.33.0",
      "resolved": "https://registry.npmjs.org/lightningcss/-/lightningcss-1.33.0.tgz",
      "integrity": "sha512-WkUDrojuJs0xkgGf2udWxa3yGBRxPtxUkB79i6aCZLRgc7PM8fZe9TosfPDcvEpQZbuFASnHYmRLBLUbmLOIIA==",
      "dev": true,
      "license": "MPL-2.0",
      "dependencies": {
        "detect-libc": "^2.0.3"
      },
      "engines": {
        "node": ">= 12.0.0"
      },
      "funding": {
        "type": "opencollective",
        "url": "https://opencollective.com/parcel"
      },
      "optionalDependencies": {
        "lightningcss-android-arm64": "1.33.0",
        "lightningcss-darwin-arm64": "1.33.0",
        "lightningcss-darwin-x64": "1.33.0",
        "lightningcss-freebsd-x64": "1.33.0",
        "lightningcss-linux-arm-gnueabihf": "1.33.0",
        "lightningcss-linux-arm64-gnu": "1.33.0",
        "lightningcss-linux-arm64-musl": "1.33.0",
        "lightningcss-linux-x64-gnu": "1.33.0",
        "lightningcss-linux-x64-musl": "1.33.0",
        "lightningcss-win32-arm64-msvc": "1.33.0",
        "lightningcss-win32-x64-msvc": "1.33.0"
      }
    },
    "node_modules/lightningcss-android-arm64": {
      "version": "1.33.0",
      "resolved": "https://registry.npmjs.org/lightningcss-android-arm64/-/lightningcss-android-arm64-1.33.0.tgz",
      "integrity": "sha512-gEpRTalKdosp4Bb8qWtc2iOgE5SeIHlpS1up9bFq2wAyYhl1UdTObYiHe98zEM9SQvSoqQZ1IQD0JNpg3Ml5pg==",
      "cpu": [
        "arm64"
      ],
      "dev": true,
      "license": "MPL-2.0",
      "optional": true,
      "os": [
        "android"
      ],
      "engines": {
        "node": ">= 12.0.0"
      },
      "funding": {
        "type": "opencollective",
        "url": "https://opencollective.com/parcel"
      }
    },
    "node_modules/lightningcss-darwin-arm64": {
      "version": "1.33.0",
      "resolved": "https://registry.npmjs.org/lightningcss-darwin-arm64/-/lightningcss-darwin-arm64-1.33.0.tgz",
      "integrity": "sha512-Sciaz8eenNTKn9b3t7+xr0ipTp9YxKQY4npwQ3mrRuL0BAVHBLyZxofhaKBAVtzmtRZ/zTyo0/to4B1uWG/Djg==",
      "cpu": [
        "arm64"
      ],
      "dev": true,
      "license": "MPL-2.0",
      "optional": true,
      "os": [
        "darwin"
      ],
      "engines": {
        "node": ">= 12.0.0"
      },
      "funding": {
        "type": "opencollective",
        "url": "https://opencollective.com/parcel"
      }
    },
    "node_modules/lightningcss-darwin-x64": {
      "version": "1.33.0",
      "resolved": "https://registry.npmjs.org/lightningcss-darwin-x64/-/lightningcss-darwin-x64-1.33.0.tgz",
      "integrity": "sha512-Z5UPAxzrjlWNNyGy6i65cJzzvgJ5D3T6wMvs+gWpY9d7qRhANrxqAp6LhxIgZhWEw18RfJTGcRxjuLIBr+m8XQ==",
      "cpu": [
        "x64"
      ],
      "dev": true,
      "license": "MPL-2.0",
      "optional": true,
      "os": [
        "darwin"
      ],
      "engines": {
        "node": ">= 12.0.0"
      },
      "funding": {
        "type": "opencollective",
        "url": "https://opencollective.com/parcel"
      }
    },
    "node_modules/lightningcss-freebsd-x64": {
      "version": "1.33.0",
      "resolved": "https://registry.npmjs.org/lightningcss-freebsd-x64/-/lightningcss-freebsd-x64-1.33.0.tgz",
      "integrity": "sha512-QQM/Ti/hQajJwCY+RiWuCZ9sdtI/XQk7nDK5vC8kkdwixezOlDgvDx7+RT+QjK6FcFT4MpsuoBnHIo/O3StRRg==",
      "cpu": [
        "x64"
      ],
      "dev": true,
      "license": "MPL-2.0",
      "optional": true,
      "os": [
        "freebsd"
      ],
      "engines": {
        "node": ">= 12.0.0"
      },
      "funding": {
        "type": "opencollective",
        "url": "https://opencollective.com/parcel"
      }
    },
    "node_modules/lightningcss-linux-arm-gnueabihf": {
      "version": "1.33.0",
      "resolved": "https://registry.npmjs.org/lightningcss-linux-arm-gnueabihf/-/lightningcss-linux-arm-gnueabihf-1.33.0.tgz",
      "integrity": "sha512-N7FVBe6iS24MlM6R/4RBTxGhQheZGs7tiQ9U32UtF75NzP5Q7xWPRqLBCKxlRQRk3rY1jCIPLzx7WzOhuUIRLQ==",
      "cpu": [
        "arm"
      ],
      "dev": true,
      "license": "MPL-2.0",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": ">= 12.0.0"
      },
      "funding": {
        "type": "opencollective",
        "url": "https://opencollective.com/parcel"
      }
    },
    "node_modules/lightningcss-linux-arm64-gnu": {
      "version": "1.33.0",
      "resolved": "https://registry.npmjs.org/lightningcss-linux-arm64-gnu/-/lightningcss-linux-arm64-gnu-1.33.0.tgz",
      "integrity": "sha512-j2v/itmy4HlNxlc6voKXYgBqNi0Ng2LShg4z7GufpEgs05P+2suBVyi9I6YHq5uoVFx9ETin3eCEhLVyXGQnKg==",
      "cpu": [
        "arm64"
      ],
      "dev": true,
      "libc": [
        "glibc"
      ],
      "license": "MPL-2.0",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": ">= 12.0.0"
      },
      "funding": {
        "type": "opencollective",
        "url": "https://opencollective.com/parcel"
      }
    },
    "node_modules/lightningcss-linux-arm64-musl": {
      "version": "1.33.0",
      "resolved": "https://registry.npmjs.org/lightningcss-linux-arm64-musl/-/lightningcss-linux-arm64-musl-1.33.0.tgz",
      "integrity": "sha512-yiO5ROMuYQgXbC60yjZU5CYSFZGKXL0HFATXt9mHJn1+zW55oCtMI9NfcVhYLMFDL7gV7oBPon/EmMMGg2OvtQ==",
      "cpu": [
        "arm64"
      ],
      "dev": true,
      "libc": [
        "musl"
      ],
      "license": "MPL-2.0",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": ">= 12.0.0"
      },
      "funding": {
        "type": "opencollective",
        "url": "https://opencollective.com/parcel"
      }
    },
    "node_modules/lightningcss-linux-x64-gnu": {
      "version": "1.33.0",
      "resolved": "https://registry.npmjs.org/lightningcss-linux-x64-gnu/-/lightningcss-linux-x64-gnu-1.33.0.tgz",
      "integrity": "sha512-ar+Ju7LmcN0Jo4FpL4hpFybwNG9/3A/Br5KW2n2jyODg3MEZXaDYADdemoNS+BDNfMgKvylJLj4S5tyRActuAg==",
      "cpu": [
        "x64"
      ],
      "dev": true,
      "libc": [
        "glibc"
      ],
      "license": "MPL-2.0",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": ">= 12.0.0"
      },
      "funding": {
        "type": "opencollective",
        "url": "https://opencollective.com/parcel"
      }
    },
    "node_modules/lightningcss-linux-x64-musl": {
      "version": "1.33.0",
      "resolved": "https://registry.npmjs.org/lightningcss-linux-x64-musl/-/lightningcss-linux-x64-musl-1.33.0.tgz",
      "integrity": "sha512-RYiYbkokw0trfKqqzfF55lginwEPrD3OJDfTuJzFs1MK6iFnDenaz1fqLLtX4ITG3OktJQXOeTaw1awrBAlZPw==",
      "cpu": [
        "x64"
      ],
      "dev": true,
      "libc": [
        "musl"
      ],
      "license": "MPL-2.0",
      "optional": true,
      "os": [
        "linux"
      ],
      "engines": {
        "node": ">= 12.0.0"
      },
      "funding": {
        "type": "opencollective",
        "url": "https://opencollective.com/parcel"
      }
    },
    "node_modules/lightningcss-win32-arm64-msvc": {
      "version": "1.33.0",
      "resolved": "https://registry.npmjs.org/lightningcss-win32-arm64-msvc/-/lightningcss-win32-arm64-msvc-1.33.0.tgz",
      "integrity": "sha512-1K+MPfLSFVpphzpdbfkhlWk6wBrTObBzS2T6db10PNOZgR9GoVsAWzwNyuhUYYbTp23j+4RrncfujZ4uAzXvwA==",
      "cpu": [
        "arm64"
      ],
      "dev": true,
      "license": "MPL-2.0",
      "optional": true,
      "os": [
        "win32"
      ],
      "engines": {
        "node": ">= 12.0.0"
      },
      "funding": {
        "type": "opencollective",
        "url": "https://opencollective.com/parcel"
      }
    },
    "node_modules/lightningcss-win32-x64-msvc": {
      "version": "1.33.0",
      "resolved": "https://registry.npmjs.org/lightningcss-win32-x64-msvc/-/lightningcss-win32-x64-msvc-1.33.0.tgz",
      "integrity": "sha512-OlEICDx/Xl0FqSp4bry8zFnCvGpig3Gl4gCquvYwHuqJKEC1+n9NgDniFvqHGmMv1ZkqDJrDqKKSykTDX+ehuA==",
      "cpu": [
        "x64"
      ],
      "dev": true,
      "license": "MPL-2.0",
      "optional": true,
      "os": [
        "win32"
      ],
      "engines": {
        "node": ">= 12.0.0"
      },
      "funding": {
        "type": "opencollective",
        "url": "https://opencollective.com/parcel"
      }
    },
    "node_modules/lucide-react": {
      "version": "1.82.0",
      "resolved": "https://registry.npmjs.org/lucide-react/-/lucide-react-1.82.0.tgz",
      "integrity": "sha512-6jSApJxVZnyOGO5q7ygxiaVmzt87OtkfzpU5aD14ph32W78hBtmwEkVj2ehGyhfEynSM6TEEnFhPq24QhSOz6g==",
      "license": "ISC",
      "peerDependencies": {
        "@types/react": "*",
        "react": "^16.5.1 || ^17.0.0 || ^18.0.0 || ^19.0.0"
      },
      "peerDependenciesMeta": {
        "@types/react": {
          "optional": true
        }
      }
    },
    "node_modules/magic-string": {
      "version": "1.4.5",
      "resolved": "https://registry.npmjs.org/magic-string/-/magic-string-1.4.5.tgz",
      "integrity": "sha512-oLLC2+YvQUfAa+vxoufE/yc1icb87M9iXIRqAoR/2EhE/8cb3SF/+Gi0c2By1B+5Vz2e2vQtUvHiu1+63Znh+w==",
      "dev": true,
      "license": "MIT",
      "dependencies": {
        "@jridgewell/sourcemap-codec": "^1.6.0"
      }
    },
    "node_modules/nanoid": {
      "version": "3.3.20",
      "resolved": "https://registry.npmjs.org/nanoid/-/nanoid-3.3.20.tgz",
      "integrity": "sha512-uKdg2G3GNCKQn9byYOpxbGqrT2fGO5KRt5J/8b3pok8rT6qxGWF6hxMyJiEYtAf+FVyYuD9hRaDqX5uPFYJ4ZQ==",
      "funding": [
        {
          "type": "github",
          "url": "https://github.com/sponsors/ai"
        }
      ],
      "license": "MIT",
      "bin": {
        "nanoid": "bin/nanoid.cjs"
      },
      "engines": {
        "node": "^10 || ^12 || ^13.7 || ^14 || >=15.0.1"
      }
    },
    "node_modules/next": {
      "version": "16.4.6",
      "resolved": "https://registry.npmjs.org/next/-/next-16.4.6.tgz",
      "integrity": "sha512-QZJiYhaZLJMo2KpkQGQIwvmd79WVsAWeYIU554a8d7zArS3si/IRy3lBNV/rtYhE70oLwdLYhPAXLPx8HwcwtA==",
      "license": "MIT",
      "dependencies": {
        "@next/env": "16.4.6",
        "@swc/helpers": "0.5.23",
        "baseline-browser-mapping": "^2.9.19",
        "caniuse-lite": "^1.0.30001579",
        "postcss": "8.5.23",
        "styled-jsx": "5.1.6"
      },
      "bin": {
        "next": "dist/bin/next"
      },
      "engines": {
        "node": ">=20.9.0"
      },
      "optionalDependencies": {
        "@next/swc-darwin-arm64": "16.4.6",
        "@next/swc-darwin-x64": "16.4.6",
        "@next/swc-linux-arm64-gnu": "16.4.6",
        "@next/swc-linux-arm64-musl": "16.4.6",
        "@next/swc-linux-x64-gnu": "16.4.6",
        "@next/swc-linux-x64-musl": "16.4.6",
        "@next/swc-win32-arm64-msvc": "16.4.6",
        "@next/swc-win32-x64-msvc": "16.4.6",
        "sharp": "^0.35.5"
      },
      "peerDependencies": {
        "@opentelemetry/api": "^1.1.0",
        "@playwright/test": "^1.51.1",
        "babel-plugin-react-compiler": "*",
        "react": "^18.2.0 || 19.0.0-rc-de68d2f4-20241204 || ^19.0.0",
        "react-dom": "^18.2.0 || 19.0.0-rc-de68d2f4-20241204 || ^19.0.0",
        "sass": "^1.3.0"
      },
      "peerDependenciesMeta": {
        "@opentelemetry/api": {
          "optional": true
        },
        "@playwright/test": {
          "optional": true
        },
        "babel-plugin-react-compiler": {
          "optional": true
        },
        "sass": {
          "optional": true
        }
      }
    },
    "node_modules/next/node_modules/postcss": {
      "version": "8.5.23",
      "resolved": "https://registry.npmjs.org/postcss/-/postcss-8.5.23.tgz",
      "integrity": "sha512-g50586zr4bZmwFiTlflMu8E0bDTb5I5gertgwAKmsdUlTQIhZtunzUlD1WSzwcVWPoAVpsrA6vlfCD7oXvRwgg==",
      "funding": [
        {
          "type": "opencollective",
          "url": "https://opencollective.com/postcss/"
        },
        {
          "type": "tidelift",
          "url": "https://tidelift.com/funding/github/npm/postcss"
        },
        {
          "type": "github",
          "url": "https://github.com/sponsors/ai"
        }
      ],
      "license": "MIT",
      "dependencies": {
        "nanoid": "^3.3.16",
        "picocolors": "^1.1.1",
        "source-map-js": "^1.2.1"
      },
      "engines": {
        "node": "^10 || ^12 || >=14"
      }
    },
    "node_modules/picocolors": {
      "version": "1.1.1",
      "resolved": "https://registry.npmjs.org/picocolors/-/picocolors-1.1.1.tgz",
      "integrity": "sha512-xceH2snhtb5M9liqDsmEw56le376mTZkEX/jEb/RxNFyegNul7eNslCXP9FDj/Lcu0X8KEyMceP2ntpaHrDEVA==",
      "license": "ISC"
    },
    "node_modules/postcss": {
      "version": "8.5.33",
      "resolved": "https://registry.npmjs.org/postcss/-/postcss-8.5.33.tgz",
      "integrity": "sha512-RVHEU9/Pp1Fnjr/MpAJsZoADukCKhfIi15OunEYiGktIkYLkPVvC1sioWolGDS7XByMTx9m/IGbro0Js13zhnQ==",
      "dev": true,
      "funding": [
        {
          "type": "opencollective",
          "url": "https://opencollective.com/postcss/"
        },
        {
          "type": "tidelift",
          "url": "https://tidelift.com/funding/github/npm/postcss"
        },
        {
          "type": "github",
          "url": "https://github.com/sponsors/ai"
        }
      ],
      "license": "MIT",
      "dependencies": {
        "nanoid": "^3.3.20",
        "picocolors": "^1.1.1",
        "source-map-js": "^1.2.2"
      },
      "engines": {
        "node": "^10 || ^12 || >=14"
      }
    },
    "node_modules/react": {
      "version": "19.3.1",
      "resolved": "https://registry.npmjs.org/react/-/react-19.3.1.tgz",
      "integrity": "sha512-QNhWdt7nrgVWWQG58QuGsAR3jv3Hbe4mb4vz7w2csnHavciZJgda1CPNaldF6eVxv90ud3jUXpKlHL69gO38yw==",
      "license": "MIT",
      "engines": {
        "node": ">=0.10.0"
      }
    },
    "node_modules/react-dom": {
      "version": "19.3.1",
      "resolved": "https://registry.npmjs.org/react-dom/-/react-dom-19.3.1.tgz",
      "integrity": "sha512-Y0bARz53lhEC1NMCASs0/j+faB/zqt3R8hpvg1e8+61ZVJ4UL0UdC4cBbXfZMcIuhrfgeILTLe+ZeBCavQPtKQ==",
      "license": "MIT",
      "dependencies": {
        "scheduler": "^0.28.0"
      },
      "peerDependencies": {
        "react": "^19.3.1"
      }
    },
    "node_modules/scheduler": {
      "version": "0.28.0",
      "resolved": "https://registry.npmjs.org/scheduler/-/scheduler-0.28.0.tgz",
      "integrity": "sha512-juorfCmIkIw8tT+p5BXSm6PJjQF/ycEYmKyzURCIt/RaZIhL+PulbQ9Yu2z1HdOJDdqDTlxA1+xKBmHXJsczAw==",
      "license": "MIT"
    },
    "node_modules/semver": {
      "version": "7.8.6",
      "resolved": "https://registry.npmjs.org/semver/-/semver-7.8.6.tgz",
      "integrity": "sha512-9lpSSU4Mly3mrtruwLs1eLK6+gzbzqeBFwRNjIjE+9LuDpWdYctrQlQ3ej1Ilgi7gknpsTRnPoLP8DpCHqHIJw==",
      "license": "ISC",
      "optional": true,
      "bin": {
        "semver": "bin/semver.js"
      },
      "engines": {
        "node": ">=10"
      }
    },
    "node_modules/sharp": {
      "version": "0.35.5",
      "resolved": "https://registry.npmjs.org/sharp/-/sharp-0.35.5.tgz",
      "integrity": "sha512-Ywn4OnzGukp7CDMrp08RQ50YKmuwG47brZgIVPTvBaaAfQlRlygrRqSrxdCiL9M+LlzLBiJ68IR1QqvzHyjC7g==",
      "license": "Apache-2.0",
      "optional": true,
      "dependencies": {
        "@img/colour": "^1.1.0",
        "detect-libc": "^2.1.2",
        "semver": "^7.8.5"
      },
      "engines": {
        "node": ">=20.9.0"
      },
      "funding": {
        "url": "https://opencollective.com/libvips"
      },
      "optionalDependencies": {
        "@img/sharp-darwin-arm64": "0.35.5",
        "@img/sharp-darwin-x64": "0.35.5",
        "@img/sharp-freebsd-wasm32": "0.35.5",
        "@img/sharp-libvips-darwin-arm64": "1.3.4",
        "@img/sharp-libvips-darwin-x64": "1.3.4",
        "@img/sharp-libvips-linux-arm": "1.3.4",
        "@img/sharp-libvips-linux-arm64": "1.3.4",
        "@img/sharp-libvips-linux-ppc64": "1.3.4",
        "@img/sharp-libvips-linux-riscv64": "1.3.4",
        "@img/sharp-libvips-linux-s390x": "1.3.4",
        "@img/sharp-libvips-linux-x64": "1.3.4",
        "@img/sharp-libvips-linuxmusl-arm64": "1.3.4",
        "@img/sharp-libvips-linuxmusl-x64": "1.3.4",
        "@img/sharp-linux-arm": "0.35.5",
        "@img/sharp-linux-arm64": "0.35.5",
        "@img/sharp-linux-ppc64": "0.35.5",
        "@img/sharp-linux-riscv64": "0.35.5",
        "@img/sharp-linux-s390x": "0.35.5",
        "@img/sharp-linux-x64": "0.35.5",
        "@img/sharp-linuxmusl-arm64": "0.35.5",
        "@img/sharp-linuxmusl-x64": "0.35.5",
        "@img/sharp-webcontainers-wasm32": "0.35.5",
        "@img/sharp-win32-arm64": "0.35.5",
        "@img/sharp-win32-ia32": "0.35.5",
        "@img/sharp-win32-x64": "0.35.5"
      },
      "peerDependenciesMeta": {
        "@types/node": {
          "optional": true
        }
      }
    },
    "node_modules/source-map-js": {
      "version": "1.2.4",
      "resolved": "https://registry.npmjs.org/source-map-js/-/source-map-js-1.2.4.tgz",
      "integrity": "sha512-J7ZjMvHd9O1fcT/5V09QWaaSl2BbWx3F6O08spde82Namf9UB0GxRVIPiNbVsdKkoizHiSpTodo3vp2bAy91MA==",
      "license": "BSD-3-Clause",
      "engines": {
        "node": ">=6.0.0"
      }
    },
    "node_modules/styled-jsx": {
      "version": "5.1.6",
      "resolved": "https://registry.npmjs.org/styled-jsx/-/styled-jsx-5.1.6.tgz",
      "integrity": "sha512-qSVyDTeMotdvQYoHWLNGwRFJHC+i+ZvdBRYosOFgC+Wg1vx4frN2/RG/NA7SYqqvKNLf39P2LSRA2pu6n0XYZA==",
      "license": "MIT",
      "dependencies": {
        "client-only": "0.0.1"
      },
      "engines": {
        "node": ">= 12.0.0"
      },
      "peerDependencies": {
        "react": ">= 16.8.0 || 17.x.x || ^18.0.0-0 || ^19.0.0-0"
      },
      "peerDependenciesMeta": {
        "@babel/core": {
          "optional": true
        },
        "babel-plugin-macros": {
          "optional": true
        }
      }
    },
    "node_modules/tailwind-merge": {
      "version": "3.7.1",
      "resolved": "https://registry.npmjs.org/tailwind-merge/-/tailwind-merge-3.7.1.tgz",
      "integrity": "sha512-v7y4BV4FUlO8exj/4M5UXKeoowDiuugVUg3tkMNIyOUCOHy5xp8+5aWQeXCtZ2491sUV1YPsVeM9EveZ6/xuZQ==",
      "license": "MIT",
      "funding": {
        "type": "github",
        "url": "https://github.com/sponsors/dcastil"
      }
    },
    "node_modules/tailwindcss": {
      "version": "4.3.5",
      "resolved": "https://registry.npmjs.org/tailwindcss/-/tailwindcss-4.3.5.tgz",
      "integrity": "sha512-FcQk9BuffmEHJP2G0XmB2SplU1aLTI7j07Kunk+U74Ny+XiWOtzXz9aujFZ/avntw1e2cOv/3PkgzflQ7gX2vQ==",
      "dev": true,
      "license": "MIT"
    },
    "node_modules/tapable": {
      "version": "2.3.4",
      "resolved": "https://registry.npmjs.org/tapable/-/tapable-2.3.4.tgz",
      "integrity": "sha512-NHFiWnAbMJxNNpBwiO7jJVGDuqMxT9/oV8v57RR+fgBQShkJil5inGD8/xWy0hjLyHQyX1tu27QANhlz3KBqCg==",
      "dev": true,
      "license": "MIT",
      "engines": {
        "node": ">=6"
      },
      "funding": {
        "type": "opencollective",
        "url": "https://opencollective.com/webpack"
      }
    },
    "node_modules/tslib": {
      "version": "2.9.1",
      "resolved": "https://registry.npmjs.org/tslib/-/tslib-2.9.1.tgz",
      "integrity": "sha512-a4Ux9VKuIMHsOS7ENbEq6hK2ZGYIT27Rtl0E4eD9KqwxhKiQeMZE/9xb3IdYwWaSOyIBQLExhQgXDTYoiCxnWA==",
      "license": "0BSD"
    },
    "node_modules/typescript": {
      "version": "5.9.3",
      "resolved": "https://registry.npmjs.org/typescript/-/typescript-5.9.3.tgz",
      "integrity": "sha512-jl1vZzPDinLr9eUt3J/t7V6FgNEw9QjvBPdysz9KfQDD41fQrC2Y4vKQdiaUpFT4bXlb1RHhLpp8wtm6M5TgSw==",
      "dev": true,
      "license": "Apache-2.0",
      "bin": {
        "tsc": "bin/tsc",
        "tsserver": "bin/tsserver"
      },
      "engines": {
        "node": ">=14.17"
      }
    },
    "node_modules/undici-types": {
      "version": "8.9.0",
      "resolved": "https://registry.npmjs.org/undici-types/-/undici-types-8.9.0.tgz",
      "integrity": "sha512-KTDyRTYX8sWmKXAikPHHSyc63CRPETMctyjKFupcC6OBLXT3xsN0e9aF7m+mIXutFWpUXuedtowG7iLOzp0kQg==",
      "dev": true,
      "license": "MIT"
    }
  }
}
````

## lecturelens/frontend/package.json

````json
{
  "name": "lecturelens",
  "version": "0.1.0",
  "private": true,
  "scripts": {
    "dev": "next dev --hostname 127.0.0.1",
    "build": "next build",
    "start": "next start --hostname 127.0.0.1",
    "typecheck": "tsc --noEmit"
  },
  "dependencies": {
    "class-variance-authority": "0.7.1",
    "clsx": "2.1.1",
    "lucide-react": "1.82.0",
    "next": "16.4.6",
    "react": "19.3.1",
    "react-dom": "19.3.1",
    "tailwind-merge": "3.7.1"
  },
  "devDependencies": {
    "@tailwindcss/postcss": "4.3.5",
    "@types/node": "26.6.11",
    "@types/react": "19.3.3",
    "@types/react-dom": "19.3.0",
    "postcss": "8.5.33",
    "tailwindcss": "4.3.5",
    "typescript": "5.9.3"
  }
}
````

## lecturelens/frontend/postcss.config.mjs

````javascript
export default { plugins: { "@tailwindcss/postcss": {} } };
````

## lecturelens/frontend/public/signal.svg

````xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 260" role="img" aria-labelledby="title">
<title id="title">LectureLens — AI lecture and meeting assistant</title>
<defs>
  <linearGradient id="paper"><stop stop-color="#161831"/><stop offset="1" stop-color="#23204d"/></linearGradient>
  <linearGradient id="ink"><stop stop-color="#8c85fc"/><stop offset=".45" stop-color="#ccaaff"/><stop offset="1" stop-color="#b7efe5"/></linearGradient>
  <pattern id="grid" width="20" height="20" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".8" fill="#aaaaed" opacity=".27"/></pattern>
</defs>
<path fill="url(#paper)" d="M0 0h1200v260H0z"/>
<path fill="url(#grid)" d="M0 0h1200v260H0z"/>
<g fill="none" stroke="url(#ink)" stroke-width="1.25">
<path d="M620 113.0 C705 108.0 765 -52.0 835 64.0 S940 344.0 1010 202.0 S1140 -25.0 1235 42.0"/>
<path d="M620 114.8 C705 110.3 765 -48.6 835 65.1 S940 339.5 1010 199.2 S1140 -22.0 1235 45.6"/>
<path d="M620 116.7 C705 112.6 765 -45.1 835 66.3 S940 335.1 1010 196.4 S1140 -18.9 1235 49.2"/>
<path d="M620 118.5 C705 114.9 765 -41.7 835 67.4 S940 330.6 1010 193.6 S1140 -15.9 1235 52.8"/>
<path d="M620 120.3 C705 117.1 765 -38.3 835 68.6 S940 326.2 1010 190.8 S1140 -12.9 1235 56.4"/>
<path d="M620 122.1 C705 119.4 765 -34.9 835 69.7 S940 321.7 1010 188.0 S1140 -9.9 1235 60.0"/>
<path d="M620 124.0 C705 121.7 765 -31.4 835 70.9 S940 317.3 1010 185.2 S1140 -6.8 1235 63.6"/>
<path d="M620 125.8 C705 124.0 765 -28.0 835 72.0 S940 312.8 1010 182.4 S1140 -3.8 1235 67.2"/>
<path d="M620 127.6 C705 126.3 765 -24.6 835 73.1 S940 308.3 1010 179.6 S1140 -0.8 1235 70.8"/>
<path d="M620 129.5 C705 128.6 765 -21.1 835 74.3 S940 303.9 1010 176.8 S1140 2.3 1235 74.4"/>
<path d="M620 131.3 C705 130.9 765 -17.7 835 75.4 S940 299.4 1010 174.0 S1140 5.3 1235 78.0"/>
<path d="M620 133.1 C705 133.1 765 -14.3 835 76.6 S940 295.0 1010 171.2 S1140 8.3 1235 81.6"/>
<path d="M620 134.9 C705 135.4 765 -10.9 835 77.7 S940 290.5 1010 168.4 S1140 11.3 1235 85.2"/>
<path d="M620 136.8 C705 137.7 765 -7.4 835 78.9 S940 286.1 1010 165.6 S1140 14.4 1235 88.8"/>
<path d="M620 138.6 C705 140.0 765 -4.0 835 80.0 S940 281.6 1010 162.8 S1140 17.4 1235 92.4"/>
<path d="M620 140.4 C705 142.3 765 -0.6 835 81.1 S940 277.1 1010 160.0 S1140 20.4 1235 96.0"/>
<path d="M620 142.3 C705 144.6 765 2.9 835 82.3 S940 272.7 1010 157.2 S1140 23.5 1235 99.6"/>
<path d="M620 144.1 C705 146.9 765 6.3 835 83.4 S940 268.2 1010 154.4 S1140 26.5 1235 103.2"/>
<path d="M620 145.9 C705 149.1 765 9.7 835 84.6 S940 263.8 1010 151.6 S1140 29.5 1235 106.8"/>
<path d="M620 147.7 C705 151.4 765 13.1 835 85.7 S940 259.3 1010 148.8 S1140 32.5 1235 110.4"/>
<path d="M620 149.6 C705 153.7 765 16.6 835 86.9 S940 254.9 1010 146.0 S1140 35.6 1235 114.0"/>
<path d="M620 151.4 C705 156.0 765 20.0 835 88.0 S940 250.4 1010 143.2 S1140 38.6 1235 117.6"/>
<path d="M620 153.2 C705 158.3 765 23.4 835 89.1 S940 245.9 1010 140.4 S1140 41.6 1235 121.2"/>
<path d="M620 155.1 C705 160.6 765 26.9 835 90.3 S940 241.5 1010 137.6 S1140 44.7 1235 124.8"/>
<path d="M620 156.9 C705 162.9 765 30.3 835 91.4 S940 237.0 1010 134.8 S1140 47.7 1235 128.4"/>
<path d="M620 158.7 C705 165.1 765 33.7 835 92.6 S940 232.6 1010 132.0 S1140 50.7 1235 132.0"/>
<path d="M620 160.5 C705 167.4 765 37.1 835 93.7 S940 228.1 1010 129.2 S1140 53.7 1235 135.6"/>
<path d="M620 162.4 C705 169.7 765 40.6 835 94.9 S940 223.7 1010 126.4 S1140 56.8 1235 139.2"/>
<path d="M620 164.2 C705 172.0 765 44.0 835 96.0 S940 219.2 1010 123.6 S1140 59.8 1235 142.8"/>
<path d="M620 166.0 C705 174.3 765 47.4 835 97.1 S940 214.7 1010 120.8 S1140 62.8 1235 146.4"/>
<path d="M620 167.9 C705 176.6 765 50.9 835 98.3 S940 210.3 1010 118.0 S1140 65.9 1235 150.0"/>
<path d="M620 169.7 C705 178.9 765 54.3 835 99.4 S940 205.8 1010 115.2 S1140 68.9 1235 153.6"/>
<path d="M620 171.5 C705 181.1 765 57.7 835 100.6 S940 201.4 1010 112.4 S1140 71.9 1235 157.2"/>
<path d="M620 173.3 C705 183.4 765 61.1 835 101.7 S940 196.9 1010 109.6 S1140 74.9 1235 160.8"/>
<path d="M620 175.2 C705 185.7 765 64.6 835 102.9 S940 192.5 1010 106.8 S1140 78.0 1235 164.4"/>
<path d="M620 177.0 C705 188.0 765 68.0 835 104.0 S940 188.0 1010 104.0 S1140 81.0 1235 168.0"/>
</g>
<g font-family="Segoe UI,Arial,sans-serif" fill="#fff">
<text x="56" y="137" font-size="74" font-weight="700" letter-spacing="-4">LectureLens</text>
<text x="61" y="182" fill="#d8d8ec" font-size="24">AI lecture &amp; meeting assistant</text>
</g></svg>
````

## lecturelens/frontend/tsconfig.json

````json
{
  "compilerOptions": {
    "target": "ES2017",
    "lib": [
      "dom",
      "dom.iterable",
      "esnext"
    ],
    "allowJs": false,
    "skipLibCheck": true,
    "strict": true,
    "noEmit": true,
    "esModuleInterop": true,
    "module": "esnext",
    "moduleResolution": "bundler",
    "resolveJsonModule": true,
    "isolatedModules": true,
    "jsx": "react-jsx",
    "incremental": true,
    "plugins": [
      {
        "name": "next"
      }
    ],
    "paths": {
      "@/*": [
        "./*"
      ]
    }
  },
  "include": [
    "next-env.d.ts",
    "**/*.ts",
    "**/*.tsx",
    ".next/types/**/*.ts",
    ".next/dev/types/**/*.ts"
  ],
  "exclude": [
    "node_modules"
  ]
}
````
