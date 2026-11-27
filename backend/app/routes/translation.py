from typing import Literal

from fastapi import APIRouter, HTTPException, Request

from app.ai.client import AIError
from app.ai.study import Difficulty
from app.ai.translation import Language
from app.pipeline.translation import translated_unit
from app.routes import notes, study

router = APIRouter(prefix="/api/lectures/{lecture_id}/translation")


@router.post("/{material}")
def render(lecture_id: str, material: Literal["notes", "quiz", "flashcards"], language: Language,
           revision: int, request: Request, count: int = 5, difficulty: Difficulty = "easy"):
    if material == "notes":
        source = notes.read(lecture_id, request)
        items, current = source["sections"], source["revision"]
    else:
        source = study.read(lecture_id, material, request, count, difficulty)
        key = "questions" if material == "quiz" else "cards"
        items = (source["material"] or {}).get(key, [])
        current = source["source_revision"]
    if current != revision:
        raise HTTPException(409, "The source changed. Reload this material and retry.")
    try:
        result = [translated_unit(request.app.state.engine, request.app.state.settings, language, item)
                  for item in items]
    except AIError as exc:
        raise HTTPException(503, str(exc)) from None
    return result if material == "notes" else {key: result}
