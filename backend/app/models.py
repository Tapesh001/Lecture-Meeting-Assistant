import time
from uuid import uuid4

from sqlalchemy import UniqueConstraint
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
    owner_id: str | None = Field(default=None, foreign_key="account.id", index=True)
    created_at: int = Field(default_factory=lambda: int(time.time()))
    subject: str = ""
    favourite: bool = False
    tags_json: str = "[]"


class Account(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    email: str = Field(unique=True, index=True)
    password_hash: str


class LoginSession(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    owner_id: str = Field(foreign_key="account.id", index=True)
    expires: int


class UsageTotals(SQLModel, table=True):
    owner_id: str = Field(primary_key=True, foreign_key="account.id")
    api_calls: int = 0
    archived_seconds: float = 0


class UploadAttempt(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    owner_id: str = Field(index=True)
    at: int = Field(index=True)


class SigningKey(SQLModel, table=True):
    id: int = Field(primary_key=True)
    secret: str


class PendingRemoval(SQLModel, table=True):
    path: str = Field(primary_key=True)


class SharedExport(SQLModel, table=True):
    lecture_id: str = Field(foreign_key="lecture.id", primary_key=True)
    token: str = Field(unique=True, index=True)
    version: str
    snapshot: str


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


class Transcript(SQLModel, table=True):
    lecture_id: str = Field(foreign_key="lecture.id", primary_key=True)
    status: str = "working"
    error: str | None = None
    segments_json: str = "[]"
    revision: int = 0


class TranscribedChunk(SQLModel, table=True):
    job_id: str = Field(foreign_key="job.id", primary_key=True)
    language: str = Field(primary_key=True)
    model: str = Field(primary_key=True)
    window: str = Field(primary_key=True)
    segments_json: str


class LinkedVideo(SQLModel):
    url: str
    label: str | None


class SlideSource(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("lecture_id", "digest"),)
    id: str = Field(default_factory=new_id, primary_key=True)
    lecture_id: str = Field(foreign_key="lecture.id", index=True)
    digest: str
    kind: str
    name: str
    path: str
    status: str = "working"
    error: str | None = None


class Slide(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    source_id: str = Field(foreign_key="slidesource.id", index=True)
    number: int
    seconds: float | None = None
    path: str
    analysis: str | None = None


class Notebook(SQLModel, table=True):
    lecture_id: str = Field(foreign_key="lecture.id", primary_key=True)
    status: str = "working"
    revision: int = 0
    sections_json: str = "[]"
    error: str | None = None


class NoteCache(SQLModel, table=True):
    digest: str = Field(primary_key=True)
    result: str


class StudySet(SQLModel, table=True):
    lecture_id: str = Field(foreign_key="lecture.id", primary_key=True)
    variant: str = Field(primary_key=True)
    status: str = "working"
    source_revision: int = 0
    content: str | None = None
    ratings: str = "{}"
    error: str | None = None


class JobView(SQLModel):
    id: str
    status: str
    step: str
    percent: int
    error: str | None
    duration_seconds: float | None
    chunk_count: int
    lecture_id: str | None = None
    youtube: LinkedVideo | None = None


class ChatEmbedding(SQLModel, table=True):
    digest: str = Field(primary_key=True)
    vector_json: str


class ChatTurn(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("lecture_id", "request_id"),)
    id: int | None = Field(default=None, primary_key=True)
    lecture_id: str = Field(foreign_key="lecture.id", index=True)
    request_id: str
    question: str
    status: str = "working"
    passages_json: str = "[]"
    general: str | None = None
    error: str | None = None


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
