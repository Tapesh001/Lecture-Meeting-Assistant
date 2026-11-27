from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import SQLModel, Session, select

from app.config import Settings
from app.db import engine
from app.models import ChatTurn, Job, Notebook, SlideSource, StudySet, Transcript
from app.routes import chat, jobs, lectures, listen, notes, slides, study, transcripts, translation, uploads, youtube


def create_app(settings: Settings, database=engine) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        settings.upload_dir.mkdir(parents=True, exist_ok=True)
        SQLModel.metadata.create_all(database)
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

    app = FastAPI(title="LectureLens", version="0.10.0", lifespan=lifespan)
    app.state.settings = settings
    app.state.engine = database
    # Send large files straight to the local API so Next.js does not buffer the upload.
    app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
                       allow_methods=["GET", "POST", "PATCH"], allow_headers=["Content-Type", "X-File-Name", "X-Title"])
    app.include_router(uploads.router)
    app.include_router(youtube.router)
    app.include_router(jobs.router)
    app.include_router(lectures.router)
    app.include_router(transcripts.router)
    app.include_router(notes.router)
    app.include_router(slides.router)
    app.include_router(study.router)
    app.include_router(chat.router)
    app.include_router(listen.router)
    app.include_router(translation.router)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "service": "LectureLens"}

    return app


app = create_app(Settings())
