import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./globals.css";
import "./studio.css";
import "./library.css";
import "./polish.css";

export const metadata: Metadata = {
  title: "LectureLens | Recording studio",
  description: "Record lectures and meetings, review your take, and prepare the audio locally.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return <html lang="en" suppressHydrationWarning><head><script dangerouslySetInnerHTML={{__html: `try { document.documentElement.dataset.theme = localStorage.getItem("lecturelens-theme") || "system" } catch {}`}}/></head><body>{process.env.NEXT_PUBLIC_HOSTED_DEMO === "true" && <aside className="demo-banner">Free demo · Accounts and uploads can disappear when the server sleeps or restarts. Keep a copy of your recordings.</aside>}{children}</body></html>;
}
