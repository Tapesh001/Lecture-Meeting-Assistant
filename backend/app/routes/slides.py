import hashlib
import json
from pathlib import Path

from fastapi import APIRouter, Depends, BackgroundTasks, Header, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlmodel import Session, select
from starlette.concurrency import run_in_threadpool

from app.routes.usage import limit_upload
from app.models import Job, Lecture, Slide, SlideSource, new_id
from app.pipeline.media import MediaError
from app.pipeline.slides import IMAGE_FORMATS, has_video, process_slides, validate_deck
from app.routes.uploads import clean_label

router = APIRouter(prefix="/api/lectures/{lecture_id}/slides")


def lookup(db, lecture_id):
    lecture = db.get(Lecture, lecture_id)
    if not lecture:
        raise HTTPException(404, "Lecture not found.")
    return db.get(Job, lecture.job_id)


def frame_view(frame):
    return {"id": frame.id, "number": frame.number, "seconds": frame.seconds,
            "reading": json.loads(frame.analysis) if frame.analysis else None}


@router.get("")
def gallery(lecture_id: str, request: Request):
    with Session(request.app.state.engine) as db:
        job = lookup(db, lecture_id)
        sources = db.exec(select(SlideSource).where(SlideSource.lecture_id == lecture_id)
                          .order_by(SlideSource.name, SlideSource.id)).all()
        groups = []
        for source in sources:
            frames = db.exec(select(Slide).where(Slide.source_id == source.id).order_by(Slide.number))
            groups.append({"id": source.id, "kind": source.kind, "name": source.name, "status": source.status,
                           "error": source.error, "frames": [frame_view(frame) for frame in frames]})
        root = request.app.state.settings.upload_dir
        return {"video": job.status == "done" and has_video(root / job.source_path),
                "duration": job.duration_seconds, "sources": groups}


def register(engine, source):
    with Session(engine) as db:
        db.execute(text("BEGIN IMMEDIATE"))
        lookup(db, source.lecture_id)
        existing = db.exec(select(SlideSource).where(SlideSource.lecture_id == source.lecture_id,
                                                     SlideSource.digest == source.digest)).first()
        if existing:
            return existing.id, False
        db.add(source)
        db.commit()
        return source.id, True


@router.post("/video", status_code=202)
def from_video(lecture_id: str, request: Request, background: BackgroundTasks):
    engine, settings = request.app.state.engine, request.app.state.settings
    with Session(engine) as db:
        job = lookup(db, lecture_id)
        if job.status != "done" or not has_video(settings.upload_dir / job.source_path):
            raise HTTPException(409, "This source has no prepared local video track. Upload a slide deck instead.")
        source = SlideSource(lecture_id=lecture_id, digest="video:" + job.digest, path=job.source_path,
                             kind="video", name="Recording frames")
    source_id, created = register(engine, source)
    if created:
        background.add_task(process_slides, engine, settings, source_id)
    return {"id": source_id}


@router.post("/upload", dependencies=[Depends(limit_upload)], status_code=202)
async def upload(lecture_id: str, request: Request, background: BackgroundTasks, x_file_name: str = Header(max_length=3000)):
    settings, engine = request.app.state.settings, request.app.state.engine
    with Session(engine) as db:
        lookup(db, lecture_id)
    name = Path(clean_label(x_file_name).replace("\\", "/")).name
    ext = Path(name).suffix.lower()
    if ext not in IMAGE_FORMATS and ext != ".pdf":
        raise HTTPException(415, "Choose a PNG, JPEG, WebP image or PDF slide deck.")
    source_id = new_id()
    folder = settings.upload_dir / "slides" / source_id
    folder.mkdir(parents=True)
    path = folder / ("input" + ext)
    keep = False
    try:
        size, digest = 0, hashlib.sha256()
        with path.open("xb") as stream:
            async for block in request.stream():
                size += len(block)
                if size > settings.max_upload_mb * 1024**2:
                    raise HTTPException(413, f"The file exceeds the {settings.max_upload_mb} MiB upload limit.")
                digest.update(block)
                await run_in_threadpool(stream.write, block)
        if not size:
            raise HTTPException(400, "The slide file is empty.")
        await run_in_threadpool(validate_deck, path)
        source = SlideSource(id=source_id, lecture_id=lecture_id, digest=digest.hexdigest(), name=name[:200],
                             kind="deck", path=path.relative_to(settings.upload_dir).as_posix())
        saved, keep = await run_in_threadpool(register, engine, source)
        if keep:
            background.add_task(process_slides, engine, settings, saved)
        return {"id": saved}
    except MediaError as exc:
        raise HTTPException(415, str(exc)) from None
    finally:
        if not keep:
            path.unlink(missing_ok=True)
            folder.rmdir()


@router.post("/sources/{source_id}/retry", status_code=202)
def retry(lecture_id: str, source_id: str, request: Request, background: BackgroundTasks):
    engine = request.app.state.engine
    with Session(engine) as db:
        db.execute(text("BEGIN IMMEDIATE"))
        source = db.get(SlideSource, source_id)
        if not source or source.lecture_id != lecture_id:
            raise HTTPException(404, "Slide source not found.")
        if source.status == "failed":
            source.status, source.error = "working", None
            db.commit()
            background.add_task(process_slides, engine, request.app.state.settings, source_id)
    return {"id": source_id}


def owned_frame(db, lecture_id, frame_id):
    frame = db.get(Slide, frame_id)
    owner = db.get(SlideSource, frame.source_id) if frame else None
    if not owner or owner.lecture_id != lecture_id:
        raise HTTPException(404, "Slide not found.")
    return frame, owner


@router.get("/frames/{frame_id}/image")
def image(lecture_id: str, frame_id: str, request: Request):
    with Session(request.app.state.engine) as db:
        frame, _ = owned_frame(db, lecture_id, frame_id)
        root = request.app.state.settings.upload_dir
        path = (root / frame.path).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            raise HTTPException(404, "Preview unavailable.")
        return FileResponse(path, media_type="image/jpeg")


class Timing(BaseModel):
    seconds: float | None = Field(ge=0, allow_inf_nan=False)


@router.patch("/frames/{frame_id}")
def timing(lecture_id: str, frame_id: str, body: Timing, request: Request):
    with Session(request.app.state.engine) as db:
        frame, source = owned_frame(db, lecture_id, frame_id)
        if source.kind == "video":
            raise HTTPException(409, "This timestamp comes from the video.")
        duration = lookup(db, lecture_id).duration_seconds
        if duration is not None and body.seconds is not None and body.seconds > duration:
            raise HTTPException(422, "Choose a time within the recording.")
        frame.seconds = body.seconds
        db.commit()
        return frame_view(frame)
