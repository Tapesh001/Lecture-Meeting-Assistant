import json
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request
from pydantic import BaseModel, StringConstraints
from sqlalchemy import text
from sqlmodel import Session, select

from app.models import ChatTurn, Lecture
from app.pipeline.chat import respond

router = APIRouter(prefix="/api/lectures/{lecture_id}/chat")


class Question(BaseModel):
    request_id: UUID
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1500)]


def view(turn):
    return {"id": turn.id, "question": turn.question, "status": turn.status, "points": json.loads(turn.passages_json),
            "general": turn.general, "error": turn.error}


def ensure_available(db, lecture_id):
    active = db.exec(select(ChatTurn.id).where(ChatTurn.lecture_id == lecture_id,
                     ChatTurn.status.in_(["working", "general_working"]))).first()
    if active is not None:
        raise HTTPException(409, "A reply is already being prepared. Wait for it before continuing.")


@router.get("")
def history(lecture_id: str, request: Request):
    with Session(request.app.state.engine) as db:
        if not db.get(Lecture, lecture_id):
            raise HTTPException(404, "Lecture not found.")
        return [view(t) for t in db.exec(select(ChatTurn).where(ChatTurn.lecture_id == lecture_id).order_by(ChatTurn.id))]


@router.post("", status_code=202)
def ask(lecture_id: str, body: Question, request: Request, background: BackgroundTasks):
    engine = request.app.state.engine
    with Session(engine, expire_on_commit=False) as db:
        db.execute(text("BEGIN IMMEDIATE"))
        if not db.get(Lecture, lecture_id):
            raise HTTPException(404, "Lecture not found.")
        request_id = str(body.request_id)
        existing = db.exec(select(ChatTurn).where(ChatTurn.lecture_id == lecture_id, ChatTurn.request_id == request_id)).first()
        if existing:
            if existing.question != body.question:
                raise HTTPException(409, "This request ID belongs to a different question.")
            return view(existing)
        ensure_available(db, lecture_id)
        turn = ChatTurn(lecture_id=lecture_id, request_id=request_id, question=body.question)
        db.add(turn)
        db.commit()
        background.add_task(respond, engine, request.app.state.settings, turn.id)
        return view(turn)


@router.post("/{turn_id}/{action}", status_code=202)
def followup(lecture_id: str, turn_id: int, action: Literal["general", "retry"], request: Request,
             background: BackgroundTasks):
    engine = request.app.state.engine
    with Session(engine, expire_on_commit=False) as db:
        db.execute(text("BEGIN IMMEDIATE"))
        turn = db.get(ChatTurn, turn_id)
        if not turn or turn.lecture_id != lecture_id:
            raise HTTPException(404, "Chat turn not found.")
        general = action == "general"
        if general and (turn.general or turn.status == "general_working"):
            return view(turn)
        if not general and turn.status != "failed":
            return view(turn)
        if general and turn.status != "missing":
            raise HTTPException(409, "General explanations are available for unanswered questions.")
        ensure_available(db, lecture_id)
        turn.status, turn.error = ("general_working" if general else "working"), None
        db.commit()
        background.add_task(respond, engine, request.app.state.settings, turn.id, general)
        return view(turn)
