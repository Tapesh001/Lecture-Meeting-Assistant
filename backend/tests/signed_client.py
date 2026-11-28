from contextlib import contextmanager

import bcrypt
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.models import Account

OWNER = "fixture-owner"
PASSWORD = "local-fixture-password"
HASH = bcrypt.hashpw(PASSWORD.encode(), bcrypt.gensalt(rounds=4)).decode()


@contextmanager
def signed_client(app):
    with TestClient(app) as client:
        with Session(app.state.engine) as db:
            if not db.get(Account, OWNER):
                db.add(Account(id=OWNER, email="fixture@example.test", password_hash=HASH))
                db.commit()
        assert client.post("/api/auth/login", json={"email": "fixture@example.test", "password": PASSWORD}).is_success
        yield client
