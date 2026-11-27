from fastapi import APIRouter, HTTPException, Request
from sqlmodel import Session

from app.models import Job, Lecture, LectureView

router = APIRouter()


@router.get("/api/lectures/{lecture_id}", response_model=LectureView)
def get_lecture(lecture_id: str, request: Request):
    with Session(request.app.state.engine) as db:
        lecture = db.get(Lecture, lecture_id)
        if lecture is None:
            raise HTTPException(404, "Lecture not found.")
        job = db.get(Job, lecture.job_id)
        return LectureView(**lecture.model_dump(), status=job.status,
                           duration_seconds=job.duration_seconds)
