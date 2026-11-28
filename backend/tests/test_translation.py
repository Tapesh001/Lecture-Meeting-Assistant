import json
from unittest.mock import patch

import pytest
from signed_client import OWNER, signed_client
from sqlmodel import Session

from app.ai.client import AIError
from app.ai.translation import LANGUAGES, Phrase, Translation, translate
from app.config import Settings
from app.db import open_database
from app.main import create_app
from app.models import Job, Lecture, Notebook, StudySet, Transcript
from app.pipeline.translation import translated_unit


@pytest.fixture
def api(tmp_path):
    settings = Settings(_env_file=None, upload_dir=tmp_path / "media", llm_model="offline", gemini_api_key="")
    engine = open_database(tmp_path / "test.db")
    with signed_client(create_app(settings, engine)) as client:
        with Session(engine) as db:
            db.add(Job(id="job", digest="x", source_path="voice.wav", status="done"))
            for key in ["one", "two"]:
                db.add(Lecture(owner_id=OWNER, id=key, job_id="job", title=key, type="meeting", language="auto"))
                db.add(Transcript(lecture_id=key, status="ready", revision=2, segments_json="[]"))
            sections = [dict(title="Summary", category="summary", line=1, source_revision=2,
                             points=["Use $v=d/t$ today."], actions=[]),
                        dict(title="Next steps", category="actions", line=1, source_revision=2, points=[],
                             actions=[dict(task="Send minutes", owner="Mira", deadline="Friday")])]
            db.add(Notebook(lecture_id="one", status="ready", revision=3, sections_json=json.dumps(sections)))
            db.add(StudySet(lecture_id="one", variant="quiz/10/hard", status="ready", source_revision=2,
                            content=json.dumps({"questions": [dict(question="Which unit?", options=["m", "s", "kg", "K"],
                                               answer=2, line=1, seconds=2.5, explanation="Mass.")]})))
            db.add(StudySet(lecture_id="one", variant="flashcards", status="ready", source_revision=2,
                            content=json.dumps({"cards": [dict(front="Mass?", back="Inertia.")]}), ratings='{"0":"known"}'))
            db.commit()
        yield client
    engine.dispose()


def tagged(settings, language, phrases):
    return [language + " " + s for s in phrases]


@pytest.mark.parametrize("language", LANGUAGES)
def test_notes_actions_and_original(api, language):
    base = "/api/lectures/one"
    original = api.get(base + "/notes").json()
    url = base + "/translation/notes"
    params = dict(revision=3, language=language)
    with patch("app.pipeline.translation.translate", side_effect=tagged) as model:
        rendered = api.post(url, params=params).json()
        assert rendered[0]["points"] == [language + " Use $v=d/t$ today."]
        assert rendered[1]["actions"][0] == dict(task=language + " Send minutes", owner="Mira", deadline=language + " Friday")
        assert rendered[0]["line"] == 1 and rendered[0]["category"] == "summary"
        assert api.post(url, params=params).json() == rendered and model.call_count == 2
        assert api.get(base + "/notes").json() == original


def test_source_revision_edits_scope_and_model_cache(api):
    url = "/api/lectures/one/translation/notes"
    params = dict(revision=3, language="ta")
    with patch("app.pipeline.translation.translate", side_effect=tagged) as model:
        assert api.post(url, params=params).status_code == 200
        assert api.post(url.replace("/one/", "/two/"), params=dict(params, revision=0)).json() == []
        assert api.post(url.replace("/one/", "/missing/"), params=params).status_code == 404
        assert api.post(url, params=dict(params, language="other")).status_code == 422
        with Session(api.app.state.engine) as db:
            book = db.get(Notebook, "one")
            sections = json.loads(book.sections_json)
            sections[0]["title"] = "Edited"
            book.sections_json = json.dumps(sections)
            book.revision += 1
            db.commit()
        assert api.post(url, params=params).status_code == 409
        params["revision"] = 4
        assert api.post(url, params=params).json()[0]["title"] == "ta Edited"
        assert model.call_count == 3
        api.app.state.settings.llm_model = "updated"
        assert api.post(url, params=params).status_code == 200 and model.call_count == 5


def test_quiz_variants_scoring_and_rated_deck(api):
    base = "/api/lectures/one"
    with patch("app.pipeline.translation.translate", side_effect=tagged):
        url = base + "/translation/quiz?language=mr&count=10&difficulty=hard&revision=2"
        question, = api.post(url).json()["questions"]
        assert (question["answer"], question["line"], question["seconds"]) == (2, 1, 2.5)
        assert question["options"] == ["mr m", "mr s", "mr kg", "mr K"]
        assert api.post(base + "/translation/quiz?language=mr&revision=0").json() == {"questions": []}
        assert api.post(base + "/translation/flashcards?language=bn&revision=2").json() == {
            "cards": [dict(front="bn Mass?", back="bn Inertia.")]}
        assert api.get(base + "/study/flashcards").json()["ratings"] == {"0": "known"}


def test_bad_quiz_is_retryable(api):
    url = "/api/lectures/one/translation/quiz?language=hi&revision=2&count=10&difficulty=hard"
    with patch("app.pipeline.translation.translate", side_effect=lambda s, l, p: ["same"] * len(p)):
        assert api.post(url).status_code == 503
    with patch("app.pipeline.translation.translate", side_effect=tagged):
        assert api.post(url).status_code == 200


def test_long_fields_slides_and_literal_content(api):
    settings, engine = api.app.state.settings, api.app.state.engine
    text = "Long phrase " * 1000 + "और" * 2200
    source = dict(points=[text + " `print(1)` $$a=b$$"], slides=[dict(id="a", seconds=1,
                  reading=dict(title="Axis", text="Time", bullets=["Time"], visual="Plot", formulas=["v=d/t"]))])
    with patch("app.pipeline.translation.translate", side_effect=lambda s, l, items: items) as provider:
        assert translated_unit(engine, settings, "te", source) == source
        for call in provider.call_args_list:
            items = call.args[2]
            assert max(map(len, items)) <= 2000 and sum(map(len, items)) <= 8000
            assert "v=d/t" not in items and all("print(1)" not in t for t in items)


def test_missing_key_then_retry(api):
    # A missing credential must never prevent the original notebook from loading.
    url = "/api/lectures/one/translation/notes?language=en&revision=3"
    res = api.post(url)
    assert res.status_code == 503 and "GEMINI_API_KEY" in res.json()["detail"]
    with patch("app.pipeline.translation.translate", side_effect=tagged):
        assert api.post(url).status_code == 200


def test_protected_spans_can_move_but_cannot_disappear(api):
    source = dict(points=["Use $x$ before `step()`."])
    engine, settings = api.app.state.engine, api.app.state.settings
    with patch("app.pipeline.translation.translate", return_value=["⟦0⟧"]):
        with pytest.raises(AIError, match="protected"):
            translated_unit(engine, settings, "hi", source)
    with patch("app.pipeline.translation.translate", return_value=["⟦1⟧ से पहले ⟦0⟧ का उपयोग करें।"]):
        result = translated_unit(engine, settings, "hi", source)
        assert result["points"] == ["`step()` से पहले $x$ का उपयोग करें।"]


def test_model_ids_prompt_and_validation():
    # Providers can return structured items out of order.
    settings = Settings(_env_file=None, llm_model="selected-model")
    with patch("app.ai.translation.structured") as sdk:
        sdk.return_value = Translation(phrases=[Phrase(id=1, text="दो"), Phrase(id=0, text="एक")])
        assert translate(settings, "hi", ["One", "Two"]) == ["एक", "दो"]
        _, model, role, prompt, schema = sdk.call_args.args
        assert model == "selected-model" and role == "LLM_MODEL" and schema is Translation
        assert "Hindi" in prompt and "technical terms in English" in prompt
        sdk.return_value = Translation(phrases=[Phrase(id=0, text="एक"), Phrase(id=0, text="दो")])
        with pytest.raises(AIError):
            translate(settings, "hi", ["One", "Two"])
