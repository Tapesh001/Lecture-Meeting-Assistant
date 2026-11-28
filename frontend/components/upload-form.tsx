"use client";

import { apiFetch, apiRoot } from "@/lib/api";

import { useEffect, useRef, useState } from "react";
import { Activity, FileAudio, Link2, Mic, Upload } from "lucide-react";
import { LiveRecorder } from "@/components/live-recorder";
import { Button } from "@/components/ui/button";

type Options = { extensions: string[]; max_bytes: number };
type Receipt = { lecture_id: string; job_id: string; reused: boolean };
const sources = {
  upload: { label: "Upload file", icon: Upload },
  record: { label: "Record live", icon: Mic },
  youtube: { label: "YouTube", icon: Link2 },
};
type Source = keyof typeof sources;
type Job = {
  status: "queued" | "processing" | "done" | "failed";
  step: string; percent: number; error: string | null;
  duration_seconds: number | null; chunk_count: number;
  lecture_id?: string;
  youtube?: { url: string; label: string | null } | null;
};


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
  const api = apiRoot();
  const [source, setSource] = useState<Source>("upload");
  const [url, setUrl] = useState("");
  const isLink = source === "youtube";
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
  const [lectureId, setLectureId] = useState("");
  const [jobId, setJobId] = useState("");
  const [job, setJob] = useState<Job | null>(null);
  const [reused, setReused] = useState(false);
  const [pollError, setPollError] = useState("");
  const input = useRef<HTMLInputElement>(null);
  const transfer = useRef<XMLHttpRequest | null>(null);
  const busy = sending || Boolean(jobId && (!job || job.status === "processing" || job.status === "queued"));

  useEffect(() => {
    if (window.location.hash === "#record") setSource("record");
    if (window.location.hash === "#youtube") setSource("youtube");
    setLectureId(new URLSearchParams(window.location.search).get("lecture") || "");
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
    apiFetch(api + "/uploads/options", { signal: controller.signal })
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
        const res = await apiFetch(api + "/jobs/" + encodeURIComponent(jobId), {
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
        if (data.youtube) {
          setSource("youtube");
          setUrl(data.youtube.url);
        }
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
    setLectureId("");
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

  function changeSource(mode: Source) {
    if (source === mode) return;
    setSource(mode); clearProgress(); setError("");
    const next = mode === "record" ? take : null;
    setFile(next); setTitle(next?.name.replace(/\.[^.]+$/, "") || "");
  }

  function submit() {
    if (busy || capturing || (isLink ? !url.trim() : !file)) return;
    clearProgress();
    setError("");
    setSending(true);
    const xhr = new XMLHttpRequest();
    transfer.current = xhr;
    xhr.withCredentials = true;
    xhr.open("POST", isLink ? api + "/youtube" : api + "/uploads?" + new URLSearchParams({ kind, language }));
    xhr.setRequestHeader("Content-Type", isLink ? "application/json" : "application/octet-stream");
    if (!isLink && file) {
      xhr.setRequestHeader("X-File-Name", encodeURIComponent(file.name));
      xhr.setRequestHeader("X-Title", encodeURIComponent(title.trim()));
    }
    xhr.responseType = "json";
    xhr.upload.onprogress = event => {
      if (event.lengthComputable) setSent(Math.round(100 * event.loaded / event.total));
    };
    xhr.onload = () => {
      if (xhr.status !== 202) {
        const detail = xhr.response?.detail;
        setError(typeof detail === "string" ? detail : "Check the source details and try again.");
        return;
      }
      const receipt: Receipt = xhr.response;
      setSent(100);
      setReused(receipt.reused);
      setLectureId(receipt.lecture_id);
      setJobId(receipt.job_id);
      window.history.replaceState(null, "", "?" + new URLSearchParams({ job: receipt.job_id, lecture: receipt.lecture_id }) + (isLink ? "#youtube" : ""));
    };
    xhr.onerror = () => setError("Connection interrupted. Check the local API and try again.");
    xhr.onloadend = () => { transfer.current = null; setSending(false); };
    xhr.send(isLink ? JSON.stringify({ url: url.trim(), title: title.trim(), kind, language }) : file);
  }

  return <div className="panels intake-panels">
    <form className="panel upload-fields" onSubmit={event => { event.preventDefault(); submit(); }}>
      <h2>Recording details</h2>
      <div className="source-picker" role="group" aria-label="Recording source">
        {(Object.keys(sources) as Source[]).map(mode => {
          const Icon = sources[mode].icon;
          return <button type="button" key={mode}
          aria-pressed={source === mode} disabled={busy || capturing}
          onClick={() => changeSource(mode)}><Icon size={16}/>{sources[mode].label}</button>;
        })}
      </div>
      {isLink ? <>
        <label>Public YouTube link<input type="text" inputMode="url" required maxLength={2048}
          value={url} disabled={busy} onChange={e => setUrl(e.target.value)}
          placeholder="https://www.youtube.com/watch?v=…" aria-describedby="link-help"/></label>
        <p id="link-help" className="format-note">Add a public, embeddable video to your library. Import works without an AI key. AI transcription needs a configured Gemini model.</p>
      </> : source === "record" ? <>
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
      <Button type="submit" disabled={busy || capturing || (isLink ? !url.trim() : !file || !options)}>
        {isLink ? <><Link2 size={16}/>Add YouTube video</> : <><Upload size={16}/>Upload recording</>}
      </Button>
    </form>
    <section className="panel pipeline-card" aria-labelledby="progress-heading">
      <div className="panel-heading"><span className="tile mint"><Activity size={22}/></span>
        <h2 id="progress-heading">Processing status</h2>
        {job && <span className={`status job-badge ${job.status === "done" ? "online" : job.status === "failed" ? "offline" : ""}`}>{job.status}</span>}
      </div>
      <p className="job-state" role="status">{sending ? (isLink ? "Submitting link" : sent === 100 ? "Validating recording" : "Uploading recording")
        : job?.step || (jobId ? "Checking job" : isLink ? "Waiting for a video link" : "Waiting for a recording")}</p>
      {!isLink && <Meter label="File transfer" value={jobId ? 100 : sent}/>}
      <Meter label={isLink ? "Link processing" : "Media processing"} value={job?.percent || 0}/>
      {pollError && <p role="status" className="notice">{pollError}</p>}
      {job?.error && <p role="alert" className="notice">{job.error}</p>}
      {isLink && (job?.status === "failed" || error) && <Button onClick={() => changeSource("upload")}>Upload my own recording</Button>}
      {reused && <p className="format-note">{isLink ? "Using the existing video job." : "Using the existing media job for this recording."}</p>}
      {job?.status === "done" && job.youtube && <div className="linked-video"><strong>{job.youtube.label}</strong>
        <a href={job.youtube.url} target="_blank" rel="noreferrer">Open source on YouTube</a></div>}
      {job?.status === "done" && !job.youtube && <dl className="metrics">
        <div><dt>Duration</dt><dd>{Number(job.duration_seconds?.toFixed(2))} s</dd></div>
        <div><dt>Audio chunks</dt><dd>{job.chunk_count}</dd></div>
        <div><dt>Sample rate</dt><dd>16 kHz</dd></div><div><dt>Channels</dt><dd>Mono</dd></div>
      </dl>}
      {job?.status === "done" && (lectureId || job.lecture_id) && <a className="new-recording"
        href={"/lectures/" + encodeURIComponent(lectureId || job.lecture_id!)}>Open transcript →</a>}
    </section>
  </div>;
}
