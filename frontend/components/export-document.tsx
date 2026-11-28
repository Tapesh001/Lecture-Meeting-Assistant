import { NoteText } from "./note-text";

export const materials = { notes: "Notes", summary: "Summary", transcript: "Transcript", flashcards: "Flashcards" };
export type Material = keyof typeof materials;
export type DocumentData = { title: string; material: Material; language: string | null;
  blocks: { kind: "heading" | "caption" | "body" | "bullet" | "literal" | "formula"; text: string }[] };

export function ExportDocument({ doc }: { doc: DocumentData }) {
  return <article className="export-document" aria-label="Document preview" lang={doc.language || undefined}>
    <header><p>{materials[doc.material]}</p><h2>{doc.title}</h2></header>
    {doc.blocks.map(({ kind, text }, i) => {
      if (kind === "heading") return <h3 key={i}>{text}</h3>;
      if (kind === "caption" || kind === "literal") return <p className={kind} key={i}>{text}</p>;
      return <div className={kind} key={i}><NoteText text={kind === "formula" ? "$$\n" + text + "\n$$" : text}/></div>;
    })}
  </article>;
}
