import json
import shutil
from pathlib import Path
from threading import Lock
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import delete, text
from sqlmodel import Session, select

from app.ai.client import AIError
from app.ai.tags import suggest
from app.models import (AudioChunk, ChatTurn, Job, Lecture, Notebook, PendingRemoval, Slide, SlideSource,
                        SharedExport, StudySet, TranscribedChunk, Transcript, YouTubeSource)
from app.pipeline.notes import cached
from app.routes.auth import active_reads, current_account, access_lock
from app.models import UsageTotals

router = APIRouter(prefix="/api/library")
cleanup_lock = Lock()


def owned(db, lecture_id, owner):
    row = db.get(Lecture, lecture_id)
    if not row or row.owner_id != owner:
        raise HTTPException(404, "Lecture not found.")
    return row


def card(row, job):
    return dict(id=row.id, title=row.title, subject=row.subject, type=row.type, date=row.created_at,
                favourite=row.favourite, tags=json.loads(row.tags_json), duration=job.duration_seconds, status=job.status)


def searchable(segments, sections):
    for segment in json.loads(segments or "[]"):
        yield segment.get("text", "")
    for section in json.loads(sections or "[]"):
        yield section.get("title", "")
        yield from section.get("points", [])
        for action in section.get("actions", []):
            yield from action.values()


@router.get("")
def library(request: Request, q: str = "", subject: str = "", favourites: bool = False,
            sort: Literal["newest", "oldest", "title", "duration"] = "newest", owner: str = Depends(current_account)):
    with Session(request.app.state.engine) as db:
        subjects = db.exec(select(Lecture.subject).where(Lecture.owner_id == owner, Lecture.subject != "")
                           .distinct().order_by(Lecture.subject)).all()
        query = select(Lecture, Job).join(Job).where(Lecture.owner_id == owner)
        if subject:
            query = query.where(Lecture.subject == subject)
        if favourites:
            query = query.where(Lecture.favourite.is_(True))
        needle = q.strip().casefold()
        if needle:
            query = query.add_columns(Transcript.segments_json, Notebook.sections_json).outerjoin(
                Transcript, Transcript.lecture_id == Lecture.id).outerjoin(Notebook, Notebook.lecture_id == Lecture.id)
        rows = []
        order = {"oldest": Lecture.created_at, "newest": Lecture.created_at.desc(),
                 "duration": Job.duration_seconds.desc(), "title": Lecture.title.collate("NOCASE")}
        for row, job, *content in db.exec(query.order_by(order[sort], Lecture.id)):
            if needle and needle not in row.title.casefold() and not any(needle in s.casefold() for s in searchable(*content)):
                continue
            rows.append(card(row, job))
        return {"lectures": rows, "subjects": subjects}


class Change(BaseModel):
    subject: str | None = Field(default=None, max_length=80)
    favourite: bool | None = None


@router.patch("/{lecture_id}")
def organize(lecture_id: str, body: Change, request: Request, owner: str = Depends(current_account)):
    with Session(request.app.state.engine) as db:
        db.execute(text("BEGIN IMMEDIATE"))
        row = owned(db, lecture_id, owner)
        if body.subject is not None:
            row.subject = body.subject.strip()
        if body.favourite is not None:
            row.favourite = body.favourite
        db.commit()
        return card(row, db.get(Job, row.job_id))


def tags_for(engine, settings, lecture_id, owner, automatic=False):
    with Session(engine) as db:
        row = owned(db, lecture_id, owner)
        if automatic and row.tags_json != "[]":
            return
        title = row.title
        book, transcript = db.get(Notebook, lecture_id), db.get(Transcript, lecture_id)
        evidence = " ".join(searchable(transcript.segments_json if transcript else None,
                                       book.sections_json if book else None))[:4500]
    tags = cached(engine, ["tags-v1", settings.fast_model, title, evidence], lambda: suggest(settings, title, evidence))
    with Session(engine) as db:
        row = owned(db, lecture_id, owner)
        row.tags_json = json.dumps(tags, ensure_ascii=False)
        db.commit()
        return tags


def auto_tags(engine, settings, lecture_id, owner):
    if settings.fast_model and settings.gemini_api_key.get_secret_value():
        try:
            tags_for(engine, settings, lecture_id, owner, automatic=True)
        except Exception:
            # Tagging is optional. The dashboard can retry independently of a successful upload.
            return


@router.post("/{lecture_id}/tags")
def refresh_tags(lecture_id: str, request: Request, owner: str = Depends(current_account)):
    try:
        return tags_for(request.app.state.engine, request.app.state.settings, lecture_id, owner)
    except AIError as exc:
        raise HTTPException(503, str(exc)) from None


def remove_pending(engine, root):
    # After a Windows file lock or interrupted shutdown, retry the committed cleanup on startup.
    with cleanup_lock, Session(engine) as db:
        for item in db.exec(select(PendingRemoval)).all():
            target = (root / item.path).resolve()
            if target == root or not target.is_relative_to(root):
                raise RuntimeError("Unsafe cleanup path.")
            try:
                if target.is_dir():
                    shutil.rmtree(target)
                else:
                    target.unlink(missing_ok=True)
            except OSError:
                continue
            db.delete(item)
        db.commit()


@router.delete("/{lecture_id}")
def remove(lecture_id: str, request: Request, confirm: bool = False, owner: str = Depends(current_account)):
    engine, root = request.app.state.engine, request.app.state.settings.upload_dir
    with access_lock, Session(engine) as db:
        db.execute(text("BEGIN IMMEDIATE"))
        row = owned(db, lecture_id, owner)
        if not confirm:
            raise HTTPException(409, "Confirm deletion of this recording.")
        job = db.get(Job, row.job_id)
        if active_reads.get(lecture_id) or job.status in {"queued", "processing"}:
            raise HTTPException(409, "This recording is in use. Try again after processing or playback finishes.")
        folders = [Path("narration") / lecture_id]
        for source in db.exec(select(SlideSource).where(SlideSource.lecture_id == lecture_id)).all():
            folders.append(Path("slides") / source.id)
            db.execute(delete(Slide).where(Slide.source_id == source.id))
        for model in [SharedExport, SlideSource, ChatTurn, StudySet, Notebook, Transcript]:
            db.execute(delete(model).where(model.lecture_id == lecture_id))
        db.delete(row)
        db.flush()
        if not db.exec(select(Lecture.id).where(Lecture.job_id == job.id)).first():
            if job.status == "done" and job.duration_seconds:
                totals = db.get(UsageTotals, owner) or UsageTotals(owner_id=owner)
                totals.archived_seconds += job.duration_seconds
                db.add(totals)
            if job.source_path:
                folder = Path(job.source_path).parent
                if len(folder.parts) != 1 or not folder.name.startswith("media-"):
                    raise HTTPException(409, "Unexpected recording storage path. Files were preserved.")
                folders.append(folder)
            for model in [AudioChunk, TranscribedChunk, YouTubeSource]:
                db.execute(delete(model).where(model.job_id == job.id))
            db.delete(job)
        for folder in folders:
            target = (root / folder).resolve()
            if target == root or not target.is_relative_to(root):
                raise HTTPException(409, "Unexpected recording storage path.")
            db.merge(PendingRemoval(path=folder.as_posix()))
        db.commit()
    remove_pending(engine, root)
    return {"deleted": True}
