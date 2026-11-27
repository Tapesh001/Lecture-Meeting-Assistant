import json

from sqlmodel import Session

from app.ai.client import AIError
from app.ai.study import generate_material
from app.models import StudySet
from app.pipeline.notes import cached, evidence_for_notes, packed


def generate(engine, settings, lecture_id, variant, tool, count, difficulty, kind, revision, rows):
    try:
        if not settings.llm_model.strip():
            raise AIError("Set LLM_MODEL in the project .env and restart the backend.")
        evidence = evidence_for_notes(engine, settings, kind, rows)

        def build():
            material = generate_material(settings, tool, evidence, count, difficulty)
            if tool == "quiz":
                allowed = {item["line"] for item in evidence}
                questions = material.questions
                if len(questions) != count or len({q.question.casefold() for q in questions}) != count:
                    raise AIError("Gemini returned an incomplete or repeated quiz. Please retry.")
                if any(q.line not in allowed for q in questions):
                    raise AIError("A question cited an unknown transcript line. Please retry.")
            if tool == "exam" and {q.marks for q in material.questions} != {2, 5, 10}:
                raise AIError("An exam mark band was missing. Please retry.")
            return material.model_dump()

        result = cached(engine, ["study-v1", settings.llm_model, variant, evidence], build)
        if tool == "quiz":
            # The model supplies a line ID. The actual playback time comes from this recording.
            for question in result["questions"]:
                question["seconds"] = rows[question["line"] - 1]["start_time"]
        error = None
    except Exception as exc:
        error = str(exc) if isinstance(exc, AIError) else "Could not generate study material. Check model access and retry."

    with Session(engine) as db:
        item = db.get(StudySet, (lecture_id, variant))
        if error is None:
            if tool == "flashcards" and item.content:
                # Keep ratings for identical front/back pairs when an edited lecture is refreshed.
                old = json.loads(item.content)["cards"]
                ratings = json.loads(item.ratings)
                by_card = {(c["front"], c["back"]): ratings[str(i)] for i, c in enumerate(old) if str(i) in ratings}
                item.ratings = packed({i: by_card[(c["front"], c["back"])] for i, c in enumerate(result["cards"])
                                       if (c["front"], c["back"]) in by_card})
            item.content = packed(result)
            item.source_revision = revision
        item.status = "failed" if error else "ready"
        item.error = error
        db.commit()
