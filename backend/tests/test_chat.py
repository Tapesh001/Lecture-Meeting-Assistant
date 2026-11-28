import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from unittest.mock import patch
from uuid import uuid4

import pytest
from signed_client import OWNER, signed_client
from google import genai
from sqlmodel import Session

from app.ai.chat import Answer, SupportedPoint, answer, embed
from app.ai.client import AIError
from app.config import Settings
from app.db import open_database
from app.main import create_app
from app.models import ChatTurn, Job, Lecture, Notebook, Slide, SlideSource, Transcript
from app.pipeline.chat import Passage, top_matches

BASE = "/api/lectures/one/chat"
OTHER = "/api/lectures/two/chat"
ROWS = [{"speaker": "Asha", "text": "Welcome.", "start_time": 0},
        {"speaker": "Asha", "text": "Velocity depends on direction.", "start_time": 8.25}]


@pytest.fixture
def api(tmp_path):
    settings = Settings(_env_file=None, upload_dir=tmp_path / "media", llm_model="offline", embedding_model="embed-test")
    engine = open_database(tmp_path / "chat.db")
    with signed_client(create_app(settings, engine)) as client:
        with Session(engine) as db:
            db.add(Job(id="job", digest="test", source_path="source.wav", status="done"))
            for key in ("one", "two"):
                db.add(Lecture(owner_id=OWNER, id=key, job_id="job", title=key, type="lecture", language="en"))
            db.add(Transcript(lecture_id="one", status="ready", revision=1, segments_json=json.dumps(ROWS)))
            db.add(Transcript(lecture_id="two", status="ready", revision=1, segments_json=json.dumps([
                dict(ROWS[0], text="Private second recording.")])))
            db.add(Notebook(lecture_id="one", revision=1, status="ready", sections_json=json.dumps([
                {"title": "Units", "line": 2, "points": ["Metres per second."], "actions": []}])))
            db.add(SlideSource(id="deck", lecture_id="one", digest="deck", path="deck.pdf", kind="deck",
                               name="Motion", status="ready"))
            db.add(Slide(id="frame", source_id="deck", number=1, path="frame.jpg", analysis=json.dumps({
                "title": "Axes", "text": "Time on the x-axis.", "visual": "", "bullets": [], "formulas": []})))
            db.commit()
        yield client
    engine.dispose()


def ask(api, question="What determines velocity?", url=BASE, key=None):
    return api.post(url, json={"request_id": key or str(uuid4()), "question": question})


def vectors(settings, texts):
    return [[1.0, 0.0] for _ in texts]


def supported(settings, question, history, sources):
    points = []
    for source in sources:
        for phrase in ["Velocity depends on direction.", "Metres per second.", "Time on the x-axis."]:
            if phrase in source["text"]:
                points.append(SupportedPoint(answer=phrase, source=source["id"], quote=phrase))
    return Answer(points=points)


def test_scoped_sources_citations_cache_and_history(api):
    with patch("app.pipeline.chat.embed", side_effect=vectors) as encoder, patch("app.pipeline.chat.answer", side_effect=supported) as llm:
        key = str(uuid4())
        assert ask(api, key=key).status_code == 202
        assert ask(api, key=key).status_code == 202
        assert ask(api, "Different request", key=key).status_code == 409
        turn, = api.get(BASE).json()
        assert turn["status"] == "answered"
        cites = {p["citation"]["label"]: p["citation"] for p in turn["points"]}
        assert cites["Transcript"]["seconds"] == 8.25 and cites["Notes · Units"]["seconds"] == 8.25
        assert cites["Motion · slide 1"]["seconds"] is None and cites["Motion · slide 1"]["slide_id"] == "frame"
        assert encoder.call_count == 2 and llm.call_count == 1
        ask(api, "Can you expand on that?")
        assert encoder.call_count == 3
        assert llm.call_args.args[2][0]["question"] == turn["question"]
        assert "Private second" not in str(llm.call_args.args[3])
        assert api.get(OTHER).json() == []
        assert api.post(OTHER + f"/{turn['id']}/general").status_code == 404


def test_edited_text_replaces_old_retrieval_and_history_keeps_quoted_evidence(api):
    with patch("app.pipeline.chat.embed", side_effect=vectors) as encoder, patch("app.pipeline.chat.answer", side_effect=supported) as llm:
        ask(api)
        with Session(api.app.state.engine) as db:
            row = db.get(Transcript, "one")
            row.segments_json = json.dumps([dict(ROWS[0], text="An updated definition.")])
            row.revision += 1
            db.get(Slide, "frame").seconds = 12
            db.commit()
        ask(api)
        batches = [call.args[1] for call in encoder.call_args_list if call.args[1][0].startswith("title:")]
        assert list(map(len, batches)) == [3, 1]
        assert "updated definition" in batches[1][0]
        assert "Velocity depends" not in str(llm.call_args.args[3])
        first, second = api.get(BASE).json()
        assert any(p["citation"]["quote"] == "Velocity depends on direction." for p in first["points"])
        assert any(p["citation"]["seconds"] == 12 for p in second["points"])


def test_rank_only_top_matches(api):
    docs = [Passage(str(i), [(i, f"Section {i}")]) for i in range(9)]
    def directional(settings, texts):
        return [[1.0, 0.0] if t.startswith("task:") or t.endswith("8") else [0.0, 1.0] for t in texts]
    with patch("app.pipeline.chat.embed", side_effect=directional):
        result = top_matches(api.app.state.engine, api.app.state.settings, docs, "Relevant?", [])
    assert result[0] == docs[8] and len(result) == 6


def test_missing_answer_requires_explicit_general_request(api):
    with patch("app.pipeline.chat.embed", side_effect=vectors), patch("app.pipeline.chat.answer", return_value=Answer(points=[])), \
            patch("app.pipeline.chat.general_explanation", return_value="A general answer.") as general:
        ask(api)
        item, = api.get(BASE).json()
        assert item["status"] == "missing" and item["points"] == [] and item["general"] is None
        general.assert_not_called()
        path = BASE + f"/{item['id']}/general"
        assert api.post(path).status_code == 202
        assert api.post(path).json()["general"] == "A general answer."
        assert api.get(BASE).json()[0]["points"] == []
        general.assert_called_once()


@pytest.mark.parametrize("source,quote", [(27, "Welcome."), (1, "A fabricated sentence.")])
def test_rejects_unverified_references_and_allows_retry(api, source, quote):
    invalid = Answer(points=[SupportedPoint(source=source, answer="Claim.", quote=quote)])
    with patch("app.pipeline.chat.embed", side_effect=vectors), patch("app.pipeline.chat.answer", return_value=invalid):
        ask(api)
    item, = api.get(BASE).json()
    assert item["status"] == "failed" and not item["points"]
    with patch("app.pipeline.chat.embed", side_effect=vectors), patch("app.pipeline.chat.answer", side_effect=supported):
        api.post(BASE + f"/{item['id']}/retry")
    assert api.get(BASE).json()[0]["status"] == "answered"


def test_restart_and_empty_lecture(api):
    with Session(api.app.state.engine) as db:
        db.add(ChatTurn(lecture_id="one", question="Interrupted?", request_id=str(uuid4())))
        db.delete(db.get(Transcript, "two"))
        db.commit()
    assert ask(api).status_code == 409
    with signed_client(create_app(api.app.state.settings, api.app.state.engine)) as restarted:
        assert restarted.get(BASE).json()[0]["status"] == "failed"
        with patch("app.pipeline.chat.embed") as encoder:
            ask(restarted, url=OTHER)
            assert restarted.get(OTHER).json()[0]["status"] == "missing"
            encoder.assert_not_called()
    assert ask(api, " ").status_code == 422
    assert ask(api, url=BASE.replace("one", "absent")).status_code == 404


def test_malformed_vectors_and_settings():
    settings = Settings(_env_file=None, embedding_model=" ")
    with pytest.raises(AIError, match="EMBEDDING_MODEL"):
        embed(settings, ["q"])
    settings.embedding_model = "test"
    with patch("app.ai.chat.create_client") as factory:
        sdk = factory.return_value.__enter__.return_value
        sdk.models.embed_content.return_value.embeddings = []
        with pytest.raises(AIError, match="incomplete embeddings"):
            embed(settings, ["q"])


def test_sdk_embedding_batch_and_grounded_answer_wire_format():
    calls = []
    class Provider(BaseHTTPRequestHandler):
        def do_POST(self):
            calls.append((self.path, json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
            if "batchEmbedContents" in self.path:
                response = {"embeddings": [{"values": [3, 4]}, {"values": [0, 2]}]}
            else:
                response = {"candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": '{"points":[]}'}]}}]}
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(response).encode())

        def log_message(self, *args):
            pass
    with HTTPServer(("127.0.0.1", 0), Provider) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            settings = Settings(_env_file=None, llm_model="local-text", embedding_model="local-embedding")
            def local_sdk(*args, **kwargs):
                return genai.Client(api_key="offline", http_options={"base_url": f"http://127.0.0.1:{server.server_port}"})
            with patch("app.ai.chat.create_client", side_effect=local_sdk), patch("app.ai.client.create_client", side_effect=local_sdk):
                assert embed(settings, ["alpha", "beta"]) == [[0.6, 0.8], [0.0, 1.0]]
                assert answer(settings, "Why?", [], []).points == []
        finally:
            server.shutdown()
            worker.join()
    assert [r["content"]["parts"][0]["text"] for r in calls[0][1]["requests"]] == ["alpha", "beta"]
    assert "local-text" in calls[1][0]
