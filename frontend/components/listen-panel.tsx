"use client";

import { apiFetch } from "@/lib/api";

import { useEffect, useRef, useState } from "react";
import { Headphones } from "lucide-react";
import { Button } from "@/components/ui/button";
import { BrowserReader } from "./browser-reader";

type Reading = { index: number; title: string; category: string; version: string; text: string };
type Catalog = { sections: Reading[]; voices: string[]; language: string };

function Player({ base, section, voice, speed, language, reload }: {
  base: string; section: Reading; voice: string; speed: number; language: string; reload: () => void;
}) {
  const [mode, setMode] = useState<"idle" | "working" | "audio" | "browser" | "stale">("idle");
  const [message, setMessage] = useState("");
  const [src, setSrc] = useState("");
  const media = useRef<HTMLAudioElement>(null);
  const request = useRef<AbortController | null>(null);
  const objectUrl = useRef("");
  useEffect(() => () => {
    request.current?.abort();
    if (objectUrl.current) URL.revokeObjectURL(objectUrl.current);
  }, []);
  useEffect(() => {
    if (media.current) media.current.playbackRate = speed;
  }, [speed, src]);

  async function prepare() {
    if (mode === "working") return;
    const controller = new AbortController();
    request.current = controller;
    setMode("working"); setMessage("");
    try {
      const response = await apiFetch(base + "/listen/audio", { method: "POST", signal: controller.signal,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ section: section.index, version: section.version, voice }) });
      if (!response.ok) {
        const result = await response.json().catch(() => ({}));
        if (controller.signal.aborted) return;
        if (response.status === 409 || response.status === 404) {
          setMode("stale"); setMessage("The saved notes changed. Reload the sections before playing."); return;
        }
        throw new Error(typeof result.detail === "string" ? result.detail : "Gemini audio is unavailable.");
      }
      const audio = await response.blob();
      if (controller.signal.aborted) return;
      if (objectUrl.current) URL.revokeObjectURL(objectUrl.current);
      objectUrl.current = URL.createObjectURL(audio);
      setSrc(objectUrl.current); setMode("audio");
    } catch (err) {
      if (!controller.signal.aborted) {
        setMessage(err instanceof Error ? err.message : "Gemini audio is unavailable.");
        setMode("browser");
      }
    }
  }
  return <>
    {mode === "working" && <p role="status">Preparing audio…</p>}
    {message && <p role="status" className="listen-hint">{message}</p>}
    {mode === "stale" && <Button onClick={reload}>Reload sections</Button>}
    {mode === "idle" && <Button onClick={() => void prepare()}>Listen to section</Button>}
    {mode === "audio" && <div className="listen-result">
      <audio ref={media} aria-label="Section narration" controls src={src} onLoadedMetadata={e => {
        e.currentTarget.playbackRate = speed;
        void e.currentTarget.play().catch(() => { /* Native controls allow a user-initiated start. */ });
      }} onError={() => { setMessage("This browser could not play the prepared audio."); setMode("browser"); }}/>
      <a download={"lecture-section-" + (section.index + 1) + "-" + voice + ".wav"} href={src}>Download WAV</a>
    </div>}
    {mode === "browser" && <><h3>Browser narration</h3><BrowserReader text={section.text} speed={speed} language={language}/>
      <button className="listen-link" onClick={() => void prepare()}>Retry Gemini audio</button></>}
  </>;
}

export function ListenPanel({ base }: { base: string }) {
  const [data, setData] = useState<Catalog | null>(null);
  const [index, select] = useState(0);
  const [voice, setVoice] = useState("Kore");
  const [speed, setSpeed] = useState(1);
  const [error, setError] = useState("");
  const [epoch, refresh] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    setError(""); setData(null);
    async function read() {
      try {
        const response = await apiFetch(base + "/listen", { signal: controller.signal, cache: "no-store" });
        if (!response.ok) throw new Error();
        const result: Catalog = await response.json();
        if (controller.signal.aborted) return;
        const first = result.sections.find(s => s.category === "summary") || result.sections[0];
        select(first?.index ?? 0); setData(result);
      } catch {
        if (!controller.signal.aborted) setError("Could not load the saved notes.");
      }
    }
    void read();
    return () => controller.abort();
  }, [base, epoch]);
  const section = data?.sections.find(s => s.index === index);
  return <section className="panel listen-panel" aria-label="Listen mode">
    <div className="listen-heading"><Headphones size={22} aria-hidden/><h2>Listen mode</h2></div>
    {error && <p role="alert">{error} <button className="listen-link" onClick={() => refresh(n => n + 1)}>Reload sections</button></p>}
    {!error && !data && <p role="status">Loading sections…</p>}
    {data && !section && <p>Generate notes or add text to a notes section to listen.</p>}
    {data && section && <>
      <label>Notes section<select value={index} onChange={e => select(Number(e.target.value))}>
        {data.sections.map(s => <option key={s.index} value={s.index}>{s.title}</option>)}
      </select></label>
      <div className="listen-settings">
        <label>Gemini voice<select value={voice} onChange={e => setVoice(e.target.value)}>
          {data.voices.map(v => <option key={v}>{v}</option>)}</select></label>
        <label>Playback speed<select value={speed} onChange={e => setSpeed(Number(e.target.value))}>
          {[0.75, 1, 1.25, 1.5, 1.75, 2].map(rate => <option value={rate} key={rate}>{rate}×</option>)}
        </select></label>
      </div>
      <Player key={section.index + "-" + section.version + voice} base={base} section={section} voice={voice} speed={speed}
        language={data.language} reload={() => refresh(n => n + 1)}/>
      <details><summary>Read along</summary><p className="listen-script">{section.text}</p></details>
    </>}
  </section>;
}
