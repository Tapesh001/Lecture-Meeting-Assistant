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
      <h1>Upload a recording</h1>
      <p className="intro">Add a lecture or meeting to prepare its audio on your computer.</p>
      <UploadForm />
    </main>
  </>;
}
