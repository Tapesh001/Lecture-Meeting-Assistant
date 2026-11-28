import hashlib
import re
from pathlib import Path
from tempfile import mkdtemp
from typing import Literal
from urllib.parse import unquote

from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Request
from sqlalchemy import text
from starlette.concurrency import run_in_threadpool
from sqlmodel import Session, select

from app.routes.usage import limit_upload
from app.models import Job, Lecture, UploadReceipt, YouTubeSource
from app.pipeline.media import FORMATS, InvalidMedia, MediaError, process_media, validate_recording
from app.routes.auth import current_account
from app.routes.library import auto_tags

router = APIRouter()


@router.get("/api/uploads/options")
def upload_options(request: Request):
    return {"extensions": list(FORMATS), "max_bytes": request.app.state.settings.max_upload_mb * 1024**2}


def clean_label(value: str) -> str:
    return re.sub(r"[\x00-\x1f\x7f]", "", unquote(value)).strip()


def register_upload(engine, path: Path, root: Path, digest: str, title: str, kind: str, language: str, owner: str):
    return register_source(engine, digest, title, kind, language, owner, source_path=path.relative_to(root).as_posix())


def register_source(engine, digest: str, title: str, kind: str, language: str, owner: str, *,
                    source_path: str = "", youtube_url: str | None = None):
    with Session(engine, expire_on_commit=False) as db:
        # Serialize the short lookup/insert so racing uploads share a single worker.
        db.execute(text("BEGIN IMMEDIATE"))
        digest = owner + ":" + digest
        job = db.exec(select(Job).where(Job.digest == digest)).first()
        keep_file = job is None
        schedule = keep_file or job.status == "failed"
        if job is None:
            job = Job(digest=digest, source_path=source_path)
            db.add(job)
            db.flush()
            if youtube_url:
                db.add(YouTubeSource(job_id=job.id, url=youtube_url))
        elif schedule:
            job.status, job.step, job.percent, job.error = "queued", "Queued", 0, None
            db.add(job)

        lecture = db.exec(select(Lecture).where(Lecture.owner_id == owner, Lecture.job_id == job.id, Lecture.title == title,
                                                Lecture.type == kind, Lecture.language == language)).first()
        if lecture is None:
            lecture = Lecture(job_id=job.id, owner_id=owner, title=title, type=kind, language=language)
            db.add(lecture)
        db.commit()
        return UploadReceipt(lecture_id=lecture.id, job_id=job.id, reused=not schedule), keep_file, schedule


@router.post("/api/uploads", dependencies=[Depends(limit_upload)], status_code=202, response_model=UploadReceipt)
async def upload(request: Request, background: BackgroundTasks, x_file_name: str = Header(max_length=3000),
                 x_title: str = Header(default="", max_length=3000),
                 kind: Literal["lecture", "meeting"] = "lecture",
                 language: Literal["auto", "en", "hi", "hinglish"] = "auto", owner: str = Depends(current_account)):
    settings = request.app.state.settings
    engine = request.app.state.engine
    filename = Path(clean_label(x_file_name).replace("\\", "/")).name
    extension = Path(filename).suffix.lower()
    if extension not in FORMATS:
        raise HTTPException(415, "Choose an MP3, WAV, M4A, MP4, WebM, or MKV recording.")
    title = clean_label(x_title) or Path(filename).stem[:160]
    if len(title) > 160:
        raise HTTPException(422, "Use a title of 160 characters or fewer.")
    limit = settings.max_upload_mb * 1024**2
    too_large = f"The recording exceeds the {settings.max_upload_mb} MiB limit."
    length = request.headers.get("content-length")
    if length and length.isdecimal() and int(length) > limit:
        raise HTTPException(413, too_large)

    folder = Path(mkdtemp(dir=settings.upload_dir, prefix="media-"))
    path = folder / ("source" + extension)
    keep = False
    try:
        digest = hashlib.sha256()
        size = 0
        with path.open("xb") as output:
            async for block in request.stream():
                size += len(block)
                if size > limit:
                    raise HTTPException(413, too_large)
                digest.update(block)
                await run_in_threadpool(output.write, block)
        if size == 0:
            raise HTTPException(400, "The recording is empty.")

        await run_in_threadpool(validate_recording, path)
        receipt, keep, schedule = await run_in_threadpool(
            register_upload, engine, path, settings.upload_dir, digest.hexdigest(), title, kind, language, owner)
        if schedule:
            background.add_task(process_media, engine, settings, receipt.job_id)
        background.add_task(auto_tags, engine, settings, receipt.lecture_id, owner)
        return receipt
    except InvalidMedia as exc:
        raise HTTPException(415, str(exc)) from None
    except MediaError as exc:
        raise HTTPException(503, str(exc)) from None
    finally:
        if not keep:
            path.unlink(missing_ok=True)
            folder.rmdir()
