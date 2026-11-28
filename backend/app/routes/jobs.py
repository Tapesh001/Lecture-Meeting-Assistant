from fastapi import APIRouter, Depends, HTTPException, Request
from sqlmodel import Session, select

from app.models import Job, JobView, Lecture, LinkedVideo, YouTubeSource
from app.routes.auth import current_account

router = APIRouter()


@router.get("/api/jobs/{job_id}", response_model=JobView)
def get_job(job_id: str, request: Request, owner: str = Depends(current_account)):
    with Session(request.app.state.engine) as db:
        job = db.get(Job, job_id)
        lecture_id = db.exec(select(Lecture.id).where(Lecture.job_id == job_id, Lecture.owner_id == owner)
                             .order_by(Lecture.id)).first()
        if job is None or not lecture_id:
            raise HTTPException(404, "Job not found.")
        view = JobView.model_validate(job)
        view.lecture_id = lecture_id
        link = db.get(YouTubeSource, job_id)
        if link:
            view.youtube = LinkedVideo(url=link.url, label=link.label)
        return view
