import json
from contextlib import closing
from unittest.mock import patch

import pypdfium2 as pdfium
import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.config import Settings
from app.db import open_database
from app.main import create_app
from app.models import Job, Lecture, Notebook, StudySet, Transcript
from signed_client import OWNER, signed_client

ROOT = "/api/lectures/one/export"
SECRET = "private transcript phrase"


@pytest.fixture
def api(tmp_path):
    engine = open_database(tmp_path / "export.db")
    settings = Settings(_env_file=None, upload_dir=tmp_path / "media", llm_model="offline", gemini_api_key="")
    with signed_client(create_app(settings, engine)) as client:
        with Session(engine) as db:
            db.add(Job(id="job", digest="job", source_path="", status="done"))
            for key in ["one", "empty"]:
                db.add(Lecture(id=key, owner_id=OWNER, job_id="job", title="Motion / गति", type="lecture", language="hi"))
            db.add(Transcript(lecture_id="one", status="ready", segments_json=json.dumps([
                dict(start_time=65, end_time=70, speaker="Mira", text=SECRET)])))
            sections = [dict(title="Overview", category="summary", line=1, points=["A **saved** point."], actions=[]),
                        dict(title="Velocity", category="formulas", line=1, points=["Use $v=d/t$."], actions=[])]
            db.add(Notebook(lecture_id="one", status="ready", sections_json=json.dumps(sections)))
            db.add(StudySet(lecture_id="one", variant="flashcards", status="ready",
                            content=json.dumps({"cards": [dict(front="Define velocity", back="Displacement per time.")]})))
            db.commit()
        yield client
    engine.dispose()


def selection(api, material="notes", **extra):
    body = dict(material=material, **extra)
    res = api.post(ROOT + "/preview", json=body)
    assert res.is_success, res.text
    return dict(body, version=res.json()["version"])


@pytest.mark.parametrize("kind,visible,absent", [
    ("summary", "saved point", "Velocity"), ("notes", "Velocity", SECRET),
    ("transcript", SECRET, "saved point"), ("flashcards", "Displacement per time.", SECRET)])
def test_formats_and_clipboard(api, kind, visible, absent):
    body = selection(api, kind)
    preview = api.post(ROOT + "/preview", json=body).json()
    plain = api.post(ROOT + "/download/txt", json=body)
    assert plain.text == preview["plain"] and visible in plain.text and absent not in plain.text
    md = api.post(ROOT + "/download/md", json=body)
    assert md.text.startswith("# ") and "attachment;" in md.headers["content-disposition"]
    if kind == "notes":
        assert "**saved**" in md.text and "$v=d/t$" in md.text and "01:05" in md.text
    if kind == "transcript":
        assert "01:05 · Mira" in plain.text


def test_pdf_readable(api):
    res = api.post(ROOT + "/download/pdf", json=selection(api))
    assert res.headers["content-type"] == "application/pdf" and res.content.startswith(b"%PDF")
    with pdfium.PdfDocument(res.content) as doc, closing(doc[0]) as page, closing(page.get_textpage()) as text:
        content = text.get_text_bounded()
        assert "Motion" in content and "Velocity" in content and "saved point" in content


def test_translated_cards_meeting_summary_and_empty(api):
    def substitute(settings, language, phrases):
        return ["हिन्दी " + p for p in phrases]
    with patch("app.pipeline.translation.translate", side_effect=substitute):
        body = selection(api, "flashcards", language="hi")
        assert "हिन्दी" in api.post(ROOT + "/download/txt", json=body).text
    other = ROOT.replace("one", "empty")
    empty = api.post(other + "/preview", json={"material": "summary"}).json()
    assert empty["document"]["blocks"] == [] and empty["plain"] == ""
    assert api.post(other + "/share", json=dict(material="summary", version=empty["version"])).status_code == 409
    with Session(api.app.state.engine) as db:
        db.get(Lecture, "one").type = "meeting"
        rows = [dict(title="Agreed", category="decisions", line=1, points=["Publish Friday"], actions=[]),
                dict(title="Follow up", category="actions", line=1, points=[],
                     actions=[dict(task="Review", owner="Mira", deadline="Thursday")])]
        db.get(Notebook, "one").sections_json = json.dumps(rows)
        db.commit()
    assert "Publish Friday" in api.post(ROOT + "/download/txt", json=selection(api, "summary")).text
    assert "Owner: Mira" in api.post(ROOT + "/download/txt", json=selection(api)).text


def test_snapshot_revocation_rotation_stale_and_access(api):
    preview = selection(api, "summary")
    first = api.post(ROOT + "/share", json=preview).json()
    assert len(first["token"]) == 43 and api.post(ROOT + "/share", json=preview).json() == first
    read = lambda token: api.post("/api/shared/read", json={"token": token})
    with Session(api.app.state.engine) as db:
        book = db.get(Notebook, "one")
        rows = json.loads(book.sections_json)
        rows[0]["points"] = ["New version"]
        book.sections_json = json.dumps(rows)
        db.commit()
    assert api.post(ROOT + "/download/txt", json=preview).status_code == 409
    assert "New version" not in read(first["token"]).text
    with TestClient(api.app) as guest:
        assert guest.get(ROOT + "/share").status_code == 401
        public = guest.post("/api/shared/read", json={"token": first["token"]})
        assert public.is_success and "no-store" in public.headers["cache-control"] and SECRET not in public.text
        assert set(public.json()) == {"title", "material", "language", "blocks"}
        assert guest.post("/api/auth/signup", json={"email": "guest@example.test", "password": "local-second-user"}).is_success
        assert guest.post(ROOT + "/preview", json=preview).status_code == 404
        assert guest.request("DELETE", ROOT + "/share", json={"token": first["token"]}).status_code == 404
    second = api.post(ROOT + "/share", json=dict(selection(api, "summary"), previous=first["token"])).json()
    assert second["token"] != first["token"] and read(first["token"]).status_code == 404
    assert api.request("DELETE", ROOT + "/share", json={"token": first["token"]}).status_code == 409
    assert api.request("DELETE", ROOT + "/share", json={"token": second["token"]}).is_success
    assert read(second["token"]).status_code == 404
    last = api.post(ROOT + "/share", json=selection(api)).json()
    assert api.delete("/api/library/one?confirm=true").is_success
    assert read(last["token"]).status_code == 404
