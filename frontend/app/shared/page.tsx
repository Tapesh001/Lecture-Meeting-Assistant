import type { Metadata } from "next";
import { SharedDocument } from "@/components/shared-document";

export const metadata: Metadata = { title: "Shared document | LectureLens", robots: { index: false, follow: false }, referrer: "no-referrer" };

export default function SharedPage() {
  return <main className="shared-page"><a className="brand" href="/">LectureLens</a><SharedDocument/></main>;
}
