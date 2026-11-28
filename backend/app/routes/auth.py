import re
import secrets
import time
from threading import Lock

import bcrypt
import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, SecretStr
from sqlalchemy import delete, inspect, text
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.models import Account, Lecture, LoginSession, SigningKey
from app.metering import scope

router = APIRouter(prefix="/api/auth")
COOKIE = "lecturelens_session"
LIFETIME = 7 * 24 * 3600
ORIGINS = ["http://127.0.0.1:3000", "http://localhost:3000"]
access_lock = Lock()
active_reads: dict[str, int] = {}
DUMMY_HASH = bcrypt.hashpw(secrets.token_bytes(32), bcrypt.gensalt())


def initialize(engine):
    with Session(engine) as db:
        db.execute(text("BEGIN IMMEDIATE"))
        columns = {field["name"] for field in inspect(db.connection()).get_columns("lecture")}
        # Existing notebooks have no verified owner. Only the local import command assigns them.
        for name, definition in [("owner_id", "TEXT REFERENCES account(id)"), ("created_at", "INTEGER DEFAULT 0"),
                                 ("subject", "TEXT DEFAULT ''"), ("favourite", "BOOLEAN DEFAULT 0"),
                                 ("tags_json", "TEXT DEFAULT '[]'")]:
            if name not in columns:
                db.execute(text(f"ALTER TABLE lecture ADD COLUMN {name} {definition}"))
        db.execute(text("CREATE INDEX IF NOT EXISTS ix_lecture_owner_id ON lecture(owner_id)"))
        key = db.get(SigningKey, 1)
        if key is None:
            key = SigningKey(id=1, secret=secrets.token_urlsafe(48))
            db.add(key)
        secret = key.secret
        db.execute(delete(LoginSession).where(LoginSession.expires <= int(time.time())))
        db.commit()
        return secret


class Credentials(BaseModel):
    email: str
    password: SecretStr


def values(body):
    email = body.email.strip().casefold()
    password = body.password.get_secret_value().encode()
    if len(email) > 254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise HTTPException(422, "Enter a valid email address.")
    if not 8 <= len(password) <= 72:
        raise HTTPException(422, "Use a password between 8 and 72 UTF-8 bytes.")
    return email, password


def start_session(db, account, request, response):
    now = int(time.time())
    session = LoginSession(owner_id=account.id, expires=now + LIFETIME)
    db.add(session)
    token = jwt.encode({"sub": account.id, "jti": session.id, "iat": now, "exp": session.expires},
                       request.app.state.signing_key, algorithm="HS256")
    db.commit()
    response.set_cookie(COOKIE, token, max_age=LIFETIME, path="/api", httponly=True,
                        secure=request.url.scheme == "https" or bool(request.app.state.settings.frontend_origin),
                        samesite="strict")
    return {"email": account.email}


@router.post("/signup", status_code=201)
def signup(body: Credentials, request: Request, response: Response):
    email, password = values(body)
    with Session(request.app.state.engine) as db:
        account = Account(email=email, password_hash=bcrypt.hashpw(password, bcrypt.gensalt()).decode())
        db.add(account)
        try:
            db.flush()
        except IntegrityError:
            raise HTTPException(409, "An account already uses this email.") from None
        return start_session(db, account, request, response)


@router.post("/login")
def login(body: Credentials, request: Request, response: Response):
    email, password = values(body)
    with Session(request.app.state.engine) as db:
        account = db.exec(select(Account).where(Account.email == email)).first()
        valid = bcrypt.checkpw(password, account.password_hash.encode() if account else DUMMY_HASH)
        if not valid or not account:
            raise HTTPException(401, "Email or password is incorrect.")
        return start_session(db, account, request, response)


def current_account(request: Request):
    try:
        claims = jwt.decode(request.cookies.get(COOKIE, ""), request.app.state.signing_key, algorithms=["HS256"],
                            options={"require": ["sub", "jti", "iat", "exp"]})
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Sign in to access your library.") from None
    with Session(request.app.state.engine) as db:
        session = db.get(LoginSession, claims["jti"])
        if not session or session.owner_id != claims["sub"] or session.expires <= int(time.time()):
            raise HTTPException(401, "Your session ended. Sign in again.")
        request.state.session_id = session.id
        ctx = scope.get()
        if ctx:
            ctx.owner = session.owner_id
        return session.owner_id


def owned_lecture(lecture_id: str, request: Request, owner: str = Depends(current_account)):
    with access_lock, Session(request.app.state.engine) as db:
        if not db.exec(select(Lecture.id).where(Lecture.id == lecture_id, Lecture.owner_id == owner)).first():
            raise HTTPException(404, "Lecture not found.")
        active_reads[lecture_id] = active_reads.get(lecture_id, 0) + 1
    try:
        yield
    finally:
        with access_lock:
            active_reads[lecture_id] -= 1
            if not active_reads[lecture_id]:
                del active_reads[lecture_id]


@router.get("/me")
def me(request: Request, owner: str = Depends(current_account)):
    with Session(request.app.state.engine) as db:
        return {"email": db.get(Account, owner).email}


@router.post("/logout")
def logout(request: Request, response: Response, owner: str = Depends(current_account)):
    with Session(request.app.state.engine) as db:
        db.execute(delete(LoginSession).where(LoginSession.id == request.state.session_id, LoginSession.owner_id == owner))
        db.commit()
    response.delete_cookie(COOKIE, path="/api", httponly=True, samesite="strict")
    return {"signed_out": True}
