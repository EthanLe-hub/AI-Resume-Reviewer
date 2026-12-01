import pytest

import config


def test_env_int_uses_value_and_default(monkeypatch):
    monkeypatch.setenv("TEST_LIMIT", "12")
    assert config.env_int("TEST_LIMIT", 4) == 12

    monkeypatch.setenv("TEST_LIMIT", "invalid")
    assert config.env_int("TEST_LIMIT", 4) == 4


def test_require_supabase_config(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co/")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "service-key")
    assert config.require_supabase_config() == ("https://example.supabase.co", "service-key")

    monkeypatch.delenv("SUPABASE_URL")
    with pytest.raises(RuntimeError):
        config.require_supabase_config()


def test_frontend_origins(monkeypatch):
    monkeypatch.setenv("FRONTEND_ORIGINS", " http://localhost:5173, ,http://127.0.0.1:5173 ")
    assert config.frontend_origins() == ["http://localhost:5173", "http://127.0.0.1:5173"]
