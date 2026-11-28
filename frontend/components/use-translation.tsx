"use client";

import { apiFetch } from "@/lib/api";

import { useEffect, useMemo, useState } from "react";

// Only translations matching both the selection and the visible source may appear.
export function useTranslation<T>(url: string, source: T | null, active: boolean, reloadSource: () => void) {
  const snapshot = useMemo(() => JSON.stringify(source), [source]);
  const [attempt, retry] = useState(0);
  const [reply, setReply] = useState<{ url: string; snapshot: string; attempt: number; data?: T; error?: string } | null>(null);
  useEffect(() => {
    if (!active || !url) return;
    const controller = new AbortController();
    async function read() {
      try {
        const response = await apiFetch(url, { method: "POST", signal: controller.signal });
        const result = await response.json();
        if (!response.ok) throw new Error(typeof result.detail === "string" ? result.detail : "Translation failed.");
        if (!controller.signal.aborted) setReply({ url, snapshot, attempt, data: result });
      } catch (error) {
        if (!controller.signal.aborted) setReply({ url, snapshot, attempt,
          error: error instanceof Error ? error.message : "Could not reach the translation service." });
      }
    }
    void read();
    return () => controller.abort();
  }, [url, snapshot, attempt, active]);

  const selected = url && reply?.url === url && reply.snapshot === snapshot && reply.attempt === attempt ? reply : null;
  const notice = !url || !active ? null : selected?.error
    ? <p role="alert" className="notice">{selected.error} Showing the original. <button onClick={() => {
        reloadSource(); retry(n => n + 1);
      }}>Retry translation</button></p>
    : !selected ? <p role="status">Translating… Showing the original while you wait.</p> : null;
  return { content: selected?.data ?? source, translated: !!selected?.data, notice };
}
