from contextlib import asynccontextmanager
import logging
import time

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import SQLModel, Session, select

from app.config import Settings
from app.db import engine
from app.models import ChatTurn, Job, Notebook, SlideSource, StudySet, Transcript
from app.routes import chat, jobs, lectures, listen, notes, slides, study, transcripts, translation, uploads, youtube
from app.routes import auth, export, library, usage
from app.metering import UsageContext, scope


def create_app(settings: Settings, database=engine) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        settings.upload_dir.mkdir(parents=True, exist_ok=True)
        SQLModel.metadata.create_all(database)
        app.state.signing_key = auth.initialize(database)
        library.remove_pending(database, settings.upload_dir)
        # The local app runs one API process. Its previous background tasks cannot survive a restart.
        with Session(database) as db:
            interrupted = db.exec(select(Job).where(Job.status.in_(["queued", "processing"]))).all()
            for job in interrupted:
                job.status = "failed"
                job.step = "Interrupted"
                job.error = "The backend restarted. Submit the link or recording again to retry."
                db.add(job)
            for item in db.exec(select(Transcript).where(Transcript.status == "working")):
                item.status = "failed"
                item.error = "Transcription was interrupted. Generate again to resume."
            for book in db.exec(select(Notebook).where(Notebook.status == "working")):
                book.status = "failed"
                book.error = "Note generation was interrupted. Try generating again."
            for source in db.exec(select(SlideSource).where(SlideSource.status == "working")):
                source.status = "failed"
                source.error = "Slide analysis was interrupted. Retry to resume."
            for item in db.exec(select(StudySet).where(StudySet.status == "working")):
                item.status = "failed"
                item.error = "Study generation was interrupted. Generate again to retry."
            for turn in db.exec(select(ChatTurn).where(ChatTurn.status.in_(["working", "general_working"]))):
                turn.status = "missing" if turn.status == "general_working" else "failed"
                turn.error = "Chat was interrupted. Retry to continue."
            db.commit()
        yield

    app = FastAPI(title="LectureLens", version="0.13.0", lifespan=lifespan)
    app.state.settings = settings
    app.state.engine = database
    # Send large files straight to the local API so Next.js does not buffer the upload.
    origins = [settings.frontend_origin.rstrip("/")] if settings.frontend_origin else auth.ORIGINS
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True,
                       allow_methods=["GET", "POST", "PATCH", "DELETE"], allow_headers=["Content-Type", "X-File-Name", "X-Title"])

    @app.middleware("http")
    async def private_responses(request: Request, call_next):
        origin = request.headers.get("origin")
        if request.method not in {"GET", "HEAD", "OPTIONS"} and origin and origin not in origins:
            return JSONResponse({"detail": "Untrusted request origin."}, status_code=403)
        started = time.monotonic()
        context = scope.set(UsageContext(database))
        try:
            response = await call_next(request)
        finally:
            scope.reset(context)
        route = request.scope.get("route")
        logging.getLogger("uvicorn.error").info("method=%s route=%s status=%s elapsed_ms=%d",
            request.method, getattr(route, "path", "unmatched"), response.status_code, (time.monotonic()-started)*1000)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "private, no-store"
        return response

    app.include_router(auth.router)
    app.include_router(usage.router)
    app.include_router(export.public)
    app.include_router(library.router)
    app.include_router(uploads.router)
    app.include_router(youtube.router)
    app.include_router(jobs.router)
    for module in (lectures, transcripts, notes, slides, study, chat, listen, translation, export):
        app.include_router(module.router, dependencies=[Depends(auth.owned_lecture)])

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "service": "LectureLens"}

    return app


app = create_app(Settings())
