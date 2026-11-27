import json
from pathlib import Path
from threading import Lock
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import update
from sqlmodel import Session

from app.models import Job, Lecture, Transcript, YouTubeSource
from app.pipeline.transcribe import generate

router = APIRouter(prefix="/api/lectures/{lecture_id}")
start_lock = Lock()
VIDEO = {".mp4": "video/mp4", ".webm": "video/webm"}


class Start(BaseModel):
    # The YouTube player supplies the duration when the publisher allows embedding.
    video_duration: float | None = Field(default=None, gt=0, le=43200, allow_inf_nan=False)


class EditLine(BaseModel):
    revision: int = Field(ge=1)
    index: int = Field(ge=0)
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20000)]


class Rename(BaseModel):
    revision: int = Field(ge=1)
    speaker: str
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


def lookup(db, lecture_id):
    lecture = db.get(Lecture, lecture_id)
    if not lecture:
        raise HTTPException(404, "Lecture not found.")
    return lecture


@router.get("/transcript")
def read_transcript(lecture_id: str, request: Request):
    with Session(request.app.state.engine) as db:
        lecture = lookup(db, lecture_id)
        job = db.get(Job, lecture.job_id)
        item = db.get(Transcript, lecture_id)
        video = db.get(YouTubeSource, job.id)
        suffix = Path(job.source_path).suffix.lower()
        return {"title": lecture.title, "language": lecture.language, "media_ready": job.status == "done",
                "youtube": video.url if video else None, "video": suffix in VIDEO,
                "media_status": job.status, "status": item.status if item else "idle",
                "error": item.error if item else job.error,
                "revision": item.revision if item else 0,
                "segments": json.loads(item.segments_json) if item else []}


@router.post("/transcript", status_code=202)
def start_transcript(lecture_id: str, request: Request, background: BackgroundTasks, body: Start = Start()):
    engine = request.app.state.engine
    with start_lock, Session(engine) as db:
        lecture = lookup(db, lecture_id)
        job = db.get(Job, lecture.job_id)
        if job.status != "done":
            raise HTTPException(409, "Wait for media processing to finish.")
        item = db.get(Transcript, lecture_id)
        if item and item.status in ("working", "ready"):
            return {"status": item.status}
        item = item or Transcript(lecture_id=lecture_id)
        item.status, item.error = "working", None
        db.add(item)
        if body.video_duration and not job.duration_seconds and db.get(YouTubeSource, job.id):
            job.duration_seconds = body.video_duration
        db.commit()
        background.add_task(generate, engine, request.app.state.settings, lecture_id, job.duration_seconds)
        return {"status": "working"}


@router.get("/media")
def media(lecture_id: str, request: Request, video: bool = False):
    with Session(request.app.state.engine) as db:
        lecture = lookup(db, lecture_id)
        job = db.get(Job, lecture.job_id)
        if job.status != "done" or not job.audio_path:
            raise HTTPException(404, "Local media unavailable.")
        suffix = Path(job.source_path).suffix.lower()
        use_video = video and suffix in VIDEO
        root = request.app.state.settings.upload_dir
        path = (root / (job.source_path if use_video else job.audio_path)).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            raise HTTPException(404, "Local media unavailable.")
        return FileResponse(path, media_type=VIDEO[suffix] if use_video else "audio/wav")


@router.patch("/transcript")
def edit_transcript(lecture_id: str, body: EditLine | Rename, request: Request):
    with Session(request.app.state.engine) as db:
        item = db.get(Transcript, lecture_id)
        if not item or item.status != "ready":
            raise HTTPException(404, "Transcript unavailable.")
        conflict = "Another edit was saved. Reload the page and review your change."
        if item.revision != body.revision:
            raise HTTPException(409, conflict)
        rows = json.loads(item.segments_json)
        if isinstance(body, EditLine):
            if body.index >= len(rows):
                raise HTTPException(404, "Line not found.")
            rows[body.index]["text"] = body.text
        else:
            speakers = {row["speaker"] for row in rows}
            if body.speaker not in speakers:
                raise HTTPException(404, "Speaker not found.")
            if body.name != body.speaker and body.name in speakers:
                raise HTTPException(422, "Choose a different name for this speaker.")
            for row in rows:
                if row["speaker"] == body.speaker:
                    row["speaker"] = body.name
        result = db.execute(update(Transcript).where(Transcript.lecture_id == lecture_id,
                            Transcript.revision == body.revision).values(
                            segments_json=json.dumps(rows, ensure_ascii=False), revision=body.revision + 1))
        if not result.rowcount:
            raise HTTPException(409, conflict)
        db.commit()
        return {"revision": body.revision + 1, "segments": rows}
