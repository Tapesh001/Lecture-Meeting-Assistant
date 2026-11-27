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