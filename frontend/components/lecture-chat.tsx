"use client";

import { apiFetch } from "@/lib/api";

import { useEffect, useRef, useState } from "react";
import { MessageSquareText } from "lucide-react";
import { Button } from "@/components/ui/button";
import { NoteText } from "@/components/note-text";
import { slideTime } from "@/components/slide-reading";

type Citation = { label: string; seconds: number | null; slide_id: string | null; quote: string };
type Turn = {
  id: number; question: string; status: "working" | "answered" | "missing" | "failed" | "general_working";
  points: { answer: string; citation: Citation }[]; general: string | null; error: string | null;
};
const pending = (turn: Turn) => turn.status === "working" || turn.status === "general_working";

export function LectureChat({ base, active, seek }: {
  base: string; active: boolean; seek: (seconds: number) => void;
}) {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [draft, setDraft] = useState("");
  const [error, setError] = useState("");
  const [sending, setSending] = useState(false);
  const [epoch, refresh] = useState(0);
  const lastRequest = useRef<{ question: string; request_id: string } | null>(null);
  const log = useRef<HTMLDivElement>(null);
  const url = base + "/chat";
  const busy = sending || turns.some(pending);

  useEffect(() => {
    if (!active || sending) return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    async function read() {
      try {
        const response = await apiFetch(url, { cache: "no-store", signal: controller.signal });
        if (!response.ok) throw new Error();
        const result: Turn[] = await response.json();
        if (controller.signal.aborted) return;
        setTurns(result); setLoaded(true);
        if (result.some(pending)) timer = setTimeout(read, 1000);
      } catch {
        if (!controller.signal.aborted) setError("Could not load this conversation. Check the API and reload chat.");
      }
    }
    void read();
    return () => { controller.abort(); clearTimeout(timer); };
  }, [active, url, sending, epoch]);

  useEffect(() => {
    if (active && log.current) log.current.scrollTop = log.current.scrollHeight;
  }, [active, turns.length, turns.at(-1)?.status]);

  async function send(path = "") {
    const question = draft.trim();
    if (busy || (!path && !question)) return;
    setSending(true); setError("");
    try {
      if (!path && lastRequest.current?.question !== question)
        lastRequest.current = { question, request_id: crypto.randomUUID() };
      const response = await apiFetch(url + path, { method: "POST", headers: { "Content-Type": "application/json" },
        body: path ? undefined : JSON.stringify(lastRequest.current) });
      const result = await response.json();
      if (!response.ok) throw new Error(typeof result.detail === "string" ? result.detail : "Could not send this request.");
      setTurns(old => old.some(t => t.id === result.id) ? old.map(t => t.id === result.id ? result : t) : [...old, result]);
      if (!path) { setDraft(""); lastRequest.current = null; }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Connection interrupted. Try sending again.");
    } finally { setSending(false); }
  }
  return <section className="panel lecture-chat" aria-label="Chat with the lecture">
    <div className="chat-heading"><MessageSquareText size={23} aria-hidden/><h2>Chat with the lecture</h2></div>
    {error && <p role="alert" className="notice">{error} <button type="button" onClick={() => {
      setError(""); refresh(n => n + 1);
    }}>Reload chat</button></p>}
    {!loaded && !error && <p role="status">Loading conversation…</p>}
    {loaded && !turns.length && <p>Ask about a passage, an edited note, or a slide. Answers link back to the supporting material.</p>}
    <div className="chat-log" ref={log} role="log" aria-label="Lecture conversation" aria-live="polite">
      {turns.map(turn => <article key={turn.id} className="chat-turn">
        <p className="chat-question">{turn.question}</p>
        {turn.status === "working" && <p role="status">Looking through this lecture…</p>}
        {turn.points.map(({ answer, citation }, index) => <div key={index} className="chat-point">
          <NoteText text={answer}/>
          <div className="chat-citation">
            {citation.seconds !== null
              ? <button type="button" onClick={() => seek(citation.seconds!)}>{citation.label} · {slideTime(citation.seconds)}</button>
              : citation.slide_id
                ? <a href={base + "/slides/frames/" + citation.slide_id + "/image"} target="_blank" rel="noreferrer">{citation.label} ↗</a>
                : <span>{citation.label}</span>}
            <blockquote>{citation.quote}</blockquote>
          </div>
        </div>)}
        {(turn.status === "missing" || turn.status === "general_working") &&
          <p>I couldn’t find an answer in this lecture’s material.</p>}
        {turn.error && <p className="notice" role="alert">{turn.error}</p>}
        {turn.status === "failed" && <button className="chat-link" disabled={busy}
          onClick={() => void send("/" + turn.id + "/retry")}>Retry answer</button>}
        {turn.status === "missing" && !turn.general && <button className="chat-link" disabled={busy}
          onClick={() => void send("/" + turn.id + "/general")}>Get a general explanation</button>}
        {turn.status === "general_working" && <p role="status">Preparing a general explanation…</p>}
        {turn.general && <aside className="chat-general"><h3>Not from this lecture</h3><NoteText text={turn.general}/></aside>}
      </article>)}
    </div>
    <form className="chat-compose" onSubmit={event => { event.preventDefault(); void send(); }}>
      <label htmlFor="chat-question">Your question</label>
      <textarea id="chat-question" maxLength={1500} rows={3} value={draft} disabled={sending}
        onChange={e => setDraft(e.target.value)} placeholder="What did the lecturer mean by…?"/>
      <Button type="submit" disabled={!loaded || busy || !draft.trim()}>Ask question</Button>
    </form>
  </section>;
}
