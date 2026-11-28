import re
import secrets
from typing import Literal
from urllib.parse import quote

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlmodel import Session, select

from app.ai.client import AIError
from app.ai.translation import Language
from app.models import SharedExport
from app.pipeline.export import Document, Material, build, text_export
from app.pipeline.export_pdf import render_pdf

router = APIRouter(prefix="/api/lectures/{lecture_id}/export")
public = APIRouter(prefix="/api/shared")


class Selection(BaseModel):
    material: Material
    language: Language | None = None


class Version(Selection):
    version: str = Field(pattern=r"^[a-f0-9]{64}$")


class Publish(Version):
    previous: str | None = Field(default=None, max_length=64)


class Link(BaseModel):
    token: str = Field(min_length=43, max_length=43)


def document(request, lecture_id, body):
    try:
        doc = build(request.app.state.engine, request.app.state.settings, lecture_id, body.material, body.language)
    except AIError as exc:
        raise HTTPException(503, str(exc)) from None
    if isinstance(body, Version) and doc.version() != body.version:
        raise HTTPException(409, "The saved material changed. Reload the preview before continuing.")
    return doc


@router.post("/preview")
def preview(lecture_id: str, body: Selection, request: Request):
    doc = document(request, lecture_id, body)
    return {"document": doc, "version": doc.version(), "plain": text_export(doc) if doc.blocks else ""}


@router.post("/download/{format}")
def download(lecture_id: str, format: Literal["pdf", "md", "txt"], body: Version, request: Request):
    doc = document(request, lecture_id, body)
    if not doc.blocks:
        raise HTTPException(409, "Generate or save this material first.")
    try:
        data = render_pdf(doc) if format == "pdf" else text_export(doc, md=format == "md")
    except RuntimeError as exc:
        raise HTTPException(503, str(exc)) from None
    title = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "-", doc.title).strip(" .")[:90] or "Lecture"
    filename = f"{title} - {doc.material}.{format}"
    return Response(data, media_type={"pdf":"application/pdf", "md":"text/markdown", "txt":"text/plain"}[format],
                    headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename, safe='')}"})


def info(row):
    if not row:
        return None
    doc = Document.model_validate_json(row.snapshot)
    return {"token": row.token, "material": doc.material, "language": doc.language, "version": row.version}


@router.get("/share")
def share_status(lecture_id: str, request: Request):
    with Session(request.app.state.engine) as db:
        return info(db.get(SharedExport, lecture_id))


@router.post("/share")
def publish(lecture_id: str, body: Publish, request: Request):
    doc = document(request, lecture_id, body)
    if not doc.blocks:
        raise HTTPException(409, "Generate or save this material first.")
    with Session(request.app.state.engine) as db:
        db.execute(text("BEGIN IMMEDIATE"))
        row = db.get(SharedExport, lecture_id)
        if row and row.version == body.version:
            return info(row)
        if (row.token if row else None) != body.previous:
            raise HTTPException(409, "The active link changed. Reload the preview and share settings.")
        row = row or SharedExport(lecture_id=lecture_id)
        row.token, row.version, row.snapshot = secrets.token_urlsafe(32), body.version, doc.model_dump_json()
        db.add(row)
        db.commit()
        return info(row)


@router.delete("/share")
def revoke(lecture_id: str, body: Link, request: Request):
    with Session(request.app.state.engine) as db:
        db.execute(text("BEGIN IMMEDIATE"))
        row = db.get(SharedExport, lecture_id)
        if row and row.token != body.token:
            raise HTTPException(409, "The active link changed. Reload the share settings.")
        if row:
            db.delete(row)
        db.commit()
    return {"revoked": True}


@public.post("/read", response_model=Document)
def shared(body: Link, request: Request):
    # A fragment in the browser URL keeps the bearer token out of navigation and API access logs.
    with Session(request.app.state.engine) as db:
        row = db.exec(select(SharedExport).where(SharedExport.token == body.token)).first()
        if not row:
            raise HTTPException(404, "This share link is unavailable.")
        return Document.model_validate_json(row.snapshot)
