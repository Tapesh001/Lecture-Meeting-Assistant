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
