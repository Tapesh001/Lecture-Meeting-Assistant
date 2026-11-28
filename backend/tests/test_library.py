import json
from unittest.mock import patch

import bcrypt
import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.config import Settings
from app.ai.tags import Tags
from app.db import open_database
from app.main import create_app
from app.models import Account, Job, Lecture, Notebook, Transcript
from scripts.import_legacy_library import assign
from test_uploads import wav_bytes


@pytest.fixture
def api(tmp_path):
    settings = Settings(_env_file=None, upload_dir=tmp_path / "media", gemini_api_key="", fast_model="")
    engine = open_database(tmp_path / "accounts.db")
    with TestClient(create_app(settings, engine)) as client:
        yield client
    engine.dispose()


def credentials(name):
    return {"email": name + "@example.test", "password": "test-password-123"}


def signup(api, name):
    result = api.post("/api/auth/signup", json=credentials(name))
    assert result.status_code == 201
    return result


def upload(api, title):
    return api.post("/api/uploads", headers={"x-file-name": "test.wav", "x-title": title},
                    content=wav_bytes(.15)).json()


def test_authentication_lifecycle_and_origin(api):
    assert api.get("/api/library").status_code == 401
    assert api.post("/api/auth/signup", json=credentials("x"), headers={"Origin": "https://elsewhere.test"}).status_code == 403
    result = signup(api, "Reader")
    assert result.json()["email"] == "reader@example.test"
    assert "HttpOnly" in result.headers["set-cookie"] and "SameSite=strict" in result.headers["set-cookie"]
    assert api.post("/api/auth/signup", json=credentials("reader")).status_code == 409
    with Session(api.app.state.engine) as db:
        account = db.exec(select(Account)).one()
        assert bcrypt.checkpw(credentials("x")["password"].encode(), account.password_hash.encode())
    cookie = api.cookies.get("lecturelens_session")
    assert api.post("/api/auth/logout").is_success
    assert api.get("/api/auth/me", headers={"Cookie": "lecturelens_session=" + cookie}).status_code == 401
    assert api.post("/api/auth/login", json=dict(credentials("reader"), password="incorrect")).status_code == 401
    assert api.post("/api/auth/login", json=credentials("reader")).is_success


def test_private_library_and_shared_file_lifetime(api):
    signup(api, "first")
    one, copy = upload(api, "Biology"), upload(api, "Second title")
    lecture = one["lecture_id"]
    with Session(api.app.state.engine) as db:
        source = api.app.state.settings.upload_dir / db.get(Job, one["job_id"]).source_path
        db.add(Transcript(lecture_id=lecture, status="ready", segments_json=json.dumps([{"text": "Mitochondria"}])))
        db.add(Notebook(lecture_id=lecture, status="ready", sections_json=json.dumps([{"title": "Organelles"}])))
        db.commit()
    url = "/api/library/" + lecture
    assert api.patch(url, json=dict(subject="Science", favourite=True)).is_success
    with patch("app.routes.library.suggest", return_value=["Cells"]) as model:
        assert api.post(url + "/tags").json() == ["Cells"]
        assert api.post(url + "/tags").json() == ["Cells"] and model.call_count == 1
    for term in ["BIOLOGY", "mitochondria", "organelles"]:
        page = api.get("/api/library", params=dict(q=term, subject="Science", favourites=True, sort="title")).json()
        assert [row["id"] for row in page["lectures"]] == [lecture] and page["subjects"] == ["Science"]
    signup(api, "second")
    assert not api.get("/api/library").json()["lectures"]
    other = upload(api, "Biology")
    assert one["job_id"] != other["job_id"]
    for path in ["", "/media", "/notes", "/transcript", "/slides", "/study/quiz", "/chat", "/listen"]:
        assert api.get("/api/lectures/" + lecture + path).status_code == 404
    assert api.get("/api/jobs/" + one["job_id"]).status_code == 404
    assert api.patch(url, json=dict(favourite=False)).status_code == 404
    assert api.delete(url + "?confirm=true").status_code == 404
    assert api.post("/api/auth/login", json=credentials("first")).is_success
    assert api.delete(url).status_code == 409
    assert api.delete(url + "?confirm=true").is_success and source.is_file()
    assert api.get("/api/lectures/" + lecture).status_code == 404
    assert api.delete("/api/library/" + copy["lecture_id"] + "?confirm=true").is_success
    assert not source.parent.exists()
    assert api.post("/api/auth/login", json=credentials("second")).is_success
    assert api.get("/api/lectures/" + other["lecture_id"] + "/media").is_success


def test_local_legacy_import(api):
    with Session(api.app.state.engine) as db:
        db.add(Job(id="old", digest="old", source_path="", status="done"))
        db.add(Lecture(id="legacy", job_id="old", title="Legacy", language="en", type="lecture"))
        db.commit()
    signup(api, "owner")
    assert api.get("/api/lectures/legacy").status_code == 404
    assert assign(api.app.state.engine, "owner@example.test") == 1
    assert assign(api.app.state.engine, "owner@example.test") == 0
    assert api.get("/api/lectures/legacy").is_success


def test_upload_automatically_uses_configured_fast_model(api):
    from pydantic import SecretStr
    signup(api, "tags")
    api.app.state.settings.fast_model = "offline-fast"
    api.app.state.settings.gemini_api_key = SecretStr("offline")
    with patch("app.ai.tags.structured", return_value=Tags(tags=["Physics", "Motion", "Physics"])) as provider:
        upload(api, "Motion in one dimension")
        upload(api, "Motion in one dimension")
    assert provider.call_count == 1
    assert provider.call_args.args[1:3] == ("offline-fast", "FAST_MODEL")
    assert api.get("/api/library").json()["lectures"][0]["tags"] == ["Physics", "Motion"]
