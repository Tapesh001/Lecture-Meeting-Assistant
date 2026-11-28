import { AccountGate } from "@/components/account";
import { AudioLines } from "lucide-react";
import { TranscriptDesk } from "@/components/transcript-desk";
import "./transcript.css";
import "./notes.css";
import "./slides.css";
import "./study.css";
import "./chat.css";
import "./listen.css";

export default async function LecturePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <>
    <header><div className="shell mast">
      <a className="brand" href="/"><span className="logo"><AudioLines/></span>LectureLens</a>
      <a href="/new">New recording ↗</a>
    </div></header>
    <main className="shell intake transcript-desk">
      <nav aria-label="Breadcrumb"><a href="/library">Library</a> / Recording</nav>
      <AccountGate><TranscriptDesk key={id} id={id}/></AccountGate>
    </main>
  </>;
}
