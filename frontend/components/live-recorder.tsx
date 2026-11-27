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
