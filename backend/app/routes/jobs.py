from fastapi import APIRouter, HTTPException, Request
from sqlmodel import Session, select

from app.models import Job, JobView, Lecture, LinkedVideo, YouTubeSource

router = APIRouter()


@router.get("/api/jobs/{job_id}", response_model=JobView)
def get_job(job_id: str, request: Request):
    with Session(request.app.state.engine) as db:
        job = db.get(Job, job_id)
        if job is None:
            raise HTTPException(404, "Job not found.")
        view = JobView.model_validate(job)
        view.lecture_id = db.exec(select(Lecture.id).where(Lecture.job_id == job_id).order_by(Lecture.id)).first()
        link = db.get(YouTubeSource, job_id)
        if link:
            view.youtube = LinkedVideo(url=link.url, label=link.label)
        return view
