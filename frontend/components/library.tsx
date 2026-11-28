"use client";

import { LoadingState } from "./loading-state";

import { useEffect, useState } from "react";
import { AudioLines, FolderOpen, Star } from "lucide-react";
import { apiFetch, apiRoot } from "@/lib/api";
import { Button } from "@/components/ui/button";

type Recording = { id: string; title: string; subject: string; date: number; duration: number | null;
  type: string; status: string; tags: string[]; favourite: boolean };
type Results = { lectures: Recording[]; subjects: string[] };

async function request(path: string, init?: RequestInit) {
  const response = await apiFetch(apiRoot() + path, init);
  const result = await response.json();
  if (!response.ok) throw new Error(typeof result.detail === "string" ? result.detail : "Library request failed.");
  return result;
}

function RecordingCard({ item, refresh, subjects }: { item: Recording; refresh: () => void; subjects: string[] }) {
  const [editing, edit] = useState(false);
  const [subject, setSubject] = useState(item.subject);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function change(method: string, suffix = "", payload?: object) {
    setBusy(true); setError("");
    try {
      await request("/library/" + item.id + suffix, { method, headers: { "Content-Type": "application/json" },
        body: payload ? JSON.stringify(payload) : undefined });
      edit(false); refresh();
    } catch (e) { setError(e instanceof Error ? e.message : "Could not save changes."); }
    finally { setBusy(false); }
  }
  const seconds = Math.floor(item.duration || 0);
  return <article className="panel library-card">
    <div className="card-top"><span>{item.type}</span><button disabled={busy} aria-label={"Favourite " + item.title}
      aria-pressed={item.favourite} onClick={() => void change("PATCH", "", { favourite: !item.favourite })}>
      <Star size={20} fill={item.favourite ? "currentColor" : "none"}/></button></div>
    <h2><a href={"/lectures/" + item.id}>{item.title}</a></h2>
    <p className="folder-name"><FolderOpen size={16}/>{item.subject || "Unfiled"}</p>
    <dl><div><dt>Added</dt><dd>{new Date(item.date * 1000).toLocaleDateString()}</dd></div>
      <div><dt>Duration</dt><dd>{item.duration === null ? "Unavailable" : Math.floor(seconds / 60) + ":" + String(seconds % 60).padStart(2, "0")}</dd></div>
      <div><dt>Status</dt><dd>{item.status}</dd></div></dl>
    {!!item.tags.length && <ul aria-label="Tags">{item.tags.map(tag => <li key={tag}>{tag}</li>)}</ul>}
    <div className="card-tools"><button disabled={busy} onClick={() => { setSubject(item.subject); edit(!editing); }}>Move to folder</button>
      <button disabled={busy} onClick={() => void change("POST", "/tags")}>Suggest tags</button>
      <button disabled={busy} onClick={() => { if (window.confirm("Delete “" + item.title + "” and its notes and study material?"))
        void change("DELETE", "?confirm=true"); }}>Delete</button></div>
    {editing && <form onSubmit={e => { e.preventDefault(); void change("PATCH", "", { subject }); }}>
      <label>Folder name<input list={"folders-" + item.id} maxLength={80} value={subject} onChange={e => setSubject(e.target.value)}/></label>
      <datalist id={"folders-" + item.id}>{subjects.map(name => <option key={name}>{name}</option>)}</datalist>
      <Button type="submit" disabled={busy}>Save folder</Button></form>}
    {error && <p role="alert">{error}</p>}
  </article>;
}

export function Library() {
  const [data, setData] = useState<Results | null>(null);
  const [query, search] = useState("");
  const [subject, folder] = useState("");
  const [favourites, favourite] = useState(false);
  const [sort, order] = useState("newest");
  const [epoch, refresh] = useState(0);
  const [error, setError] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      try {
        const params = new URLSearchParams({ q: query, subject, favourites: String(favourites), sort });
        const result: Results = await request("/library?" + params, { signal: controller.signal });
        if (!controller.signal.aborted) {
          setData(result); setError("");
          if (subject && !result.subjects.includes(subject)) folder("");
        }
      } catch (e) { if (!controller.signal.aborted) setError(e instanceof Error ? e.message : "Could not open the library."); }
    }, 120);
    return () => { clearTimeout(timer); controller.abort(); };
  }, [query, subject, favourites, sort, epoch]);
  async function signOut() {
    try { await request("/auth/logout", { method: "POST" }); location.replace("/login"); }
    catch { setError("Could not sign out. Please retry."); }
  }
  return <>
    <header className="mast"><a href="/" className="brand"><span className="logo"><AudioLines/></span>LectureLens</a>
      <nav className="utility-links"><a href="/settings">Settings</a><a href="/usage">Usage</a><button onClick={signOut}>Sign out</button></nav></header>
    <div className="library-head"><h1>My library</h1><a className="new-recording" href="/new">New recording</a></div>
    <div className="library-filters"><label>Search recordings<input type="search" placeholder="Title, transcript or notes"
      value={query} onChange={e => search(e.target.value)}/></label>
      <label>Folder<select value={subject} onChange={e => folder(e.target.value)}><option value="">All folders</option>
        {data?.subjects.map(s => <option key={s}>{s}</option>)}</select></label>
      <label>Sort by<select value={sort} onChange={e => order(e.target.value)}><option value="newest">Newest</option>
        <option value="oldest">Oldest</option><option value="title">Title A–Z</option><option value="duration">Longest</option></select></label>
      <button aria-pressed={favourites} onClick={() => favourite(!favourites)}><Star size={17}/> Favourites</button>
    </div>
    {error && <p role="alert">{error} <button onClick={() => refresh(n => n + 1)}>Retry</button></p>}
    {!data && !error && <LoadingState label="Loading recordings…"/>}
    {data && !data.lectures.length && <p className="panel">{query || subject || favourites ? "No matching recordings." : "Your library is empty. Add your first recording to get started."}</p>}
    <div className="library-grid">{data?.lectures.map(item => <RecordingCard key={item.id} item={item}
      subjects={data.subjects} refresh={() => refresh(n => n + 1)}/>)}</div>
  </>;
}
