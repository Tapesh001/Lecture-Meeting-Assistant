<p align="center"><img src="frontend/public/signal.svg" width="100%" alt="LectureLens — AI lecture and meeting assistant"></p>

# LectureLens

A recording studio for lectures and meetings. Capture a class, find a passage by timestamp, and turn speech and slides into editable notes, flashcards and quizzes.

**F13 · Polish & Deploy** · [Open LectureLens](https://lecturelens-studio.vercel.app) · [API health](https://lecturelens-studio.vercel.app/health). The studio runs on Vercel Hobby and Render Free. Sign in, paste a public video link, then choose **Add YouTube video**. Open the transcript to generate timestamped text and study notes with the demo's shared free Gemini quota. [Try a YouTube link](https://lecturelens-studio.vercel.app/new#youtube)

![Recording studio with its animated audio signal](docs/screenshots/studio.png)

[App architecture](#app-architecture) · [Deploy the free demo](#deploy-the-free-demo) · [Evaluate five recordings](#evaluate-five-recordings) · [Full F13 source](docs/F13-source.md)

Open the [local recording studio](http://127.0.0.1:3000/new#record) to record, pause, review, and upload a take. You can also drop a lecture or meeting file into the [upload page](http://127.0.0.1:3000/new). Capture and media processing run locally.

[Quick start](#quick-start) · [Gemini setup](#try-your-fast-model) · [Offline tests](#verify-the-setup) · [Feature checklist](PROGRESS.md) · [Full specification](SPEC.md) · [F0 file-by-file source](docs/F0-source.md)

## App architecture

```mermaid
flowchart LR
    B[Browser and microphone] --> N[Next.js studio]
    N -->|Hosted same-origin API proxy| A[FastAPI on Render]
    B -->|Local development API| A
    A --> M[FFmpeg media processing]
    M --> F[Recording and audio files]
    A --> D[(SQLite private library)]
    A -->|When configured| G[Gemini models]
    A --> P[Chromium PDF export]
```

![Library in dark mode with three sample recordings](docs/screenshots/library.png)

Select **Settings** in the library to choose the device theme, light or dark. **Usage** shows minutes of distinct processed recordings, model calls and the current hourly upload count. Deleting a recording preserves its processed minutes. Model counters begin with F13 and count attempted generation and embedding calls. Cached responses, file transfers and SDK retries do not increment the counter. In the player, Space toggles playback and the arrow keys seek five seconds. Keyboard shortcuts leave form fields and native controls available for editing and navigation.

## Deploy the free demo

Use a personal Vercel Hobby account and a Render workspace without a payment method for this student demo. The blueprint provisions one Free web service. SQLite and uploads live on its temporary filesystem. A spin-down, restart or redeploy can erase accounts, recordings and share links. The local installation keeps its own persistent library. [Render Free](https://render.com/docs/free) · [Vercel Hobby](https://vercel.com/docs/plans/hobby)

1. Import the GitHub repository as a Next.js project on Vercel Hobby. Choose **frontend** as the root directory. Use the project's stable production domain for the next step. [Vercel dashboard](https://vercel.com/new)
2. Create a Render Blueprint from the same repository and branch `main`. Keep the `free` instance type and set `FRONTEND_ORIGIN` to the exact Vercel production origin, including `https://` and without a trailing slash. The Docker image includes FFmpeg, Chromium, fonts and KaTeX. The health path is `/health`. [Launch Render Blueprint](https://render.com/deploy?repo=https://github.com/Tapesh001/Lecture-Meeting-Assistant)
3. In Vercel's Production environment set `NEXT_PUBLIC_HOSTED_DEMO=true` and `BACKEND_ORIGIN` to the assigned HTTPS Render origin. Deploy or redeploy the frontend. The browser sends credentials to its own origin through the API rewrite. Keep Gemini credentials off the frontend.
4. Open the Vercel site, check **Backend connection**, sign up with a demo account, then upload a sample WAV from [the evaluation folder](backend/evaluation). A sleeping backend may take a minute to respond. The demo allows 4 MiB per file and ten upload attempts per account per rolling hour. Check playback, library, usage and sign-out before sharing the URL.
5. To enable YouTube analysis, transcription and notes on your own deployment, open the Render service's **Environment** settings. Add your free-tier project's `GEMINI_API_KEY` and set `FAST_MODEL`, `STT_MODEL` and `LLM_MODEL` to a model available on that tier. Save and deploy. Signed-in users share the project's Gemini quota. Recording, upload, playback and basic YouTube import also work with these variables empty.

To run the same backend image locally, use `docker build -t lecturelens .` followed by `docker run --rm -p 127.0.0.1:8000:8000 lecturelens` with port 8000 available. The build context excludes private configuration, the database and recordings.

**Verified locally** · 134 backend tests passed. The production frontend also completed signup, upload, playback, usage and logout through the hosted rewrite against a disposable HTTPS backend. The release Docker image processed a WAV with FFmpeg and exported a formula PDF with Chromium under a 512 MiB memory limit.

## Evaluate five recordings

The repository includes five original English speech-synthesis WAV files, reference transcripts and expected notes phrases across three lectures and two meetings. From `backend`, run:

```powershell
..\.venv\Scripts\python.exe -m scripts.evaluate
..\.venv\Scripts\python.exe -m scripts.evaluate --predictions path\to\predictions.json
```

The first command validates the five audio fixtures offline. The second scores real saved predictions using transcript word error rate (lower is better) and notes key-phrase recall (higher is better). Supply one object per sample ID, for example `{"forces": {"transcript": "...", "notes": "..."}}`, along with the other four entries. Synonyms can lower phrase recall, so inspect missed concepts manually. For a separately authorized model evaluation, `--live` transcribes each WAV, generates notes and scores them. Live mode uses the configured provider quota.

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

1. Choose **Add YouTube link** on the homepage, sign in, and paste a public embeddable video URL into **Public YouTube link**. [Open the live form](https://lecturelens-studio.vercel.app/new#youtube)
2. Select **Add YouTube video**. With no Gemini key, the backend asks YouTube's oEmbed API for the video's published title. Open the source from the result or revisit the recording in your library.
3. For AI transcription and notes, set `GEMINI_API_KEY`, `STT_MODEL` and `LLM_MODEL` in the private project environment. Setting `FAST_MODEL` also enables the existing Gemini video check. Restart the backend after changing these settings.

**Local API** · `POST /api/youtube` accepts a JSON object with `url` and optional `title`, `kind`, and `language`. Poll the returned job ID at `GET /api/jobs/{job_id}`. A linked job includes its canonical URL and, on success, the published title or a Gemini-generated label. SQLite stores these alongside the lecture and job metadata. [Google’s public YouTube input guide](https://ai.google.dev/gemini-api/docs/video-understanding#youtube) · [Complete F3 source changes](docs/F3-source.md)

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
