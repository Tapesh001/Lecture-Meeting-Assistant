import json
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlmodel import Session

from app.ai.study import Difficulty, Tool
from app.models import Lecture, StudySet, Transcript
from app.pipeline.study import generate

router = APIRouter(prefix="/api/lectures/{lecture_id}/study")


def view(item):
    return {"status": item.status if item else "idle", "error": item.error if item else None,
            "source_revision": item.source_revision if item else 0,
            "material": json.loads(item.content) if item and item.content else None,
            "ratings": json.loads(item.ratings) if item else {}}


# Query parameters arrive as strings. Explicitly check the three supported sizes.
def key(tool, count, difficulty):
    if count not in (5, 10, 20):
        raise HTTPException(422, "Choose 5, 10 or 20 questions.")
    return f"quiz/{count}/{difficulty}" if tool == "quiz" else tool


@router.get("/{tool}")
def read(lecture_id: str, tool: Tool, request: Request, count: int = 5, difficulty: Difficulty = "easy"):
    with Session(request.app.state.engine) as db:
        if not db.get(Lecture, lecture_id):
            raise HTTPException(404, "Lecture not found.")
        return view(db.get(StudySet, (lecture_id, key(tool, count, difficulty))))


@router.post("/{tool}", status_code=202)
def start(lecture_id: str, tool: Tool, request: Request, background: BackgroundTasks,
          count: int = 5, difficulty: Difficulty = "easy"):
    engine = request.app.state.engine
    variant = key(tool, count, difficulty)
    with Session(engine, expire_on_commit=False) as db:
        db.execute(text("BEGIN IMMEDIATE"))
        lecture = db.get(Lecture, lecture_id)
        if not lecture:
            raise HTTPException(404, "Lecture not found.")
        transcript = db.get(Transcript, lecture_id)
        if not transcript or transcript.status != "ready":
            raise HTTPException(409, "Generate the transcript first.")
        rows = json.loads(transcript.segments_json)
        if not rows:
            raise HTTPException(422, "Study tools need a transcript with spoken words.")
        item = db.get(StudySet, (lecture_id, variant))
        if item and (item.status == "working" or item.source_revision == transcript.revision):
            return view(item)
        item = item or StudySet(lecture_id=lecture_id, variant=variant)
        item.status, item.error = "working", None
        db.add(item)
        db.commit()
        background.add_task(generate, engine, request.app.state.settings, lecture_id, variant, tool, count,
                            difficulty, lecture.type, transcript.revision, rows)
        return view(item)


class Rating(BaseModel):
    source_revision: int = Field(ge=1)
    card: int = Field(ge=0)
    rating: Literal["known", "review"] | None


@router.patch("/flashcards")
def rate(lecture_id: str, body: Rating, request: Request):
    with Session(request.app.state.engine) as db:
        db.execute(text("BEGIN IMMEDIATE"))
        item = db.get(StudySet, (lecture_id, "flashcards"))
        if not item or not item.content:
            raise HTTPException(404, "Flashcard deck not found.")
        if item.source_revision != body.source_revision or item.status == "working":
            raise HTTPException(409, "The deck has changed. Reload the flashcards.")
        if body.card >= len(json.loads(item.content)["cards"]):
            raise HTTPException(404, "Flashcard not found.")
        ratings = json.loads(item.ratings)
        if body.rating is None:
            ratings.pop(str(body.card), None)
        else:
            ratings[str(body.card)] = body.rating
        item.ratings = json.dumps(ratings)
        db.commit()
        return view(item)
