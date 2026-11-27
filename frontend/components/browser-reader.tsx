"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";

function phrases(text: string) {
  // Short utterances also work with browser voices that stop on long passages.
  const words = text.split(/\s+/u);
  const parts: string[] = [];
  let buffer = "";
  for (const word of words) {
    if (buffer && buffer.length + word.length > 160) { parts.push(buffer); buffer = ""; }
    if (word.length > 160) {
      const letters = Array.from(word);
      for (let i = 0; i < letters.length; i += 160) parts.push(letters.slice(i, i + 160).join(""));
    } else { buffer = buffer ? buffer + " " + word : word; }
  }
  if (buffer) parts.push(buffer);
  return parts;
}

type Status = "idle" | "playing" | "paused" | "ended";

export function BrowserReader({ text, speed, language }: { text: string; speed: number; language: string }) {
  const [voices, setVoices] = useState<SpeechSynthesisVoice[]>([]);
  const [voice, setVoice] = useState("");
  const [status, setStatus] = useState<Status>("idle");
  const [error, setError] = useState("");
  const [supported, setSupported] = useState(true);
  const current = useRef<SpeechSynthesisUtterance | null>(null);
  const piece = useRef(0);
  const phase = useRef<Status>("idle");
  const sequence = useRef(0);
  const config = useRef({ speed, voice });
  const parts = useRef(phrases(text));
  const change = (next: Status) => { phase.current = next; setStatus(next); };

  const stop = useCallback(() => {
    sequence.current++;
    if (current.current) {
      current.current = null;
      window.speechSynthesis.cancel();
      if (window.speechSynthesis.paused) window.speechSynthesis.resume();
    }
  }, []);

  const speak = useCallback(() => {
    const synth = window.speechSynthesis;
    stop();
    const token = sequence.current;
    setError("");
    change("playing");
    function next() {
      if (sequence.current !== token) return;
      const content = parts.current[piece.current];
      if (!content) { current.current = null; change("ended"); return; }
      const utterance = new SpeechSynthesisUtterance(content);
      current.current = utterance;
      utterance.rate = config.current.speed;
      utterance.voice = synth.getVoices().find(v => v.voiceURI === config.current.voice) || null;
      if (utterance.voice) utterance.lang = utterance.voice.lang;
      else if (language === "hi" || language === "hinglish") utterance.lang = "hi-IN";
      else if (language === "en") utterance.lang = "en";
      utterance.onend = () => { if (sequence.current === token) { piece.current++; next(); } };
      utterance.onerror = event => {
        if (sequence.current === token) {
          current.current = null; change("idle");
          setError(event.error === "not-allowed" ? "Press Play browser voice to start." : "Browser speech could not play. Try another voice.");
        }
      };
      synth.speak(utterance);
    }
    next();
  }, [language, stop]);

  useEffect(() => {
    if (!("speechSynthesis" in window) || !("SpeechSynthesisUtterance" in window)) { setSupported(false); return; }
    const synth = window.speechSynthesis;
    const update = () => setVoices(synth.getVoices());
    update(); synth.addEventListener("voiceschanged", update);
    speak();
    return () => { synth.removeEventListener("voiceschanged", update); stop(); };
  }, [speak, stop]);

  useEffect(() => {
    const previous = config.current;
    config.current = { speed, voice };
    if (previous.speed !== speed || previous.voice !== voice) {
      if (phase.current === "playing") speak();
      else if (phase.current === "paused") stop();
    }
  }, [speed, voice, speak, stop]);

  if (!supported) return <p role="alert">This browser has no speech synthesis. Use a browser with speech support or retry Gemini audio.</p>;
  return <div className="browser-reader">
    <label>Browser voice<select value={voice} onChange={e => setVoice(e.target.value)}>
      <option value="">System default</option>
      {voices.map(v => <option key={v.voiceURI} value={v.voiceURI}>{v.name} ({v.lang})</option>)}
    </select></label>
    <Button onClick={() => {
      if (status === "playing") { window.speechSynthesis.pause(); change("paused"); }
      else if (status === "paused" && current.current) { window.speechSynthesis.resume(); change("playing"); }
      else {
        if (status === "ended") piece.current = 0;
        if (window.speechSynthesis.paused) window.speechSynthesis.resume();
        speak();
      }
    }}>{status === "playing" ? "Pause browser voice" : status === "paused" ? "Resume browser voice" : "Play browser voice"}</Button>
    {error && <p role="status">{error}</p>}
    <p className="listen-hint">WAV downloads are available with Gemini audio.</p>
  </div>;
}
