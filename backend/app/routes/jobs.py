from fastapi import APIRouter, HTTPException, Request
from sqlmodel import Session

from app.models import Job, JobView, LinkedVideo, YouTubeSource

router = APIRouter()


@router.get("/api/jobs/{job_id}", response_model=JobView)
def get_job(job_id: str, request: Request):
    with Session(request.app.state.engine) as db:
        job = db.get(Job, job_id)
        if job is None:
            raise HTTPException(404, "Job not found.")
        view = JobView.model_validate(job)
        link = db.get(YouTubeSource, job_id)
        if link:
            view.youtube = LinkedVideo(url=link.url, label=link.label)
        return view
