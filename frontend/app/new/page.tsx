import { AudioLines, Laptop } from "lucide-react";
import { UploadForm } from "@/components/upload-form";

export default function NewRecording() {
  return <>
    <header><div className="shell mast">
      <a className="brand" href="/" aria-label="LectureLens home"><span className="logo"><AudioLines /></span>LectureLens</a>
      <span className="local"><Laptop size={17} />Local workspace</span>
    </div></header>
    <main className="shell intake">
      <nav aria-label="Breadcrumb"><a href="/">Workspace</a> / New recording</nav>
      <h1>New recording</h1>
      <p className="intro">Capture live audio or upload a lecture or meeting from your computer.</p>
      <UploadForm />
    </main>
  </>;
}
