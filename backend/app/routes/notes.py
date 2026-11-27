import json

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlmodel import Session, select

from app.ai.notes import Action, Section, Text
from app.models import Lecture, Notebook, Slide, SlideSource, Transcript
from app.pipeline.notes import generate, packed, validate_section

router = APIRouter(prefix="/api/lectures/{lecture_id}/notes")


class Generate(BaseModel):
    revision: int = Field(ge=0)
    section: int | None = Field(default=None, ge=0)


class Edit(BaseModel):
    revision: int = Field(ge=1)
    section: int = Field(ge=0)
    title: Text
    points: list[Text]
    actions: list[Action]


def view(db, book):
    sections = json.loads(book.sections_json) if book else []
    working = False
    if sections:
        transcript = db.get(Transcript, book.lecture_id)
        rows = json.loads(transcript.segments_json)
        anchors = sorted((rows[s["line"] - 1]["start_time"], i) for i, s in enumerate(sections)
                         if s["category"] in {"topic", "discussion"} and 1 <= s["line"] <= len(rows))
        working = db.exec(select(SlideSource.id).where(SlideSource.lecture_id == book.lecture_id,
                          SlideSource.status == "working")).first() is not None
        frames = db.exec(select(Slide).join(SlideSource).where(SlideSource.lecture_id == book.lecture_id,
                         Slide.seconds.is_not(None), Slide.analysis.is_not(None)).order_by(Slide.seconds, Slide.number))
        # Attach visual evidence at read time so saved headings, edits and revisions stay intact.
        for frame in frames:
            if anchors:
                index = next((i for t, i in reversed(anchors) if t <= frame.seconds), anchors[0][1])
                sections[index].setdefault("slides", []).append({"id": frame.id, "seconds": frame.seconds,
                                                                "reading": json.loads(frame.analysis)})
    return {"status": book.status if book else "idle", "revision": book.revision if book else 0,
            "error": book.error if book else None, "sections": sections, "slides_working": working}


def claim(db, lecture_id, revision):
    # SQLite serializes this short check-and-write. No database lock is held during a Gemini call.
    db.execute(text("BEGIN IMMEDIATE"))
    if not db.get(Lecture, lecture_id):
        raise HTTPException(404, "Lecture not found.")
    book = db.get(Notebook, lecture_id)
    if book and book.status == "working":
        raise HTTPException(409, "Note generation is already in progress. Reload the notes.")
    if revision != (book.revision if book else 0):
        raise HTTPException(409, "Another change was saved. Reload the notes before continuing.")
    return book


@router.get("")
def read(lecture_id: str, request: Request):
    with Session(request.app.state.engine) as db:
        if not db.get(Lecture, lecture_id):
            raise HTTPException(404, "Lecture not found.")
        return view(db, db.get(Notebook, lecture_id))


@router.post("", status_code=202)
def start(lecture_id: str, body: Generate, request: Request, background: BackgroundTasks):
    engine = request.app.state.engine
    with Session(engine, expire_on_commit=False) as db:
        book = claim(db, lecture_id, body.revision)
        transcript = db.get(Transcript, lecture_id)
        if not transcript or transcript.status != "ready":
            raise HTTPException(409, "Generate the transcript first.")
        rows = json.loads(transcript.segments_json)
        if not rows:
            raise HTTPException(422, "No speech was detected. Notes need a transcript with spoken words.")
        book = book or Notebook(lecture_id=lecture_id)
        previous = json.loads(book.sections_json)
        if body.section is not None and body.section >= len(previous):
            raise HTTPException(404, "Note section not found.")
        if body.section is None and previous and all(s["source_revision"] == transcript.revision for s in previous):
            return view(db, book)
        book.status, book.error = "working", None
        db.add(book)
        kind = db.get(Lecture, lecture_id).type
        db.commit()
        background.add_task(generate, engine, request.app.state.settings, lecture_id, kind,
                            transcript.revision, rows, previous, body.section)
        return view(db, book)


@router.patch("")
def edit(lecture_id: str, body: Edit, request: Request):
    with Session(request.app.state.engine) as db:
        book = claim(db, lecture_id, body.revision)
        sections = json.loads(book.sections_json) if book else []
        if body.section >= len(sections):
            raise HTTPException(404, "Note section not found.")
        data = sections[body.section]
        updated = Section(**{**data, **body.model_dump(include={"title", "points", "actions"})})
        try:
            validate_section(updated)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None
        sections[body.section] = {**data, **updated.model_dump()}
        book.sections_json, book.status, book.error = packed(sections), "ready", None
        book.revision += 1
        db.commit()
        db.refresh(book)
        return view(db, book)
