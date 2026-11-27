"use client";

import { useState } from "react";
import { NoteText } from "@/components/note-text";
import { slideTime } from "@/components/slide-reading";
import { Button } from "@/components/ui/button";

export type Question = { question: string; options: string[]; answer: number; explanation: string; seconds: number };
export type Card = { front: string; back: string };
export type Rating = "known" | "review";
export type Paper = { marks: number; question: string; model_answer: string }[];
export type Outline = { title: string; topics: { title: string; subtopics: { title: string; details: string[] }[] }[] };

export function Quiz({ questions, onReview }: { questions: Question[]; onReview: (seconds: number) => void }) {
  const [at, setAt] = useState(0);
  const [choices, setChoices] = useState<Record<number, number>>({});
  const current = questions[at];
  if (!current) {
    const score = questions.filter((q, i) => q.answer === choices[i]).length;
    return <div className="study-result"><h3>Score {score} / {questions.length}</h3>
      {questions.map((q, i) => <details key={i} open={choices[i] !== q.answer}>
        <summary>Question {i + 1} · {q.answer === choices[i] ? "Correct" : "Incorrect"}</summary>
        <NoteText text={q.question}/>
        {choices[i] !== q.answer && <div><strong>Your answer</strong><NoteText text={q.options[choices[i]]}/></div>}
        <strong>Correct answer</strong><NoteText text={q.options[q.answer]}/>
        <NoteText text={q.explanation}/>
        <button className="study-link" onClick={() => onReview(q.seconds)}>Review at {slideTime(q.seconds)}</button>
      </details>)}
      <Button onClick={() => { setChoices({}); setAt(0); }}>Retake quiz</Button>
    </div>;
  }
  return <div className="quiz-item">
    <p className="study-meta">Question {at + 1} of {questions.length}</p>
    <div id="quiz-prompt"><NoteText text={current.question}/></div>
    <fieldset aria-labelledby="quiz-prompt">{current.options.map((option, i) => <label key={i}>
      <input type="radio" name="quiz-option" checked={choices[at] === i}
        onChange={() => setChoices(old => ({ ...old, [at]: i }))}/><NoteText text={option}/>
    </label>)}</fieldset>
    <div className="study-actions"><button className="study-link" disabled={at === 0} onClick={() => setAt(at - 1)}>Previous</button>
      <Button disabled={choices[at] === undefined} onClick={() => setAt(at + 1)}>
        {at === questions.length - 1 ? "Finish quiz" : "Next question"}</Button></div>
  </div>;
}

export function Flashcards({ cards, ratings, busy, onRate }: {
  cards: Card[]; ratings: Record<number, Rating>; busy: boolean;
  onRate: (index: number, value: Rating | null) => void;
}) {
  const [order, setOrder] = useState(() => cards.map((_, i) => i));
  const [position, setPosition] = useState(() => Math.max(0, cards.findIndex((_, i) => ratings[i] !== "known")));
  const [back, setBack] = useState(false);
  const index = order[position];
  const known = Object.values(ratings).filter(value => value === "known").length;
  const review = Object.values(ratings).filter(value => value === "review").length;
  function move(next: number) { setPosition(next); setBack(false); }
  function shuffle() {
    const next = [...order];
    for (let i = next.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [next[i], next[j]] = [next[j], next[i]];
    }
    if (next.length > 1 && next.every((id, i) => id === order[i])) [next[0], next[1]] = [next[1], next[0]];
    setOrder(next); move(0);
  }
  return <div className="study-deck">
    <p className="study-meta" role="status">{known} known · {review} to review · {cards.length - known - review} unrated</p>
    <div className="study-card" data-side={back ? "back" : "front"}>
      <span className="study-meta">Card {position + 1} / {cards.length} · {back ? "Back" : "Front"}</span>
      <div key={String(back) + index}><NoteText text={back ? cards[index].back : cards[index].front}/></div>
      <button className="study-link" aria-pressed={back} onClick={() => setBack(!back)}>Flip card</button>
    </div>
    <div className="study-actions">{(["review", "known"] as const).map(value =>
      <button className="rate-card" key={value} aria-pressed={ratings[index] === value} disabled={busy}
        onClick={() => onRate(index, ratings[index] === value ? null : value)}>
        {value === "known" ? "Know it" : "Don't know"}</button>)}</div>
    <div className="study-actions"><button disabled={!position} onClick={() => move(position - 1)}>Previous card</button>
      <button disabled={position + 1 === cards.length} onClick={() => move(position + 1)}>Next card</button>
      <button disabled={cards.length < 2} onClick={shuffle}>Shuffle</button></div>
  </div>;
}

export function ExamQuestions({ questions }: { questions: Paper }) {
  return <div className="study-paper">{[2, 5, 10].map(marks => <section key={marks}><h3>{marks}-mark questions</h3>
    {questions.filter(q => q.marks === marks).map((q, i) => <article key={i}>
      <NoteText text={q.question}/><details><summary>Model answer</summary><NoteText text={q.model_answer}/></details>
    </article>)}</section>)}</div>;
}

export function MindMap({ outline }: { outline: Outline }) {
  return <div className="study-tree"><details open><summary>{outline.title}</summary><ul>
    {outline.topics.map((topic, i) => <li key={i}><details open><summary>{topic.title}</summary><ul>
      {topic.subtopics.map((sub, j) => <li key={j}>{sub.details.length ? <details><summary>{sub.title}</summary>
        <ul>{sub.details.map((detail, k) => <li key={k}><NoteText text={detail}/></li>)}</ul></details> : sub.title}</li>)}
    </ul></details></li>)}</ul></details></div>;
}
