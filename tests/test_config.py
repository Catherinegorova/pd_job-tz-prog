from __future__ import annotations

import pytest

from app.config import ConfigError, load_settings


@pytest.fixture
def isolated_cwd(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_load_settings_reads_environment(isolated_cwd, monkeypatch):
    monkeypatch.setenv("BOT_TOKEN", "test-token")
    monkeypatch.setenv("RECORDS_URL", "http://localhost:8001/records.json")
    monkeypatch.setenv("DB_PATH", "custom/history.db")
    monkeypatch.setenv("API_PORT", "9000")
    monkeypatch.setenv("SOURCE_TIMEOUT", "2.5")
    monkeypatch.setenv("LOG_LEVEL", "debug")

    settings = load_settings()

    assert settings.bot_token == "test-token"
    assert settings.records_url == "http://localhost:8001/records.json"
    assert settings.db_path == "custom/history.db"
    assert settings.api_port == 9000
    assert settings.source_timeout == 2.5
    assert settings.log_level == "DEBUG"


@pytest.mark.parametrize(
    ("missing_var", "message"),
    [
        ("RECORDS_URL", "RECORDS_URL is required"),
        ("BOT_TOKEN", "BOT_TOKEN is required"),
    ],
)
def test_load_settings_requires_required_variables(
    isolated_cwd, monkeypatch, missing_var, message
):
    monkeypatch.setenv("BOT_TOKEN", "test-token")
    monkeypatch.setenv("RECORDS_URL", "http://localhost:8001/records.json")
    monkeypatch.delenv(missing_var, raising=False)

    with pytest.raises(ConfigError, match=message):
        load_settings()
