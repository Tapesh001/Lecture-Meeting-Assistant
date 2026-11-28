"use client";

import { apiFetch } from "@/lib/api";

import { memo, useEffect, useRef, useState, type RefObject } from "react";
import { NoteText } from "@/components/note-text";
import { SlideReading, type TimedSlide } from "@/components/slide-reading";
import { Clock3, NotebookPen, RotateCcw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useTranslation } from "./use-translation";

type Action = { task: string; owner: string; deadline: string };
type Section = { category: string; title: string; line: number; points: string[]; actions: Action[]; source_revision: number; slides?: TimedSlide[] };
type Book = { status: "idle" | "working" | "ready" | "failed"; revision: number; sections: Section[]; error: string | null; slides_working: boolean };
type Draft = { index: number; revision: number; title: string; points: string; actions: Action[] };
type Props = {
  base: string; language: string; active: boolean; ready: boolean; transcriptRevision: number;
  segments: { start_time: number }[]; seek: RefObject<((seconds: number) => void) | null>;
};
const names: Record<string, string> = {
  summary: "TL;DR", topic: "Detailed notes", concepts: "Key concepts", formulas: "Formulas",
  examples: "Examples", exam: "Teacher emphasis", agenda: "Agenda", discussion: "Discussion",
  decisions: "Decisions", actions: "Action items", questions: "Open questions",
};

function timestamp(time: number) {
  return [Math.floor(time / 60), Math.floor(time % 60)].map(n => String(n).padStart(2, "0")).join(":");
}

export const NotePanel = memo(function NotePanel({ base, language, active, ready, transcriptRevision, segments, seek }: Props) {
  const [book, setBook] = useState<Book | null>(null);
  const [draft, setDraft] = useState<Draft | null>(null);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const [epoch, reload] = useState(0);
  const generation = useRef(0);
  const endpoint = base + "/notes";

  useEffect(() => {
    if (!active) return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    async function read() {
      const turn = generation.current;
      try {
        const res = await apiFetch(endpoint, { cache: "no-store", signal: controller.signal });
        if (!res.ok) throw new Error("Could not load notes.");
        const result: Book = await res.json();
        if (controller.signal.aborted || turn !== generation.current) return;
        setBook(result); setError("");
        if (result.status === "working" || result.slides_working) timer = setTimeout(read, 1000);
      } catch {
        if (!controller.signal.aborted) setError("Could not load notes. Check the local API and reload.");
      }
    }
    void read();
    return () => { clearTimeout(timer); controller.abort(); };
  }, [active, endpoint, epoch]);

  async function write(method: "POST" | "PATCH", payload: object) {
    if (sending) return;
    generation.current++; setSending(true); setError("");
    try {
      const res = await apiFetch(endpoint, { method, headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload) });
      const result = await res.json();
      if (!res.ok) throw new Error(typeof result.detail === "string" ? result.detail : "Check the fields and try again.");
      setBook(result); setDraft(null);
      if (result.status === "working" || result.slides_working) reload(n => n + 1);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Connection interrupted.");
    } finally { setSending(false); }
  }
  const working = sending || book?.status === "working";
  const translationUrl = language && !draft && !working && book?.sections.length
    ? base + "/translation/notes?language=" + language + "&revision=" + book.revision : "";
  const display = useTranslation(translationUrl, book?.sections ?? null, active, () => reload(n => n + 1));
  const stale = book?.sections.some(s => s.source_revision !== transcriptRevision);
  function edit(section: Section, index: number) {
    setDraft({ index, title: section.title, points: section.points.join("\n"), revision: book!.revision,
      actions: section.actions.map(action => ({ ...action })) });
  }
  function save() {
    if (!draft) return;
    void write("PATCH", { revision: draft.revision, section: draft.index, title: draft.title.trim(),
      points: draft.points.split("\n").map(s => s.trim()).filter(Boolean), actions: draft.actions });
  }
  function reviseAction(index: number, key: keyof Action, value: string) {
    setDraft(old => old && { ...old, actions: old.actions.map((a, i) => i === index ? { ...a, [key]: value } : a) });
  }
  return <section className="panel notebook" aria-label="Smart notes">
    <div className="note-heading"><NotebookPen aria-hidden size={23}/><h2>Smart notes</h2></div>
    {error && <p role="alert" className="notice">{error} <button onClick={() => {
      if (!draft || window.confirm("Discard this unsaved edit and reload the notes?")) {
        setDraft(null); reload(n => n + 1);
      }
    }}>Reload notes</button></p>}
    {book?.error && <p role="alert" className="notice">{book.error}</p>}
    {book?.status === "working" && <p role="status">Generating notes… You can return to the transcript while you wait.</p>}
    {!book && !error && <p role="status">Loading notes…</p>}
    {book && !book.sections.length && book.status !== "working" && <>
      <p>{!ready ? "Generate the transcript first." : !segments.length ? "No speech was detected in this recording."
        : "Generate notes from your saved transcript. This uses your Gemini quota."}</p>
      <Button disabled={!ready || !segments.length || working}
        onClick={() => void write("POST", { revision: book.revision })}>Generate notes</Button>
    </>}
    {stale && <div className="notes-stale"><p>The transcript changed after these notes were written.</p>
      <button disabled={working || !!draft} onClick={() => {
        if (window.confirm("Replace all sections, including your edits, using the current transcript?"))
          void write("POST", { revision: book!.revision });
      }}>Refresh all notes</button></div>}
    {display.notice}
    {language && draft && <p role="status">Finish editing the original to see the translation.</p>}
    {display.translated && <p className="format-note">Select Original to edit these notes.</p>}
    {book && display.content?.map((section, index) => {
      const at = segments[section.line - 1]?.start_time;
      return <article className="note-section" key={index} data-category={section.category}>
        <div className="note-source"><span>{names[section.category]}</span>
          {at !== undefined && <button aria-label={"Seek to " + timestamp(at) + " for " + section.title}
            onClick={() => seek.current?.(at)}><Clock3 size={13}/>{timestamp(at)}</button>}</div>
        {draft?.index === index ? <form className="note-editor" onSubmit={e => { e.preventDefault(); save(); }}>
          <label>Heading<input required value={draft.title} onChange={e => setDraft({ ...draft, title: e.target.value })}/></label>
          {section.category !== "actions" ? <label>Points (one per line)
            <textarea rows={5} value={draft.points} onChange={e => setDraft({ ...draft, points: e.target.value })}/>
          </label> : <>
            {draft.actions.map((action, i) => <fieldset key={i}><legend>Action item {i + 1}</legend>
              {(["task", "owner", "deadline"] as const).map(key => <label key={key}>{key}
                <input required value={action[key]} onChange={e => reviseAction(i, key, e.target.value)}/></label>)}
              <button type="button" onClick={() => setDraft({ ...draft, actions: draft.actions.filter((_, j) => j !== i) })}>Remove action</button>
            </fieldset>)}
            <button type="button" onClick={() => setDraft({ ...draft, actions: [...draft.actions,
              { task: "", owner: "Unassigned", deadline: "Not specified" }] })}>Add action</button>
          </>}
          <div className="note-tools"><Button type="submit" disabled={working}>Save section</Button>
            <button type="button" disabled={working} onClick={() => setDraft(null)}>Cancel</button></div>
        </form> : <>
          <h3 lang={display.translated ? language : undefined}>{section.title}</h3>
          {!!section.points.length && <ul lang={display.translated ? language : undefined} className="note-points">{section.points.map((point, i) =>
            <li key={i}><NoteText text={point}/></li>)}</ul>}
          {section.actions.map((action, i) => <div className="note-action" key={i}>
            <strong>{action.task}</strong><dl><div><dt>Owner</dt><dd>{action.owner}</dd></div>
              <div><dt>Deadline</dt><dd>{action.deadline}</dd></div></dl></div>)}
          {!section.points.length && !section.actions.length && <p>Not mentioned in this recording.</p>}
          {section.slides?.map(slide => <aside key={slide.id} className="note-slide">
            <button onClick={() => seek.current?.(slide.seconds)}>Slide at {timestamp(slide.seconds)}</button>
            <h4>{slide.reading.title}</h4><SlideReading reading={slide.reading}/>
          </aside>)}
          {!language && <div className="note-tools"><button disabled={working || !!draft} onClick={() => edit(section, index)}>Edit section</button>
            <button disabled={working || !!draft} onClick={() => void write("POST", { revision: book.revision, section: index })}>
              <RotateCcw size={13}/> Regenerate section</button></div>}
        </>}
      </article>;
    })}
  </section>;
});
