"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Activity, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";

type Status = "checking" | "online" | "offline";
const labels = { checking: "Checking", online: "Connected", offline: "Offline" };

export function HealthCard() {
  const [status, setStatus] = useState<Status>("checking");
  const [checkedAt, setCheckedAt] = useState("Pending");
  const current = useRef<AbortController | null>(null);

  const check = useCallback(async () => {
    current.current?.abort();
    const controller = new AbortController();
    current.current = controller;
    setStatus("checking");
    const timer = window.setTimeout(() => controller.abort(), process.env.NEXT_PUBLIC_HOSTED_DEMO === "true" ? 75000 : 5000);
    try {
      const res = await fetch("/health", { cache: "no-store", signal: controller.signal });
      if (!res.ok) throw new Error("Health request failed");
      const body = await res.json();
      if (body.status !== "ok" || body.service !== "LectureLens") throw new Error("Unexpected service");
      if (current.current === controller) setStatus("online");
    } catch {
      if (current.current === controller) setStatus("offline");
    } finally {
      window.clearTimeout(timer);
      if (current.current === controller) setCheckedAt(new Date().toLocaleTimeString());
    }
  }, []);

  useEffect(() => {
    void check();
    return () => {
      current.current?.abort();
      current.current = null;
    };
  }, [check]);

  return (
    <section className="panel" aria-labelledby="health-title">
      <div className="panel-heading">
        <span className="tile"><Activity size={22} /></span>
        <h2 id="health-title">Backend connection</h2>
      </div>
      <div className="service-line">
        <strong>LectureLens API</strong>
        <span role="status" className={`status ${status}`}><i />{labels[status]}</span>
      </div>
      <dl className="metrics">
        <div><dt>Endpoint</dt><dd><code>GET /health</code></dd></div>
        <div><dt>Last checked</dt><dd>{checkedAt}</dd></div>
      </dl>
      {status === "offline" && <p role="alert">{process.env.NEXT_PUBLIC_HOSTED_DEMO === "true" ? "The free service may be waking up. Check again in a minute." : "Start FastAPI on port 8000, then check again."}</p>}
      <Button disabled={status === "checking"} onClick={check}><RefreshCw size={16} />Check connection</Button>
    </section>
  );
}
