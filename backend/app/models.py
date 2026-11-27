from uuid import uuid4

from sqlmodel import Field, SQLModel


def new_id() -> str:
    return uuid4().hex


class Job(SQLModel, table=True):
    # Identical recordings share one processing job and one set of files.
    id: str = Field(default_factory=new_id, primary_key=True)
    digest: str = Field(unique=True, index=True)
    source_path: str
    audio_path: str | None = None
    status: str = "queued"
    step: str = "Queued"
    percent: int = 0
    error: str | None = None
    duration_seconds: float | None = None
    chunk_count: int = 0


class Lecture(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    job_id: str = Field(foreign_key="job.id", index=True)
    title: str
    type: str
    language: str


class AudioChunk(SQLModel, table=True):
    job_id: str = Field(foreign_key="job.id", primary_key=True)
    number: int = Field(primary_key=True)
    path: str
    start_seconds: float
    end_seconds: float


class YouTubeSource(SQLModel, table=True):
    # A separate table keeps existing local-file jobs compatible without a migration.
    job_id: str = Field(foreign_key="job.id", primary_key=True)
    url: str
    label: str | None = None


class LinkedVideo(SQLModel):
    url: str
    label: str | None


class JobView(SQLModel):
    id: str
    status: str
    step: str
    percent: int
    error: str | None
    duration_seconds: float | None
    chunk_count: int
    youtube: LinkedVideo | None = None


class UploadReceipt(SQLModel):
    lecture_id: str
    job_id: str
    reused: bool


class LectureView(SQLModel):
    id: str
    title: str
    type: str
    language: str
    job_id: str
    status: str
    duration_seconds: float | None
