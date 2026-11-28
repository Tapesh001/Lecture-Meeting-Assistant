"use client";

import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { apiFetch, apiRoot } from "@/lib/api";
import { LoadingState } from "./loading-state";
import { Button } from "@/components/ui/button";

function returnPath() {
  const dest = new URLSearchParams(location.search).get("next") || "/library";
  const url = new URL(dest, location.origin);
  return url.origin === location.origin && ["/new", "/usage", "/library", "/lectures/"].some(
    p => p.endsWith("/") ? url.pathname.startsWith(p) : url.pathname === p) ? url.pathname + url.search + url.hash : "/library";
}

export function AccountForm({ signup }: { signup: boolean }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [query, setQuery] = useState<string | null>(null);
  useEffect(() => setQuery(location.search), []);
  const title = signup ? "Create account" : "Sign in";
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    setBusy(true); setError("");
    try {
      const res = await apiFetch(apiRoot() + "/auth/" + (signup ? "signup" : "login"), {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: data.get("email"), password: data.get("password") }),
      });
      if (!res.ok) throw new Error((await res.json()).detail || "Please try again.");
      location.replace(returnPath());
    } catch (e) { setError(e instanceof Error ? e.message : "Could not connect."); }
    finally { setBusy(false); }
  }
  return <main className="shell account-page"><a className="brand" href="/">LectureLens</a>
    <form className="panel account-form" method="post" onSubmit={submit}><h1>{title}</h1>
      <label>Email<input type="email" name="email" required autoComplete="email" maxLength={254}/></label>
      <label>Password<input type="password" required name="password" minLength={signup ? 8 : undefined}
        autoComplete={signup ? "new-password" : "current-password"}/></label>
      {signup && <p>Use at least 8 characters, up to 72 UTF-8 bytes.</p>}
      {error && <p role="alert">{error}</p>}<Button type="submit" disabled={busy || query === null}>{busy ? "Please wait…" : title}</Button>
      {query !== null && <a href={(signup ? "/login" : "/signup") + query}>{signup ? "Already registered? Sign in" : "Create an account"}</a>}
    </form></main>;
}

export function AccountGate({ children }: { children: ReactNode }) {
  const [ready, setReady] = useState(false);
  const [error, setError] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    apiFetch(apiRoot() + "/auth/me", { signal: controller.signal }).then(res => {
      if (controller.signal.aborted) return;
      if (res.status === 401) {
        location.replace("/login?next=" + encodeURIComponent(location.pathname + location.search + location.hash));
      } else if (res.ok) setReady(true);
      else setError(true);
    }).catch(() => { if (!controller.signal.aborted) setError(true); });
    return () => controller.abort();
  }, []);
  if (error) return <p role="alert">Could not reach the account service. <button onClick={() => location.reload()}>Retry</button></p>;
  return ready ? children : <LoadingState label="Opening your workspace…"/>;
}
