import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./globals.css";
import "./studio.css";
import "./library.css";

export const metadata: Metadata = {
  title: "LectureLens | Local workspace",
  description: "Record lectures and meetings, review your take, and prepare the audio locally.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return <html lang="en"><body>{children}</body></html>;
}
