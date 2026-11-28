import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from unittest.mock import patch

import pytest
from signed_client import OWNER, signed_client
from google import genai
from sqlmodel import Session

from app.ai.study import Card, Deck, Exam, ExamQuestion, MindMap, Question, Quiz, Subtopic, Topic, generate_material
from app.config import Settings
from app.db import open_database
from app.main import create_app
from app.models import Job, Lecture, StudySet, Transcript

BASE = "/api/lectures/one/study/"
ROWS = [{"speaker": "Asha", "text": "Speed equals distance divided by time.", "start_time": 2.5, "end_time": 4}]


def sample(settings, tool, evidence, count, difficulty):
    if tool == "quiz":
        return Quiz(questions=[Question(question=f"Question {i + 1}?", options=["Speed", "Time", "Length", "Area"],
                                        answer=0, explanation="Divide distance by time.", line=1) for i in range(count)])
    if tool == "flashcards":
        return Deck(cards=[Card(front="How do you calculate speed?", back="Distance divided by time."),
                           Card(front="SI unit?", back="Metres per second.")])
    if tool == "exam":
        return Exam(questions=[ExamQuestion(marks=m, question="Explain speed.", model_answer="Distance over time.")
                               for m in (2, 5, 10)])
    return MindMap(title="Motion", topics=[Topic(title="Speed", subtopics=[Subtopic(title="Units", details=["m/s"])])])


@pytest.fixture
def api(tmp_path):
    engine = open_database(tmp_path / "study.db")
    settings = Settings(_env_file=None, upload_dir=tmp_path / "media", llm_model="offline")
    with signed_client(create_app(settings, engine)) as client:
        with Session(engine) as db:
            db.add(Job(id="job", digest="offline", source_path="recording.wav", status="done"))
            for name in ("one", "two"):
                db.add(Lecture(owner_id=OWNER, id=name, title=name, type="lecture", language="en", job_id="job"))
                db.add(Transcript(lecture_id=name, status="ready", revision=1, segments_json=json.dumps(ROWS)))
            db.commit()
        yield client
    engine.dispose()


@pytest.mark.parametrize("count,level", [(5, "easy"), (10, "medium"), (20, "hard")])
def test_quiz_variants_cache_and_recording_times(api, count, level):
    url = BASE + f"quiz?count={count}&difficulty={level}"
    with patch("app.pipeline.study.generate_material", side_effect=sample) as ai:
        assert api.post(url).status_code == 202
        quiz = api.get(url).json()
        assert quiz["status"] == "ready" and len(quiz["material"]["questions"]) == count
        assert ai.call_args.args[-2:] == (count, level)
        assert quiz["material"]["questions"][0]["seconds"] == 2.5
        # Identical text can be taught at a different moment in another recording.
        with Session(api.app.state.engine) as db:
            db.get(Transcript, "two").segments_json = json.dumps([dict(ROWS[0], start_time=10)])
            db.commit()
        other = url.replace("/one/", "/two/")
        api.post(other)
        api.post(url)
        ai.assert_called_once()
        assert api.get(other).json()["material"]["questions"][0]["seconds"] == 10
        assert api.get(BASE + "quiz?difficulty=" + ("easy" if level == "hard" else "hard")).json()["status"] == "idle"


def test_progress_revision_and_lecture_isolation(api):
    url = BASE + "flashcards"
    with patch("app.pipeline.study.generate_material", side_effect=sample):
        api.post(url)
        vote = {"source_revision": 1, "card": 0, "rating": "known"}
        assert api.patch(url, json=vote).json()["ratings"] == {"0": "known"}
        assert api.patch(url, json={**vote, "card": 20}).status_code == 404
        api.post(url.replace("/one/", "/two/"))
        assert api.get(url.replace("/one/", "/two/")).json()["ratings"] == {}
        api.patch("/api/lectures/one/transcript", json={"revision": 1, "index": 0, "text": "Speed is distance over time."})
        api.post(url)
        assert api.get(url).json()["source_revision"] == 2
        assert api.get(url).json()["ratings"] == {"0": "known"}
        assert api.patch(url, json=vote).status_code == 409
        assert api.patch(url, json={**vote, "source_revision": 2, "rating": None}).json()["ratings"] == {}


@pytest.mark.parametrize("issue", ["size", "citation", "band", "repeat"])
def test_invalid_generations_recover(api, issue):
    tool = "exam" if issue == "band" else "quiz"
    def invalid(*args):
        result = sample(*args)
        if issue in ("size", "band"):
            result.questions.pop()
        elif issue == "citation":
            result.questions[0].line = 500
        else:
            result.questions[1].question = result.questions[0].question
        return result
    with patch("app.pipeline.study.generate_material", side_effect=invalid):
        api.post(BASE + tool)
    state = api.get(BASE + tool).json()
    assert state["status"] == "failed" and state["material"] is None
    with patch("app.pipeline.study.generate_material", side_effect=sample):
        api.post(BASE + tool)
    assert api.get(BASE + tool).json()["status"] == "ready"


def test_empty_transcript_and_invalid_options(api):
    with Session(api.app.state.engine) as db:
        db.get(Transcript, "one").segments_json = "[]"
        db.commit()
    with patch("app.pipeline.study.generate_material") as ai:
        assert api.post(BASE + "quiz?count=7").status_code == 422
        assert api.post(BASE + "quiz?difficulty=unknown").status_code == 422
        assert api.post(BASE + "map").status_code == 422
        assert api.post(BASE.replace("/one/", "/missing/") + "exam").status_code == 404
        ai.assert_not_called()


def test_restart_recovers_working_set(api):
    url = BASE + "map"
    with Session(api.app.state.engine) as db:
        db.add(StudySet(lecture_id="one", variant="map"))
        db.commit()
    with patch("app.pipeline.study.generate_material") as ai:
        assert api.post(url).json()["status"] == "working"
        ai.assert_not_called()
    with signed_client(create_app(api.app.state.settings, api.app.state.engine)) as restarted:
        assert restarted.get(url).json()["status"] == "failed"
        with patch("app.pipeline.study.generate_material", side_effect=sample):
            restarted.post(url)
        assert restarted.get(url).json()["material"]["topics"][0]["subtopics"][0]["details"] == ["m/s"]


def test_native_sdk_all_four_study_schemas():
    kinds = ["quiz", "flashcards", "exam", "map"]
    replies = [sample(None, k, [], 5, "easy").model_dump_json() for k in kinds]
    sent = []
    class Provider(BaseHTTPRequestHandler):
        def do_POST(self):
            sent.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            result = {"candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": replies.pop(0)}]}}]}
            self.wfile.write(json.dumps(result).encode())

        def log_message(self, *args):
            pass
    with HTTPServer(("127.0.0.1", 0), Provider) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            def local_client(*args, **kwargs):
                return genai.Client(api_key="offline", http_options={"base_url": f"http://127.0.0.1:{server.server_port}"})
            with patch("app.ai.client.create_client", side_effect=local_client):
                for kind in kinds:
                    assert generate_material(Settings(_env_file=None, llm_model="local-test"), kind,
                                             [{"line": 1, "text": ROWS[0]["text"]}], 5, "easy") == sample(None, kind, [], 5, "easy")
        finally:
            server.shutdown()
            worker.join()
    assert len(sent) == 4 and all(r["generationConfig"]["responseMimeType"] == "application/json" for r in sent)
