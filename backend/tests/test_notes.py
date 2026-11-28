import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from unittest.mock import patch

import pytest
from signed_client import OWNER, signed_client
from google import genai
from sqlmodel import Session

from app.ai.client import AIError
from app.ai.notes import Action, Fact, GROUPS, Section, compose, summarize
from app.config import Settings
from app.db import open_database
from app.main import create_app
from app.models import Job, Lecture, Notebook, Transcript

ROWS = [{"speaker": "Asha", "start_time": 2, "end_time": 4, "text": "Speed is distance divided by time."},
        {"speaker": "Asha", "start_time": 5, "end_time": 7, "text": "I will measure distance tomorrow."}]
BASE = "/api/lectures/one/notes"


def sample(settings, kind, evidence, target=None):
    categories = [target["category"]] if target else list(GROUPS[kind])
    sections = []
    for category in categories:
        points = ["Speed depends on distance.", "Time matters.", "Asha will measure distance."] if category == "summary" else []
        actions = [Action(task="Measure distance", owner="Asha", deadline="tomorrow")] if category == "actions" else []
        section = Section(category=category, title="Updated" if target else category,
                          line=evidence[-1]["line"], points=points, actions=actions)
        sections.append(section)
    return sections


@pytest.fixture
def api(tmp_path):
    settings = Settings(_env_file=None, upload_dir=tmp_path / "media", fast_model="local-fast", llm_model="local-llm")
    engine = open_database(tmp_path / "test.db")
    with signed_client(create_app(settings, engine)) as client:
        with Session(engine) as db:
            db.add(Job(id="job", digest="test", source_path="audio.wav", status="done"))
            for name in ("one", "copy", "meeting"):
                db.add(Lecture(owner_id=OWNER, id=name, job_id="job", title=name, type="meeting" if name == "meeting" else "lecture", language="auto"))
                db.add(Transcript(lecture_id=name, status="ready", revision=1, segments_json=json.dumps(ROWS)))
            db.commit()
        yield client
    engine.dispose()


def test_cache_edits_conflicts_and_targeted_regeneration(api):
    with patch("app.pipeline.notes.compose", side_effect=sample) as provider, patch("app.pipeline.notes.summarize") as fast:
        assert api.post(BASE, json={"revision": 0}).status_code == 202
        first = api.get(BASE).json()
        assert first["revision"] == 1 and {s["category"] for s in first["sections"]} == set(GROUPS["lecture"])
        api.post("/api/lectures/copy/notes", json={"revision": 0})
        api.post(BASE, json={"revision": 1})
        provider.assert_called_once()
        fast.assert_not_called()
        edit = {"revision": 1, "section": 1, "title": "My correction", "points": ["$v=d/t$"], "actions": []}
        assert api.patch(BASE, json=edit).status_code == 200
        assert api.patch(BASE, json=edit).status_code == 409
        api.post(BASE, json={"revision": 2, "section": 2})
        last = api.get(BASE).json()
        assert last["sections"][1]["title"] == "My correction"
        assert last["sections"][2]["title"] == "Updated" and last["revision"] == 3
        assert provider.call_count == 2
        assert api.get("/api/lectures/copy/notes").json()["sections"] == first["sections"]


def test_meeting_mode_keeps_action_fields(api):
    url = "/api/lectures/meeting/notes"
    with patch("app.pipeline.notes.compose", side_effect=sample):
        api.post(url, json={"revision": 0})
    book = api.get(url).json()
    assert [s["category"] for s in book["sections"]] == list(GROUPS["meeting"])
    action = book["sections"][3]["actions"][0]
    assert action == {"task": "Measure distance", "owner": "Asha", "deadline": "tomorrow"}
    payload = {"section": 3, "revision": 1, "title": "Follow-up", "points": [], "actions": [{**action, "deadline": "Friday"}]}
    assert api.patch(url, json=payload).json()["sections"][3]["actions"][0]["deadline"] == "Friday"


def test_failed_regeneration_preserves_edits_and_source_versions(api):
    with patch("app.pipeline.notes.compose", side_effect=sample):
        api.post(BASE, json={"revision": 0})
    previous = api.get(BASE).json()
    api.patch("/api/lectures/one/transcript", json={"revision": 1, "index": 1, "text": "New evidence."})
    with patch("app.pipeline.notes.compose", side_effect=RuntimeError("private provider details")):
        api.post(BASE, json={"revision": 1})
    failed = api.get(BASE).json()
    assert failed["status"] == "failed" and failed["sections"] == previous["sections"]
    assert "private" not in failed["error"]
    with patch("app.pipeline.notes.compose", side_effect=sample):
        api.post(BASE, json={"revision": 1, "section": 1})
        updated = api.get(BASE).json()
        assert [s["source_revision"] for s in updated["sections"][:2]] == [1, 2]
        api.post(BASE, json={"revision": 2})
    assert all(s["source_revision"] == 2 for s in api.get(BASE).json()["sections"])


def test_chunking_fast_cache_and_bounded_reduce(api):
    long_rows = [dict(ROWS[0], text=("Distance " + str(i) + " ") * 800) for i in range(18)]
    with Session(api.app.state.engine) as db:
        transcript = db.get(Transcript, "one")
        transcript.segments_json = json.dumps(long_rows)
        db.commit()
    def digest(settings, kind, group):
        assert len(json.dumps(group, separators=(",", ":"))) <= 24000
        return [Fact(line=i, text="Distance discussed") for i in sorted({r["line"] for r in group})]
    with patch("app.pipeline.notes.summarize", side_effect=digest) as fast, patch("app.pipeline.notes.compose", side_effect=sample) as llm:
        api.post(BASE, json={"revision": 0})
        assert api.get(BASE).json()["status"] == "ready"
        calls = fast.call_count
        assert calls > 1
        assert {r["line"] for r in llm.call_args.args[2]} == set(range(1, 19))
        api.post(BASE, json={"revision": 1, "section": 0})
        assert fast.call_count == calls


@pytest.mark.parametrize("problem", ["citation", "summary", "category"])
def test_invalid_model_output_is_not_published(api, problem):
    def invalid(*args):
        result = sample(*args)
        if problem == "citation":
            result[0].line = 9000
        elif problem == "summary":
            result[0].points = ["One line"]
        else:
            result.pop()
        return result
    with patch("app.pipeline.notes.compose", side_effect=invalid):
        api.post(BASE, json={"revision": 0})
    book = api.get(BASE).json()
    assert book["status"] == "failed" and not book["sections"]


def test_empty_transcript_and_busy_requests(api):
    with Session(api.app.state.engine) as db:
        db.get(Transcript, "one").segments_json = "[]"
        db.commit()
    with patch("app.pipeline.notes.compose") as provider:
        assert api.post(BASE, json={"revision": 0}).status_code == 422
        assert api.get("/api/lectures/missing/notes").status_code == 404
        with Session(api.app.state.engine) as db:
            db.add(Notebook(lecture_id="one"))
            db.commit()
        assert api.post(BASE, json={"revision": 0}).status_code == 409
        provider.assert_not_called()
    with signed_client(create_app(api.app.state.settings, api.app.state.engine)) as new_app:
        assert new_app.get(BASE).json()["status"] == "failed"


def test_model_configuration_names():
    settings = Settings(_env_file=None, llm_model="", fast_model="")
    with pytest.raises(AIError, match="FAST_MODEL"):
        summarize(settings, "lecture", [])
    with pytest.raises(AIError, match="LLM_MODEL"):
        compose(settings, "lecture", [])


def test_native_sdk_serializes_both_schemas():
    requests = []
    responses = [{"facts": [{"line": 2, "text": "Distance"}]},
                 {"sections": [s.model_dump() for s in sample(None, "meeting", [{"line": 2}])]}]
    class Gemini(BaseHTTPRequestHandler):
        def do_POST(self):
            requests.append((self.path, json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
            result = {"candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": json.dumps(responses.pop(0))}]}}]}
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(result).encode())

        def log_message(self, *args):
            pass

    with HTTPServer(("127.0.0.1", 0), Gemini) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            settings = Settings(_env_file=None, fast_model="local-fast", llm_model="local-llm")
            def local_client(*args, **kwargs):
                return genai.Client(api_key="offline", http_options={"base_url": f"http://127.0.0.1:{server.server_port}"})
            with patch("app.ai.client.create_client", side_effect=local_client):
                facts = summarize(settings, "meeting", ROWS)
                assert compose(settings, "meeting", [f.model_dump() for f in facts])[3].actions[0].owner == "Asha"
        finally:
            server.shutdown()
            worker.join()
    assert "local-fast" in requests[0][0] and "local-llm" in requests[1][0]
    assert all(r["generationConfig"]["responseMimeType"] == "application/json" for _, r in requests)
