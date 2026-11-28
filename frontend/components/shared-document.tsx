"use client";

import { useEffect, useState } from "react";
import { ExportDocument, type DocumentData } from "./export-document";
import "./export.css";

export function SharedDocument() {
  const [doc, setDoc] = useState<DocumentData | null>(null);
  const [message, setMessage] = useState("Opening shared document…");
  useEffect(() => {
    let request: AbortController | undefined;
    let current = "";
    async function read() {
      request?.abort();
      const controller = new AbortController();
      request = controller;
      const token = location.hash.slice(1);
      if (token !== current) { setDoc(null); current = token; }
      if (!/^[A-Za-z0-9_-]{43}$/.test(token)) { setMessage("This share link is unavailable."); return; }
      try {
        const res = await fetch("/api/shared/read", { method: "POST", cache: "no-store", credentials: "omit",
          headers: { "Content-Type": "application/json" }, body: JSON.stringify({ token }), signal: controller.signal });
        if (!res.ok) throw new Error(res.status === 404 ? "This share link is unavailable." : "Could not load this shared document.");
        const data = await res.json();
        if (!controller.signal.aborted) { setDoc(data); setMessage(""); }
      } catch (e) {
        if (!controller.signal.aborted) { setDoc(null); setMessage(e instanceof Error ? e.message : "Could not open this link."); }
      }
    }
    void read();
    const refresh = () => { if (!document.hidden) void read(); };
    const timer = window.setInterval(refresh, 30000);
    window.addEventListener("hashchange", read); document.addEventListener("visibilitychange", refresh);
    return () => { request?.abort(); clearInterval(timer); window.removeEventListener("hashchange", read); document.removeEventListener("visibilitychange", refresh); };
  }, []);
  return doc ? <ExportDocument doc={doc}/> : <p role="status">{message}</p>;
}
