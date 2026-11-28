"use client";

import { useEffect, useState } from "react";
import { AccountGate } from "@/components/account";
import { LoadingState } from "@/components/loading-state";
import { apiFetch, apiRoot } from "@/lib/api";

type Usage = { minutes_processed: number; api_calls: number; uploads_last_hour: number; uploads_per_hour: number };

function Metrics() {
  const [data, setData] = useState<Usage | null>(null);
  const [error, setError] = useState(false);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    setError(false);
    apiFetch(apiRoot() + "/usage", {signal: controller.signal}).then(async res => {
      if (!res.ok) throw new Error();
      const result: Usage = await res.json();
      if (!controller.signal.aborted) setData(result);
    }).catch(() => { if (!controller.signal.aborted) setError(true); });
    return () => controller.abort();
  }, [attempt]);
  if (error) return <p role="alert">Couldn’t load your usage. <button onClick={() => setAttempt(n => n + 1)}>Retry</button></p>;
  if (!data) return <LoadingState label="Loading your usage…"/>;
  return <><dl className="usage-grid">
    <div className="panel"><dt>Minutes processed</dt><dd>{data.minutes_processed.toLocaleString()}</dd></div>
    <div className="panel"><dt>Model API calls</dt><dd>{data.api_calls.toLocaleString()}</dd></div>
    <div className="panel"><dt>Upload attempts this hour</dt><dd>{data.uploads_last_hour} / {data.uploads_per_hour}</dd></div>
  </dl><p>Recordings count once even when duplicated. Model calls include generation and embedding requests.</p>
  {data.minutes_processed === 0 && <a className="new-recording" href="/new">Add a recording</a>}</>;
}

export default function UsagePage() {
  return <main className="shell settings-page"><nav><a href="/library">My library</a> / <a href="/settings">Settings</a></nav>
    <h1>Account usage</h1><AccountGate><Metrics/></AccountGate></main>;
}
