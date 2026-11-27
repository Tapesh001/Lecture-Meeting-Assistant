from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from google.genai import errors

from app.ai.client import AIError
from app.ai.llm import generate_fast_reply
from app.config import Settings
from app.db import open_database
from app.main import create_app
from scripts import smoke_fast_model


@pytest.fixture
def settings():
    # Explicit test values keep real credentials and .env out of these tests.
    return Settings(_env_file=None, gemini_api_key="AQ.test-only", fast_model="test-model")


def test_health_works_without_gemini(tmp_path):
    app = create_app(Settings(_env_file=None, upload_dir=tmp_path), open_database(tmp_path / "test.db"))
    with patch("app.ai.client.genai.Client") as sdk, TestClient(app) as browser:
        response = browser.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok", "service": "LectureLens"}
        sdk.assert_not_called()


def test_reads_model_roles_from_env_file(tmp_path, monkeypatch):
    roles = ["STT_MODEL", "LLM_MODEL", "FAST_MODEL", "VISION_MODEL", "TTS_MODEL"]
    lines = []
    for role in roles:
        monkeypatch.delenv(role, raising=False)
        lines.append(f"{role}=test-{role}")
    env = tmp_path / ".env"
    env.write_text("\n".join(lines), encoding="utf-8")
    config = Settings(_env_file=env)
    for role in roles:
        assert getattr(config, role.lower()) == f"test-{role}"


@pytest.mark.parametrize("field", ["fast_model", "gemini_api_key"])
def test_missing_settings_fail_before_network(field):
    values = {"fast_model": "test-model", "gemini_api_key": "AQ.test-only"}
    values[field] = " "
    with patch("app.ai.client.genai.Client") as sdk, pytest.raises(AIError, match=field.upper()):
        generate_fast_reply("Hello", Settings(_env_file=None, **values))
    sdk.assert_not_called()


def test_smoke_prints_model_reply_and_configures_retries(settings, capsys):
    with patch.object(smoke_fast_model, "Settings", return_value=settings), patch("app.ai.client.genai.Client") as sdk:
        client = sdk.return_value.__enter__.return_value
        client.models.generate_content.return_value.text = " Welcome! "
        assert smoke_fast_model.main() == 0
        assert capsys.readouterr().out == "Welcome!\n"
        assert sdk.call_args.kwargs["api_key"] == "AQ.test-only"
        retry = sdk.call_args.kwargs["http_options"].retry_options
        assert retry.attempts == 3 and retry.http_status_codes == [429]
        assert client.models.generate_content.call_args.kwargs["model"] == settings.fast_model


def test_empty_reply(settings):
    with patch("app.ai.client.genai.Client") as sdk:
        sdk.return_value.__enter__.return_value.models.generate_content.return_value.text = None
        with pytest.raises(AIError, match="no text"):
            generate_fast_reply("Hi", settings)


def test_quota_error_hides_raw_provider_message(settings):
    error = errors.ClientError(429, {"error": {"message": "private request details"}})
    with patch("app.ai.client.genai.Client") as sdk:
        sdk.return_value.__enter__.return_value.models.generate_content.side_effect = error
        with pytest.raises(AIError, match="quota") as result:
            generate_fast_reply("Hi", settings)
    assert "private" not in str(result.value)


def test_smoke_handles_unexpected_errors(capsys):
    with patch.object(smoke_fast_model, "generate_fast_reply", side_effect=RuntimeError("private")):
        assert smoke_fast_model.main() == 1
    output = capsys.readouterr()
    assert "Check your network" in output.err and "private" not in output.err
    assert output.out == ""
