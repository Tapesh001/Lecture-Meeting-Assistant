"use client";

import { apiFetch } from "@/lib/api";

import { useEffect, useState } from "react";
import { BookOpenCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useTranslation } from "./use-translation";
import { ExamQuestions, Flashcards, MindMap, Quiz, type Card, type Outline, type Paper, type Question, type Rating } from "./study-practice";

const labels = { quiz: "Quiz", flashcards: "Flashcards", exam: "Exam questions", map: "Mind map" };
type Tool = keyof typeof labels;
type Book = { status: string; error: string | null; source_revision: number; ratings: Record<number, Rating>;
  material: { questions: Question[] } | { cards: Card[] } | { questions: Paper } | Outline | null };
type Props = { base: string; language: string; active: boolean; ready: boolean; hasSpeech: boolean; revision: number;
  onReview: (seconds: number) => void };

export function StudyPanel(props: Props) {
  const [tool, choose] = useState<Tool>("quiz");
  const [count, setCount] = useState("5");
  const [difficulty, setDifficulty] = useState("easy");
  const query = tool === "quiz" ? "?count=" + count + "&difficulty=" + difficulty : "";
  return <section className="panel study-panel" aria-label="Study tools">
    <div className="study-heading"><BookOpenCheck size={23} aria-hidden/><h2>Study tools</h2></div>
    <div className="study-nav" role="group" aria-label="Study activities">
      {(Object.keys(labels) as Tool[]).map(id => <button key={id} aria-pressed={id === tool}
        onClick={() => choose(id)}>{labels[id]}</button>)}
    </div>
    {tool === "quiz" && <div className="study-settings">
      <label>Questions<select value={count} onChange={e => setCount(e.target.value)}>
        {["5", "10", "20"].map(n => <option key={n}>{n}</option>)}</select></label>
      <label>Difficulty<select value={difficulty} onChange={e => setDifficulty(e.target.value)}>
        <option value="easy">Easy</option><option value="medium">Medium</option><option value="hard">Hard</option>
      </select></label></div>}
    <Activity key={props.base + tool + query} {...props} tool={tool} url={props.base + "/study/" + tool + query}/>
  </section>;
}

function Activity({ tool, url, active, language, ready, hasSpeech, revision, onReview }: Props & { tool: Tool; url: string }) {
  const [book, setBook] = useState<Book | null>(null);
  const [epoch, refresh] = useState(0);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => {
    if (!active || saving) return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    async function read() {
      try {
        const response = await apiFetch(url, { cache: "no-store", signal: controller.signal });
        if (!response.ok) throw new Error("Could not load this study activity.");
        const result: Book = await response.json();
        if (controller.signal.aborted) return;
        setBook(result);
        if (result.status === "working") timer = setTimeout(read, 1000);
      } catch (err) {
        if (!controller.signal.aborted) setError(err instanceof Error ? err.message : "Could not load this activity.");
      }
    }
    void read();
    return () => { controller.abort(); clearTimeout(timer); };
  }, [active, saving, url, epoch]);

  async function write(method: "POST" | "PATCH", payload?: object) {
    if (saving) return;
    setSaving(true); setError("");
    try {
      const response = await apiFetch(url, { method, headers: { "Content-Type": "application/json" },
        body: payload ? JSON.stringify(payload) : undefined });
      const result = await response.json();
      if (!response.ok) throw new Error(typeof result.detail === "string" ? result.detail : "Could not save this change.");
      setBook(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Connection interrupted.");
    } finally { setSaving(false); }
  }
  const busy = saving || book?.status === "working";
  const translationUrl = language && book?.material && book.status !== "working" && (tool === "quiz" || tool === "flashcards")
    ? url.replace("/study/", "/translation/") + (url.includes("?") ? "&" : "?") + "language=" + language + "&revision=" + book.source_revision : "";
  const display = useTranslation(translationUrl, book?.material ?? null, active, () => refresh(n => n + 1));
  const material = display.content;
  const stale = book?.material && book.source_revision !== revision;
  return <div className="study-activity">
    {error && <p role="alert" className="notice">{error} <button onClick={() => { setError(""); refresh(n => n + 1); }}>Reload activity</button></p>}
    {book?.error && <p role="alert" className="notice">{book.error}</p>}
    {!book && !error && <p role="status">Loading activity…</p>}
    {book?.status === "working" && <p role="status">Preparing {labels[tool].toLowerCase()}…</p>}
    {book && book.status !== "working" && (!material || stale) && <>
      <p>{!ready ? "Generate the transcript first." : !hasSpeech ? "No speech was detected in this recording."
        : stale ? "The transcript has changed since this activity was generated."
        : "Generate this activity from the saved transcript using your Gemini quota."}</p>
      <Button disabled={!ready || !hasSpeech || busy} onClick={() => void write("POST")}>
        {stale ? "Update" : "Generate"} {labels[tool].toLowerCase()}</Button>
    </>}
    {display.notice}
    {material && book && <div key={book.source_revision} lang={display.translated ? language : undefined}>
      {tool === "quiz" && "questions" in material && <Quiz questions={material.questions as Question[]} onReview={onReview}/>}
      {"cards" in material && <Flashcards cards={material.cards} ratings={book.ratings} busy={busy}
        onRate={(card, rating) => void write("PATCH", { card, rating, source_revision: book.source_revision })}/>}
      {tool === "exam" && "questions" in material && <ExamQuestions questions={material.questions as Paper}/>}
      {"topics" in material && <MindMap outline={material}/>}
    </div>}
  </div>;
}
