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
