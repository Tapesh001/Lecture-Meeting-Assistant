"use client";

export default function ErrorPage({ reset }: { reset: () => void }) {
  return <main className="shell intake"><h1>Couldn’t open this page</h1>
    <p>Try loading it again or return to your library.</p>
    <button className="new-recording" onClick={reset}>Try again</button> <a href="/library">My library</a></main>;
}
