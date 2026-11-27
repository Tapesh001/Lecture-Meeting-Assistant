import { NoteText } from "@/components/note-text";

export type Reading = { title: string; text: string; bullets: string[]; visual: string; formulas: string[] };
export type TimedSlide = { id: string; seconds: number; reading: Reading };

export function slideTime(seconds: number) {
  return [Math.floor(seconds / 60), Math.floor(seconds % 60)].map(n => String(n).padStart(2, "0")).join(":");
}

export function SlideReading({ reading }: { reading: Reading }) {
  return <div className="slide-reading">
    {reading.text && <p>{reading.text}</p>}
    {!!reading.bullets.length && <ul>{reading.bullets.map((bullet, i) => <li key={i}>{bullet}</li>)}</ul>}
    {reading.visual && <p><strong>Diagram, chart or code</strong><br/>{reading.visual}</p>}
    {reading.formulas.map((formula, i) => <NoteText key={i} text={"$$\n" + formula + "\n$$"}/>)}
    {!reading.title && !reading.text && !reading.bullets.length && !reading.visual && !reading.formulas.length &&
      <p>No readable slide content was found.</p>}
  </div>;
}
