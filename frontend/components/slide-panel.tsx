"use client";

import { apiFetch } from "@/lib/api";

import { useEffect, useRef, useState, type RefObject } from "react";
import { Button } from "@/components/ui/button";
import { type Reading, SlideReading, slideTime } from "@/components/slide-reading";

type Frame = { id: string; number: number; seconds: number | null; reading: Reading | null };
type Source = { id: string; kind: string; name: string; status: string; error: string | null; frames: Frame[] };
type Gallery = { video: boolean; duration: number | null; sources: Source[] };
type Props = { base: string; active: boolean; current: number; seek: RefObject<((seconds: number) => void) | null> };

function Timing({ frame, current, duration, busy, save }: {
  frame: Frame; current: number; duration: number | null; busy: boolean; save: (seconds: number | null) => void;
}) {
  const [value, setValue] = useState(frame.seconds?.toString() ?? "");
  useEffect(() => setValue(frame.seconds?.toString() ?? ""), [frame.seconds]);
  return <form className="slide-timing" onSubmit={e => { e.preventDefault(); save(value === "" ? null : Number(value)); }}>
    <label>Recording time (seconds)<input type="number" min="0" max={duration ?? undefined} step="any"
      placeholder="Unlinked" value={value} onChange={e => setValue(e.target.value)}/></label>
    <div><button type="button" disabled={busy} onClick={() => setValue(String(Math.round(current * 100) / 100))}>
      Use player time</button><button type="submit" disabled={busy}>Save time</button></div>
  </form>;
}

export function SlidePanel({ base, active, current, seek }: Props) {
  const url = base + "/slides";
  const [gallery, setGallery] = useState<Gallery | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [epoch, refresh] = useState(0);
  const files = useRef<HTMLInputElement>(null);
  useEffect(() => {
    if (!active) return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    async function read() {
      try {
        const response = await apiFetch(url, { cache: "no-store", signal: controller.signal });
        if (!response.ok) throw new Error();
        const next: Gallery = await response.json();
        if (controller.signal.aborted) return;
        setGallery(next);
        if (next.sources.some(s => s.status === "working")) timer = setTimeout(read, 1200);
      } catch {
        if (!controller.signal.aborted) setError("Could not load the slide gallery.");
      }
    }
    void read();
    return () => { controller.abort(); clearTimeout(timer); };
  }, [active, url, epoch]);

  async function submit(requests: { path: string; init: RequestInit }[]) {
    if (busy || !requests.length) return;
    setBusy(true); setError("");
    try {
      for (const item of requests) {
        const response = await apiFetch(url + item.path, item.init);
        if (!response.ok) {
          const data = await response.json();
          throw new Error(typeof data.detail === "string" ? data.detail : "Check the file or timestamp and retry.");
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not reach the local API.");
    } finally { setBusy(false); refresh(n => n + 1); }
  }
  return <section className="panel slide-panel" aria-label="Slides gallery">
    <h2>Slides</h2>
    <p>Extract visuals from a local video or add a slide deck. Gemini reads the selected frames and pages.</p>
    <div className="slide-tools">
      {gallery?.video && !gallery.sources.some(s => s.kind === "video") &&
        <Button disabled={busy} onClick={() => void submit([{ path: "/video", init: { method: "POST" } }])}>Extract video slides</Button>}
      <Button disabled={busy} onClick={() => files.current?.click()}>Upload images or PDF</Button>
      <input ref={files} aria-label="Slide files" type="file" accept=".pdf,.jpg,.jpeg,.png,.webp" multiple hidden
        onChange={e => {
          const chosen = Array.from(e.currentTarget.files || []);
          e.currentTarget.value = "";
          void submit(chosen.map(file => ({ path: "/upload", init: { method: "POST", body: file,
            headers: { "Content-Type": "application/octet-stream", "X-File-Name": encodeURIComponent(file.name) } } })));
        }}/>
    </div>
    {error && <p className="notice" role="alert">{error} <button onClick={() => { setError(""); refresh(n => n + 1); }}>Reload gallery</button></p>}
    {busy && <p role="status">Saving…</p>}
    {gallery?.sources.map(source => <section className="slide-source" key={source.id}>
      <h3>{source.name}</h3>
      {source.status === "working" && <p role="status">{source.frames.length ?
        "Reading slides · " + source.frames.filter(f => f.reading).length + " of " + source.frames.length : "Preparing slide previews…"}</p>}
      {source.error && <p className="notice" role="alert">{source.error} <button disabled={busy}
        onClick={() => void submit([{ path: "/sources/" + source.id + "/retry", init: { method: "POST" } }])}>Retry analysis</button></p>}
      <div className="slide-grid">{source.frames.map(frame => {
        const preview = url + "/frames/" + frame.id + "/image";
        return <article className="slide-card" key={frame.id}>
          <a href={preview} target="_blank" rel="noreferrer" aria-label={"Open full slide " + frame.number}>
            <img loading="lazy" src={preview} alt={frame.reading?.title || "Slide " + frame.number}/></a>
          <div className="slide-caption"><span>{source.kind === "video" ? "Frame " : "Page "}{frame.number}</span>
            {frame.seconds !== null && <button onClick={() => seek.current?.(frame.seconds!)}>Jump to {slideTime(frame.seconds)}</button>}</div>
          {frame.reading && <><h4>{frame.reading.title}</h4><SlideReading reading={frame.reading}/></>}
          {source.kind === "deck" && <Timing frame={frame} current={current} duration={gallery.duration} busy={busy}
            save={seconds => void submit([{ path: "/frames/" + frame.id, init: { method: "PATCH",
              headers: { "Content-Type": "application/json" }, body: JSON.stringify({ seconds }) } }])}/>}
        </article>;
      })}</div>
    </section>)}
  </section>;
}
