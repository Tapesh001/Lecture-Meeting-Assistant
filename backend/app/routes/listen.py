from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlmodel import Session

from app.ai.client import AIError
from app.ai.tts import VOICES, Voice
from app.models import Lecture, Notebook
from app.pipeline.listen import narration, readings
from app.routes.notes import view

router = APIRouter(prefix="/api/lectures/{lecture_id}/listen")


def catalog(engine, lecture_id):
    with Session(engine) as db:
        lecture = db.get(Lecture, lecture_id)
        if not lecture:
            raise HTTPException(404, "Lecture not found.")
        book = view(db, db.get(Notebook, lecture_id))
        return {"sections": readings(book["sections"]), "voices": VOICES, "language": lecture.language}


@router.get("")
def options(lecture_id: str, request: Request):
    return catalog(request.app.state.engine, lecture_id)


class Selection(BaseModel):
    section: int = Field(ge=0)
    version: str = Field(pattern=r"^[0-9a-f]{64}$")
    voice: Voice = "Kore"


@router.post("/audio")
def audio(lecture_id: str, body: Selection, request: Request):
    sections = catalog(request.app.state.engine, lecture_id)["sections"]
    section = next((s for s in sections if s["index"] == body.section), None)
    if not section or section["version"] != body.version:
        raise HTTPException(409, "The notes changed. Reload the sections to hear the saved version.")
    try:
        file = narration(request.app.state.settings, body.voice, section["text"], lecture_id)
    except AIError as exc:
        raise HTTPException(503, str(exc)) from None
    return FileResponse(file, media_type="audio/wav", filename=f"lecture-section-{body.section + 1}.wav")
