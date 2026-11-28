import re
from typing import Literal
from urllib.parse import parse_qs, urlsplit

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlmodel import Session

from app.routes.usage import limit_upload
from app.ai.client import AIError
from app.ai.youtube import describe_youtube
from app.models import Job, UploadReceipt, YouTubeSource
from app.routes.uploads import register_source
from app.routes.auth import current_account
from app.routes.library import auto_tags

router = APIRouter()
INVALID_URL = "Paste a public YouTube video link, such as https://www.youtube.com/watch?v=VIDEO_ID."
FALLBACK = "You can upload your own recording instead."


class LinkInput(BaseModel):
    url: str = Field(min_length=1, max_length=2048)
    title: str = Field(default="", max_length=160)
    kind: Literal["lecture", "meeting"] = "lecture"
    language: Literal["auto", "en", "hi", "hinglish"] = "auto"


def canonical_video_url(raw: str) -> str:
    # Rebuild the URL from an allowlisted host and an exact video ID. No network lookup.
    raw = raw.strip()
    try:
        parsed = urlsplit(raw if "://" in raw else "https://" + raw)
    except ValueError:
        raise ValueError(INVALID_URL) from None
    host = parsed.netloc.lower()
    if parsed.scheme not in {"http", "https"} or any(c.isspace() for c in raw):
        raise ValueError(INVALID_URL)
    path = parsed.path.rstrip("/")
    video = ""
    if host == "youtu.be":
        video = path.removeprefix("/")
    elif host in {"youtube.com", "www.youtube.com", "m.youtube.com"}:
        if path == "/watch":
            ids = parse_qs(parsed.query, keep_blank_values=True).get("v", [])
            if len(ids) == 1:
                video = ids[0]
        else:
            match = re.fullmatch(r"/(?:shorts|live|embed)/([A-Za-z0-9_-]{11})", path)
            if match:
                video = match[1]
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", video):
        raise ValueError(INVALID_URL)
    return "https://www.youtube.com/watch?v=" + video


def process_link(engine, settings, job_id: str):
    with Session(engine) as db:
        job = db.get(Job, job_id)
        link = db.get(YouTubeSource, job_id)
        if not job or not link or job.status != "queued":
            return
        job.status, job.step, job.percent = "processing", "Checking video with Gemini", 25
        db.commit()
        try:
            link.label = describe_youtube(link.url, settings)
        except Exception as exc:
            # SDK and transport exceptions can contain private request details.
            reason = str(exc) if isinstance(exc, AIError) else "Gemini could not process this link. Check video visibility, model access, and quota."
            job.status, job.step, job.error = "failed", "Link unavailable", f"{reason} {FALLBACK}"
        else:
            job.status, job.step, job.percent = "done", "YouTube source ready", 100
        db.commit()


@router.post("/api/youtube", dependencies=[Depends(limit_upload)], response_model=UploadReceipt, status_code=202)
def submit_link(body: LinkInput, request: Request, background: BackgroundTasks, owner: str = Depends(current_account)):
    try:
        url = canonical_video_url(body.url)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
    video_id = url.split("=")[1]
    engine = request.app.state.engine
    receipt, _, schedule = register_source(engine, "youtube:" + video_id, body.title.strip() or f"YouTube · {video_id}",
                                           body.kind, body.language, owner, youtube_url=url)
    if schedule:
        background.add_task(process_link, engine, request.app.state.settings, receipt.job_id)
    background.add_task(auto_tags, engine, request.app.state.settings, receipt.lecture_id, owner)
    return receipt
