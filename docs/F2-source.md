# F2 source notebook

Complete files for live recording and motion, with paths relative to the provided workspace.

## lecturelens/PROGRESS.md

````markdown
# LectureLens progress

- [x] F0 — Setup
- [x] F1 — Upload & Media Processing
- [x] F2 — Live Recording in the Browser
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

**Current milestone · F2 — Live Recording in the Browser**

Open the [local recording studio](http://127.0.0.1:3000/new#record) to record, pause, review, and upload a take. You can also drop a lecture or meeting file into the [upload page](http://127.0.0.1:3000/new). Capture and media processing run locally.

[Quick start](#quick-start) · [Gemini setup](#try-your-fast-model) · [Offline tests](#verify-the-setup) · [Feature checklist](PROGRESS.md) · [Full specification](SPEC.md) · [F0 file-by-file source](docs/F0-source.md)

## Upload a recording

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

## lecturelens/frontend/app/layout.tsx

````tsx
import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./globals.css";
import "./studio.css";

export const metadata: Metadata = {
  title: "LectureLens | Local workspace",
  description: "Record lectures and meetings, review your take, and prepare the audio locally.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return <html lang="en"><body>{children}</body></html>;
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
      <h1>New recording</h1>
      <p className="intro">Capture live audio or upload a lecture or meeting from your computer.</p>
      <UploadForm />
    </main>
  </>;
}
````

## lecturelens/frontend/app/page.tsx

````tsx
import { AudioLines, BookOpen, ChevronDown, Laptop } from "lucide-react";
import { HealthCard } from "@/components/health-card";
import { SignalLens } from "@/components/signal-lens";
import { CaptureStory } from "@/components/capture-story";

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
        <div className="hero studio-hero">
          <SignalLens />
          <div className="hero-copy">
            <p className="eyebrow"><span />AI LECTURE &amp; MEETING ASSISTANT</p>
            <h1><span>Recording</span><em>studio.</em></h1>
            <p>Capture a lecture as it happens, or bring a recording of your own.</p>
            <div className="hero-actions"><a href="/new#record" className="new-recording">Record live</a>
              <a href="/new" className="secondary-action">Upload a recording</a></div>
          </div>
        </div>
        <CaptureStory />
        <div className="panels workspace-tools">
          <HealthCard />
          <section className="panel" aria-labelledby="guide-title">
            <div className="panel-heading"><span className="tile mint"><BookOpen size={22}/></span><h2 id="guide-title">Setup guide</h2></div>
            <div className="guide">{guide.map(([title, help, command]) => (
              <details key={title}><summary>{title}<ChevronDown size={16}/></summary><p>{help}</p><pre><code>{command}</code></pre></details>
            ))}</div>
          </section>
        </div>
      </main>
      <footer className="shell"><span>LectureLens</span><a className="footer-link" href="/new#record">Open recording studio</a></footer>
    </>
  );
}
````

## lecturelens/frontend/app/studio.css

````css
/* The grid and signal colours tie the landing scene to the live recorder. */
:root { --ink: #19192d; --violet: #5b43be; --ice: #a2edee; --ease: cubic-bezier(.2,.78,.22,1); }
header { position: sticky; top: 0; z-index: 5; background: #fafafdF7; backdrop-filter: blur(14px); }
.studio-hero { display: flex; align-items: center; min-height: clamp(480px, 71vh, 680px); margin-top: 1.4rem; border-radius: 22px; background-color: #100f24; background-image: radial-gradient(ellipse at 76% 49%, #29223f, transparent 58%), radial-gradient(#444259 1px, transparent 1px); background-size: auto, 20px 20px; }
.studio-hero .hero-copy { position: relative; max-width: 51%; }
.studio-hero h1 { font-size: clamp(4rem, 7.8vw, 7rem); line-height: .94; }
.studio-hero h1 span, .studio-hero h1 em { display: block; }
.studio-hero h1 em { font-family: Georgia, serif; font-weight: 400; color: #c4bbff; }
.studio-hero .eyebrow { font-size: .78rem; }
.hero-actions { display: flex; gap: .75rem; align-items: center; flex-wrap: wrap; margin-top: 1.5rem; }
.hero-actions a { margin: 0; border-radius: 100px; padding: .72rem 1.15rem; font-weight: 650; }
.hero-actions .new-recording { background: var(--ice); color: #17292e; }
.secondary-action { border: 1px solid #858199; color: #fff; }
.lens-scene { position: absolute; inset: 2% -1% 2% 48%; }
.lens-scene canvas { width: 100%; height: 100%; display: block; }
.motion-toggle { position: absolute; bottom: 1rem; right: 2rem; color: #fff; background: #252438; border: 1px solid #716d85; border-radius: 50%; width: 40px; height: 40px; display: grid; place-items: center; }
.story { display: grid; grid-template-columns: 1fr 1fr; gap: clamp(2rem, 7vw, 8rem); align-items: start; padding: 3rem clamp(0rem, 2vw, 2rem); }
.story-visual { position: sticky; top: 20vh; padding-block: 1.2rem; }
.footer-link { color: #46338c; font-weight: 650; text-decoration: underline; text-underline-offset: .25em; }
.story h2 { font-size: clamp(2rem, 4.1vw, 4rem); line-height: 1.05; max-width: 10em; }
.track-art { display: flex; align-items: center; justify-content: space-between; height: 105px; padding: 1rem; margin-top: 1.6rem; background: #1b192d; border-radius: 12px; overflow: hidden; }
.track-art i { flex: 1; max-width: 5px; margin: 1px; background: #b8a9ff; border-radius: 99px; }
[data-step="1"] .track-art i { transform: scaleY(.66); background: #a2edee; }
[data-step="2"] .track-art i { background: #c4bcff; }
[data-step="2"] .track-art i:nth-child(12n) { transform: scaleY(.08); background: white; }
.chapters article { padding: clamp(1.6rem, 4.5vh, 3.1rem) 0; border-top: 1px solid #c7c6d6; }
.chapters h3 { font-size: clamp(1.5rem, 3vw, 2.35rem); font-weight: 650; letter-spacing: -.045em; }
.chapters article[data-current="true"] h3 { color: var(--violet); }
.chapters p { margin-top: .5rem; max-width: 31em; line-height: 1.6; color: #56566c; }
.source-picker { display: grid; grid-template-columns: 1fr 1fr; padding: 4px; border-radius: 10px; background: #eeedf5; }
.source-picker button { display: flex; align-items: center; justify-content: center; gap: .45rem; padding: .6rem; border-radius: 7px; }
.source-picker button[aria-pressed="true"] { background: white; color: #49339a; box-shadow: 0 1px 5px #30244922; font-weight: 650; }
.recorder, .take-preview { display: grid; gap: .8rem; }
.rec-display { background: linear-gradient(130deg,#1b192e,#302848); padding: 1rem 1.25rem; border-radius: 12px; color: white; }
.rec-top, .rec-top span:first-child, .rec-actions { display: flex; align-items: center; gap: .55rem; }
.rec-top { justify-content: space-between; font-size: .875rem; text-transform: capitalize; color: #e3daf7; }
.rec-display[data-phase="recording"] .rec-top span:last-child { color: #98efdc; }
.rec-display output { display: block; font: 500 3rem/1.3 ui-monospace, monospace; letter-spacing: -.06em; margin: .6rem 0; }
.rec-display meter { width: 100%; height: 1rem; }
.upload-fields .consent { display: flex; align-items: center; gap: .6rem; font-weight: 450; }
.upload-fields input[type="checkbox"]:not([hidden]) { width: 1.1rem; height: 1.1rem; flex-shrink: 0; accent-color: var(--violet); }
.rec-actions { flex-wrap: wrap; }
.take-preview audio { width: 100%; }
.progress-track { height: .52rem; overflow: hidden; margin-top: .5rem; border-radius: 1rem; background: #e7e6ef; }
.progress-track i { width: 100%; height: 100%; transform-origin: left; background: linear-gradient(90deg,#5843b0,#9082e8); }
@media (prefers-reduced-motion: no-preference) {
  @view-transition { navigation: auto; }
  ::view-transition-old(root) { animation: leave-view .18s ease-in both; }
  ::view-transition-new(root) { animation: enter-view .34s var(--ease) both; }
  .mast, .intake nav, .intake h1, .intake .intro, .hero-copy > *, .studio-hero h1 em, .intake .panel, .recorder, .drop-zone, .take-preview, .pipeline-card .metrics, .job-badge, details[open] > :not(summary) { animation: enter-view .52s var(--ease) backwards; }
  .studio-hero h1, .intake h1 { animation-delay: .07s; }
  .studio-hero h1 em, .intake .intro { animation-delay: .13s; }
  .hero-copy > p:not(.eyebrow), .intake .panel { animation-delay: .17s; }
  .hero-actions, .intake .pipeline-card { animation-delay: .23s; }
  .lens-scene { animation: lens-arrival 1.1s var(--ease) both; }
  .hero-actions a, .source-picker button, .drop-zone, button:not(:disabled), .track-art i, .chapters h3 { transition: transform .25s var(--ease), color .25s, background-color .28s; }
  .hero-actions a:hover, .rec-actions button:enabled:hover { transform: translateY(-2px); }
  .progress-track i { transition: transform .34s var(--ease); }
  button:enabled:active { transform: scale(.98); }
  @supports (animation-timeline: view()) {
    .chapters article, .workspace-tools .panel, footer.shell { animation: enter-view linear both; animation-timeline: view(); animation-range: entry 0% entry 75%; }
  }
}
@keyframes enter-view { from { opacity: 0; transform: translateY(14px); } to { opacity: 1; transform: translateY(0); } }
@keyframes leave-view { to { opacity: 0; transform: translateY(-8px); } }
@keyframes lens-arrival { from { opacity: 0; transform: scale(.84) rotate(-10deg); } to { opacity: 1; transform: none; } }
@media (prefers-reduced-motion: reduce) { .motion-toggle { display: none; } }
@media (max-width: 700px) {
  .studio-hero { display: flex; align-items: flex-start; flex-direction: column-reverse; padding: 1.4rem; min-height: 0; }
  .studio-hero .hero-copy { max-width: 100%; }
  .studio-hero h1 { font-size: clamp(3.5rem, 13vw, 5rem); }
  .lens-scene { position: relative; inset: auto; width: 100%; height: clamp(170px, 46vw, 260px); }
  .motion-toggle { right: 0; bottom: .3rem; }
  .story { grid-template-columns: minmax(0,1fr); padding: 1.5rem 0; gap: .7rem; }
  .story-visual { position: static; }
  .track-art { height: 80px; }
}
````

## lecturelens/frontend/components/capture-story.tsx

````tsx
"use client";

import { useEffect, useRef, useState } from "react";

const steps = [
  ["Capture", "Record with your microphone, or bring an audio or video file from your device."],
  ["Prepare", "LectureLens extracts the audio and converts it to a single 16 kHz channel on your laptop."],
  ["Split", "Long recordings become ten-minute chunks with a five-second overlap by default, preserving the sound on either side of a cut."],
];

export function CaptureStory() {
  const section = useRef<HTMLElement>(null);
  const [active, setActive] = useState(0);
  useEffect(() => {
    const rows = section.current?.querySelectorAll("article");
    if (!rows) return;
    let frame = 0;
    function update() {
      frame = 0;
      const line = window.innerHeight * .57;
      let closest = 0;
      rows?.forEach((row, i) => { if (row.getBoundingClientRect().top <= line) closest = i; });
      setActive(closest);
    }
    function queue() { if (!frame) frame = requestAnimationFrame(update); }
    update();
    window.addEventListener("scroll", queue, { passive: true }); window.addEventListener("resize", queue);
    return () => { cancelAnimationFrame(frame); window.removeEventListener("scroll", queue); window.removeEventListener("resize", queue); };
  }, []);
  return <section ref={section} className="story" aria-labelledby="story-heading">
    <div className="story-visual" data-step={active}>
      <h2 id="story-heading">From room to waveform.</h2>
      <div className="track-art" aria-hidden="true">
        {Array.from({length: 60}, (_, i) => {
          const envelope = .2 + .8 * Math.abs(Math.sin(i * .14) * Math.cos(i * .23));
          return <i key={i} style={{height: `${12 + 85 * envelope * Math.abs(Math.cos(i * .96))}%`}}/>;
        })}
      </div>
    </div>
    <div className="chapters">{steps.map(([name, detail], i) =>
      <article key={name} data-current={active === i}><h3>{name}</h3><p>{detail}</p></article>)}</div>
  </section>;
}
````

## lecturelens/frontend/components/live-recorder.tsx

````tsx
"use client";

import { useEffect, useRef, useState } from "react";
import { Mic, Pause, Play, Square } from "lucide-react";
import { Button } from "@/components/ui/button";

type Phase = "idle" | "requesting" | "recording" | "paused" | "finishing";
type Props = {
  maxBytes: number; disabled: boolean;
  onActive: (active: boolean) => void;
  onReady: (file: File) => void;
};

export function LiveRecorder({ maxBytes, disabled, onActive, onReady }: Props) {
  const [consent, setConsent] = useState(false);
  const [phase, setPhase] = useState<Phase>("idle");
  const [elapsed, setElapsed] = useState(0);
  const [level, setLevel] = useState(0);
  const [error, setError] = useState("");
  const session = useRef(0);
  const recorder = useRef<MediaRecorder | null>(null);
  const release = useRef<() => void>(() => {});
  const accumulated = useRef(0);
  const started = useRef(0);
  const active = phase !== "idle";

  useEffect(() => {
    function leave() {
      session.current++;
      release.current();
    }
    window.addEventListener("pagehide", leave);
    function restore(event: PageTransitionEvent) {
      if (!event.persisted) return;
      setPhase("idle"); setConsent(false); setLevel(0); onActive(false);
    }
    window.addEventListener("pageshow", restore);
    return () => {
      window.removeEventListener("pagehide", leave);
      window.removeEventListener("pageshow", restore);
      leave();
    };
  }, [onActive]);

  function time() {
    return accumulated.current + (started.current ? performance.now() - started.current : 0);
  }

  function endClock() {
    accumulated.current = time();
    started.current = 0;
    setElapsed(Math.floor(accumulated.current / 1000));
    setLevel(0);
  }

  async function start() {
    if (!consent || active || disabled) return;
    setError("");
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
      setError("Microphone recording needs a supported browser on localhost or HTTPS.");
      return;
    }
    const mimeType = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4"].find(t => MediaRecorder.isTypeSupported(t));
    if (!mimeType) {
      setError("This browser cannot record WebM or MP4 audio. Use a supported browser or upload a file.");
      return;
    }
    const id = ++session.current;
    onActive(true);
    setPhase("requesting");
    let stream: MediaStream | undefined;
    let context: AudioContext | undefined;
    let tick: number | undefined;
    const clean = () => {
      window.clearInterval(tick);
      const device = recorder.current;
      if (device && device.state !== "inactive") device.stop();
      stream?.getTracks().forEach(track => track.stop());
      if (context && context.state !== "closed") void context.close().catch(() => {});
      recorder.current = null;
    };
    release.current = clean;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (id !== session.current) { stream.getTracks().forEach(track => track.stop()); return; }
      const device = new MediaRecorder(stream, { mimeType });
      recorder.current = device;
      context = new AudioContext();
      const analyser = context.createAnalyser();
      analyser.fftSize = 512;
      context.createMediaStreamSource(stream).connect(analyser);
      await context.resume();
      if (id !== session.current) return;
      const samples = new Float32Array(analyser.fftSize);
      const parts: Blob[] = [];
      let bytes = 0;
      let problem = "";
      device.ondataavailable = event => {
        if (id !== session.current || problem) return;
        bytes += event.data.size;
        if (bytes > maxBytes) {
          problem = "This take exceeded the upload limit. Record a shorter take.";
          if (device.state !== "inactive") device.stop();
        } else if (event.data.size) parts.push(event.data);
      };
      device.onerror = () => {
        problem = "Recording was interrupted. Check your microphone and try again.";
        if (device.state !== "inactive") device.stop();
      };
      device.onstop = () => {
        if (id !== session.current) return;
        endClock();
        clean();
        onActive(false);
        setPhase("idle");
        setConsent(false);
        if (problem || !parts.length) {
          setError(problem || "The microphone produced no audio. Try another take.");
          return;
        }
        const ext = mimeType.includes("mp4") ? "m4a" : "webm";
        const stamp = new Date().toISOString().slice(0, 19).replace(/[:T]/g, "-");
        onReady(new File(parts, `Recording ${stamp}.${ext}`, { type: mimeType }));
      };
      device.start(500);
      accumulated.current = 0;
      started.current = performance.now();
      setElapsed(0);
      setPhase("recording");
      tick = window.setInterval(() => {
        if (device.state !== "recording") return;
        analyser.getFloatTimeDomainData(samples);
        const energy = samples.reduce((sum, sample) => sum + sample * sample, 0);
        setLevel(Math.min(100, Math.round(250 * Math.sqrt(energy / samples.length))));
        setElapsed(Math.floor(time() / 1000));
      }, 100);
    } catch (cause) {
      if (id !== session.current) return;
      clean();
      onActive(false);
      setPhase("idle");
      const name = cause instanceof DOMException ? cause.name : "";
      setError(name === "NotAllowedError" ? "Microphone permission was denied. Allow microphone access and try again."
        : "Could not open the microphone. Check the input device and try again.");
    }
  }

  function pauseOrResume() {
    const device = recorder.current;
    if (!device) return;
    if (device.state === "recording") {
      device.pause();
      endClock();
      setPhase("paused");
    } else if (device.state === "paused") {
      device.resume();
      started.current = performance.now();
      setPhase("recording");
    }
  }

  return <div className="recorder">
    <div className="rec-display" data-phase={phase}>
      <div className="rec-top"><span><Mic size={16}/> Microphone</span><span role="status">{phase === "idle" ? "Standby" : phase}</span></div>
      <output aria-label="Recording time" aria-live="off">{String(Math.floor(elapsed / 60)).padStart(2, "0")}:{String(elapsed % 60).padStart(2, "0")}</output>
      <label className="level-label">Input level<meter min={0} max={100} value={level}/></label>
    </div>
    <label className="consent"><input type="checkbox" checked={consent} disabled={active || disabled}
      onChange={e => setConsent(e.target.checked)}/> Make sure everyone being recorded has agreed.</label>
    {error && <p role="alert" className="notice">{error}</p>}
    <div className="rec-actions">
      {!active && <Button disabled={!consent || disabled} onClick={start}><Mic size={16}/>Start recording</Button>}
      {phase === "requesting" && <Button onClick={() => {
        session.current++; release.current(); setPhase("idle"); onActive(false);
      }}>Cancel microphone request</Button>}
      {(phase === "recording" || phase === "paused") && <>
        <Button onClick={pauseOrResume}>{phase === "paused" ? <Play size={16}/> : <Pause size={16}/>}
          {phase === "paused" ? "Resume" : "Pause"}</Button>
        <Button onClick={() => {
          const device = recorder.current;
          if (device && device.state !== "inactive") { endClock(); setPhase("finishing"); device.stop(); }
        }}><Square size={16}/>Stop recording</Button>
      </>}
    </div>
  </div>;
}
````

## lecturelens/frontend/components/signal-lens.tsx

````tsx
"use client";

import { useEffect, useRef, useState } from "react";
import { Pause, Play } from "lucide-react";

export function SignalLens() {
  const surface = useRef<HTMLCanvasElement>(null);
  const lastPhase = useRef(0);
  const [paused, setPaused] = useState(false);

  useEffect(() => {
    const canvas = surface.current;
    const pen = canvas?.getContext("2d");
    if (!canvas || !pen) return;
    const element = canvas;
    const ctx = pen;
    const motion = matchMedia("(prefers-reduced-motion: reduce)");
    let visible = true, frame = 0, previous = 0, phase = lastPhase.current;
    let tilt = 0, target = 0;
    function draw(now: number) {
      frame = 0;
      const width = element.clientWidth, height = element.clientHeight;
      if (!width || !height) return;
      const ratio = Math.min(devicePixelRatio, 2);
      if (element.width !== Math.round(width * ratio) || element.height !== Math.round(height * ratio)) {
        element.width = Math.round(width * ratio);
        element.height = Math.round(height * ratio);
      }
      const moving = visible && !document.hidden && !motion.matches && !paused;
      if (moving && previous) phase += Math.min(now - previous, 60) * .00028;
      previous = now;
      tilt += ((moving ? target : 0) - tilt) * .07;
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
      ctx.clearRect(0, 0, width, height);
      const radius = Math.min(width * .43, height * .41);
      const angle = -.82 + .12 * Math.sin(phase) + tilt;
      // Project a stack of rippled rings to give the signal a hollow, rotating core.
      for (let ring = 0; ring < 76; ring++) {
        const t = ring / 75, v = t * Math.PI * 2;
        ctx.beginPath();
        for (let i = 0; i <= 150; i++) {
          const u = i / 150 * Math.PI * 2;
          const ripple = .065 * Math.sin(4 * u + phase * 2 + v) + .035 * Math.cos(7 * u - phase);
          const r = .70 + .22 * Math.cos(v) + ripple;
          const x = r * Math.cos(u), y = r * Math.sin(u);
          const z = .28 * Math.sin(v) + .16 * Math.sin(3 * u + phase);
          const a = x * Math.cos(angle) + z * Math.sin(angle);
          const depth = z * Math.cos(angle) - x * Math.sin(angle);
          const scale = radius / (1 - depth * .14);
          const px = width / 2 + scale * (a * .91 - y * .40);
          const py = height / 2 + scale * (a * .40 + y * .91);
          if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
        }
        ctx.strokeStyle = `hsla(${185 + 86 * t}, 95%, ${62 + 17 * Math.sin(t * Math.PI)}%, .58)`;
        ctx.lineWidth = 1.15;
        ctx.stroke();
      }
      if (moving) frame = requestAnimationFrame(draw);
    }
    function refresh() {
      cancelAnimationFrame(frame);
      previous = 0;
      frame = requestAnimationFrame(draw);
    }
    function point(e: PointerEvent) {
      const rect = element.getBoundingClientRect();
      target = ((e.clientX - rect.left) / rect.width - .5) * .45;
    }
    function reset() { target = 0; }
    const observer = new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; refresh(); });
    const resize = new ResizeObserver(refresh);
    observer.observe(element); resize.observe(element);
    motion.addEventListener("change", refresh);
    document.addEventListener("visibilitychange", refresh);
    element.addEventListener("pointermove", point);
    element.addEventListener("pointerleave", reset);
    refresh();
    return () => {
      lastPhase.current = phase;
      cancelAnimationFrame(frame); observer.disconnect(); resize.disconnect();
      motion.removeEventListener("change", refresh);
      document.removeEventListener("visibilitychange", refresh);
      element.removeEventListener("pointermove", point);
      element.removeEventListener("pointerleave", reset);
    };
  }, [paused]);

  return <div className="lens-scene">
    <canvas ref={surface} aria-hidden="true"/>
    <button type="button" className="motion-toggle" aria-label={paused ? "Play signal animation" : "Pause signal animation"}
      onClick={() => setPaused(p => !p)}>{paused ? <Play size={16}/> : <Pause size={16}/>}</button>
  </div>;
}
````

## lecturelens/frontend/components/upload-form.tsx

````tsx
"use client";

import { useEffect, useRef, useState } from "react";
import { Activity, FileAudio, Mic, Upload } from "lucide-react";
import { LiveRecorder } from "@/components/live-recorder";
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
    <div className="progress-track" role="progressbar" aria-label={label}
      aria-valuenow={value} aria-valuemin={0} aria-valuemax={100}>
      <i style={{ transform: `scaleX(${value / 100})` }}/>
    </div>
  </div>;
}

export function UploadForm() {
  const [source, setSource] = useState<"upload" | "record">("upload");
  const [capturing, setCapturing] = useState(false);
  const [take, setTake] = useState<File | null>(null);
  const [preview, setPreview] = useState("");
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
    if (window.location.hash === "#record") setSource("record");
    setJobId(new URLSearchParams(window.location.search).get("job") || "");
    return () => transfer.current?.abort();
  }, []);

  useEffect(() => {
    if (!take) { setPreview(""); return; }
    const url = URL.createObjectURL(take);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [take]);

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
    if (!file || busy || capturing) return;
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
      <div className="source-picker" role="group" aria-label="Recording source">
        {(["upload", "record"] as const).map(mode => <button type="button" key={mode}
          aria-pressed={source === mode} disabled={busy || capturing}
          onClick={() => {
            if (source === mode) return;
            setSource(mode); clearProgress(); setError("");
            const next = mode === "record" ? take : null;
            setFile(next); setTitle(next?.name.replace(/\.[^.]+$/, "") || "");
          }}>{mode === "upload" ? <Upload size={16}/> : <Mic size={16}/>}
          {mode === "upload" ? "Upload file" : "Record live"}</button>)}
      </div>
      {source === "record" ? <>
        <LiveRecorder disabled={busy || !options} maxBytes={options?.max_bytes || 0}
          onActive={setCapturing} onReady={clip => { setTake(clip); selectFile(clip); }} />
        {preview && !capturing && <div className="take-preview"><strong>Review your take</strong>
          <audio controls aria-label="Recorded audio preview" src={preview}/></div>}
      </> : <>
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
        : "Loading upload settings…"}</p></>}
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
      <Button type="submit" disabled={!file || busy || capturing || !options}><Upload size={16}/>Upload recording</Button>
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

## lecturelens/frontend/tests/recording_smoke.py

````python
"""Run against the local app with Chrome installed. Uses Chrome's synthetic audio device."""
from playwright.sync_api import expect, sync_playwright

BASE = "http://127.0.0.1:3000"


def check_recording(browser):
    context = browser.new_context(permissions=["microphone"])
    page = context.new_page()
    page.goto(BASE)
    pause_art = page.get_by_role("button", name="Pause signal animation")
    pause_art.click()
    expect(page.get_by_role("button", name="Play signal animation")).to_be_visible()
    scene = page.locator(".lens-scene canvas")
    paused = scene.evaluate("canvas => canvas.toDataURL()")
    page.wait_for_timeout(200)
    assert scene.evaluate("canvas => canvas.toDataURL()") == paused
    page.get_by_role("button", name="Play signal animation").click()
    page.wait_for_function("before => document.querySelector('canvas').toDataURL() !== before", arg=paused)
    page.get_by_role("heading", name="Split", exact=True).scroll_into_view_if_needed()
    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    expect(page.locator(".story-visual")).to_have_attribute("data-step", "2")
    page.get_by_role("link", name="Record live", exact=True).click()
    start = page.get_by_role("button", name="Start recording")
    expect(start).to_be_disabled()
    box = page.get_by_role("checkbox")
    box.focus()
    box.press("Space")
    start.press("Enter")
    pause = page.get_by_role("button", name="Pause", exact=True)
    expect(pause).to_be_visible()
    page.wait_for_function("document.querySelector('meter').value > 0")
    timer = page.get_by_label("Recording time")
    expect(timer).not_to_have_text("00:00")
    pause.click()
    frozen = timer.inner_text()
    page.wait_for_timeout(1150)
    expect(timer).to_have_text(frozen)
    page.get_by_role("button", name="Resume").click()
    expect(timer).not_to_have_text(frozen)
    page.get_by_role("button", name="Stop recording").click()
    expect(page.get_by_label("Recorded audio preview")).to_be_visible()
    expect(box).not_to_be_checked()
    expect(start).to_be_disabled()
    page.get_by_label("Title", exact=True).fill("F2 synthetic microphone test")
    page.get_by_role("button", name="Upload recording", exact=True).click()
    expect(page.get_by_text("Media ready", exact=True)).to_be_visible(timeout=30000)
    expect(page.get_by_text("16 kHz", exact=True)).to_be_visible()
    page.reload()
    expect(page.get_by_text("Media ready", exact=True)).to_be_visible()
    context.close()


def check_mobile_and_denial(browser):
    context = browser.new_context(viewport={"width": 375, "height": 780}, reduced_motion="reduce")
    # Make permission denial deterministic without touching the machine's real microphone.
    context.add_init_script("""navigator.mediaDevices.getUserMedia = async () => {
      throw new DOMException("Permission denied", "NotAllowedError");
    };""")
    page = context.new_page()
    page.goto(BASE)
    expect(page.get_by_role("button", name="Pause signal animation")).to_be_hidden()
    assert page.locator(".lens-scene").evaluate("el => getComputedStyle(el).animationName") == "none"
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.get_by_role("link", name="Record live", exact=True).click()
    page.get_by_role("checkbox").check()
    page.get_by_role("button", name="Start recording").click()
    expect(page.get_by_role("alert").filter(has_text="permission was denied")).to_be_visible()
    page.get_by_role("button", name="Upload file").click()
    expect(page.get_by_role("button", name="Drop your recording here or choose a file")).to_be_enabled()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    context.close()


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome", headless=True,
                                             args=["--use-fake-device-for-media-stream",
                                                   "--use-fake-ui-for-media-stream"])
        try:
            check_recording(browser)
            check_mobile_and_denial(browser)
            print("Passed recording, media processing, motion, mobile and permission checks.")
        finally:
            browser.close()
````
