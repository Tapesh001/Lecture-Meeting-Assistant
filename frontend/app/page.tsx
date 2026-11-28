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
        <a className="local" href="/library"><Laptop size={17} />My library</a>
      </div></header>
      <main className="shell">
        <div className="hero studio-hero">
          <SignalLens />
          <div className="hero-copy">
            <p className="eyebrow"><span />AI LECTURE &amp; MEETING ASSISTANT</p>
            <h1><span>Recording</span><em>studio.</em></h1>
            <p>Capture a lecture as it happens, or bring a recording of your own.</p>
            <div className="hero-actions"><a href="/new#record" className="new-recording">Record live</a>
              <a href="/new" className="secondary-action">Upload a recording</a>
              <a href="/new#youtube" className="secondary-action">Add YouTube link</a></div>
          </div>
        </div>
        <CaptureStory />
        <div className="panels workspace-tools">
          <HealthCard />
          {process.env.NEXT_PUBLIC_HOSTED_DEMO === "true" ? <section className="panel"><h2>Try the recording studio</h2><p>Use a short sample under 4 MiB. The free demo supports recording and playback. AI tools require a configured model.</p><a href="/new" className="footer-link">Open studio</a></section> : <section className="panel" aria-labelledby="guide-title">
            <div className="panel-heading"><span className="tile mint"><BookOpen size={22}/></span><h2 id="guide-title">Setup guide</h2></div>
            <div className="guide">{guide.map(([title, help, command]) => (
              <details key={title}><summary>{title}<ChevronDown size={16}/></summary><p>{help}</p><pre><code>{command}</code></pre></details>
            ))}</div>
          </section>}
        </div>
      </main>
      <footer className="shell"><a href="/settings">Settings</a><a className="footer-link" href="/new#record">Open recording studio</a></footer>
    </>
  );
}
