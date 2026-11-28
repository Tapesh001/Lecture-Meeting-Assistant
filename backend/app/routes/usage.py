import time

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import delete, func, text
from sqlmodel import Session, select

from app.models import Job, Lecture, UploadAttempt, UsageTotals
from app.routes.auth import current_account

router = APIRouter()


def limit_upload(request: Request, owner: str = Depends(current_account)):
    now = int(time.time())
    limit = request.app.state.settings.uploads_per_hour
    with Session(request.app.state.engine) as db:
        db.execute(text("BEGIN IMMEDIATE"))
        db.execute(delete(UploadAttempt).where(UploadAttempt.at <= now - 3600))
        count, oldest = db.execute(select(func.count(), func.min(UploadAttempt.at))
                                   .where(UploadAttempt.owner_id == owner)).one()
        if count >= limit:
            raise HTTPException(429, "Hourly upload limit reached. Try again after the window resets.",
                                headers={"Retry-After": str(max(1, oldest + 3600 - now))})
        db.add(UploadAttempt(owner_id=owner, at=now))
        db.commit()


@router.get("/api/usage")
def usage(request: Request, owner: str = Depends(current_account)):
    with Session(request.app.state.engine) as db:
        jobs = select(Lecture.job_id).where(Lecture.owner_id == owner)
        seconds = db.exec(select(func.sum(Job.duration_seconds)).where(Job.id.in_(jobs), Job.status == "done")).one() or 0
        totals = db.get(UsageTotals, owner)
        attempts = db.exec(select(func.count()).select_from(UploadAttempt).where(
            UploadAttempt.owner_id == owner, UploadAttempt.at > int(time.time()) - 3600)).one()
        return {"minutes_processed": round((seconds + (totals.archived_seconds if totals else 0)) / 60, 2),
                "api_calls": totals.api_calls if totals else 0, "uploads_last_hour": attempts,
                "uploads_per_hour": request.app.state.settings.uploads_per_hour}
