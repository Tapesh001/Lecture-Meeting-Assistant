"use client";

import { useEffect, useState } from "react";
import { Download, Share2 } from "lucide-react";
import { Button } from "./ui/button";
import { ExportDocument, materials, type DocumentData, type Material } from "./export-document";
import { apiFetch } from "@/lib/api";
import "./export.css";

type Preview = { document: DocumentData; version: string; plain: string };
type Share = { token: string; version: string; material: Material; language: string | null };

async function request(url: string, method = "GET", body?: object, signal?: AbortSignal) {
  const response = await apiFetch(url, { method, signal, headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined });
  if (!response.ok) {
    const detail = (await response.json().catch(() => ({}))).detail;
    throw new Error(typeof detail === "string" ? detail : "Could not complete this request.");
  }
  return response;
}

export function ExportPanel({ base, language }: { base: string; language: string }) {
  const [material, select] = useState<Material>("notes");
  const [format, setFormat] = useState("pdf");
  const [preview, setPreview] = useState<Preview | null>(null);
  const [share, setShare] = useState<Share | null>(null);
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [manual, setManual] = useState("");
  const [epoch, reload] = useState(0);
  const target = material === "transcript" ? null : language || null;
  const url = base + "/export";
  useEffect(() => {
    const abort = new AbortController();
    setLoaded(false); setPreview(null); setShare(null); setError(""); setMessage(""); setManual("");
    async function read() {
      try {
        const link: Share | null = await (await request(url + "/share", "GET", undefined, abort.signal)).json();
        if (abort.signal.aborted) return;
        setShare(link); setLoaded(true);
        const result: Preview = await (await request(url + "/preview", "POST", { material, language: target }, abort.signal)).json();
        if (!abort.signal.aborted) setPreview(result);
      } catch (e) {
        if (!abort.signal.aborted) setError(e instanceof Error ? e.message : "Could not load this material.");
      }
    }
    void read();
    return () => abort.abort();
  }, [url, material, target, epoch]);

  const link = share ? location.origin + "/shared#" + share.token : "";
  const ready = !!preview?.document.blocks.length && preview.document.material === material && preview.document.language === target;
  async function act(action: "download" | "copy" | "publish" | "revoke" | "link") {
    setBusy(true); setError(""); setMessage(""); setManual("");
    const selection = { material, language: target, version: preview?.version };
    try {
      if (action === "copy" || action === "link") {
        const value = action === "link" ? link : preview!.plain;
        try { await navigator.clipboard.writeText(value); setMessage(action === "link" ? "Link copied." : "Plain text copied."); }
        catch { setManual(value); setMessage("Select the text below and copy it."); }
      } else if (action === "download") {
        const res = await request(url + "/download/" + format, "POST", selection);
        const href = URL.createObjectURL(await res.blob());
        const anchor = document.createElement("a");
        anchor.href = href;
        anchor.download = preview!.document.title.replace(/[<>:"/\\|?*\u0000-\u001f]/g, "-").slice(0, 90) + " - " + material + "." + format;
        document.body.append(anchor); anchor.click(); anchor.remove();
        window.setTimeout(() => URL.revokeObjectURL(href), 30000);
        setMessage("Download started.");
      } else if (action === "publish") {
        const res = await request(url + "/share", "POST", { ...selection, previous: share?.token ?? null });
        setShare(await res.json()); setMessage("Read-only link ready.");
      } else if (share) {
        await request(url + "/share", "DELETE", { token: share.token });
        setShare(null); setMessage("Share link turned off.");
      }
    } catch (e) { setError(e instanceof Error ? e.message : "Request failed."); }
    finally { setBusy(false); }
  }
  return <section className="panel export-panel" aria-label="Export and share">
    <h2><Download size={21}/>Export &amp; share</h2>
    <div className="export-controls">
      <label><span id="export-material-label">Material</span><select aria-labelledby="export-material-label" disabled={busy} value={material} onChange={e => select(e.target.value as Material)}>
        {(Object.keys(materials) as Material[]).map(key => <option key={key} value={key}>{materials[key]}</option>)}</select></label>
      <label><span id="export-format-label">File format</span><select aria-labelledby="export-format-label" disabled={busy} value={format} onChange={e => setFormat(e.target.value)}>
        <option value="pdf">PDF</option><option value="md">Markdown</option><option value="txt">Plain text</option></select></label>
      <Button disabled={!ready || busy} onClick={() => void act("download")}>Download file</Button>
      <button disabled={!ready || busy} onClick={() => void act("copy")}>Copy text</button>
    </div>
    {error && <p role="alert">{error} <button onClick={() => reload(n => n + 1)}>Reload preview</button></p>}
    {message && <p role="status">{message}</p>}
    {manual && <label>Copy manually<textarea readOnly value={manual} onFocus={e => e.currentTarget.select()}/></label>}
    {!preview && !error && <p role="status">Loading saved material…</p>}
    {preview && !ready && <p>There is no saved {materials[material].toLowerCase()} to export yet.</p>}
    {ready && preview && <div className="preview-frame" tabIndex={0} aria-label="Scrollable preview"><ExportDocument doc={preview.document}/></div>}
    <div className="share-controls"><h3><Share2 size={17}/>Read-only link</h3>
      <p>Anyone with the link can read the selected snapshot. Later edits stay private.</p>
      {share && <><label>Active link · {materials[share.material]}<input readOnly value={link} onFocus={e => e.currentTarget.select()}/></label>
        <button disabled={busy} onClick={() => void act("link")}>Copy link</button>
        <button disabled={busy} onClick={() => void act("revoke")}>Turn off link</button></>}
      {(!share || share.version !== preview?.version) && <Button disabled={!ready || busy || !loaded}
        onClick={() => void act("publish")}>{share ? "Replace active link with this snapshot" : "Create share link"}</Button>}
    </div>
  </section>;
}
