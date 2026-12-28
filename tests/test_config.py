import pytest

from agentnet import config


@pytest.fixture(autouse=True)
def no_real_settings(monkeypatch, tmp_path):
    """Tests never read the real .env file."""
    monkeypatch.setattr(config, "ENV_FILE", tmp_path / "missing.env")
    for name in ("AI_PROVIDER", "AI_API_KEY", "AI_MODEL"):
        monkeypatch.setenv(name, "")


def test_saved_replies_are_the_default():
    assert config.load_config().provider == "saved"


def test_live_provider_needs_a_key(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "groq")
    with pytest.raises(ValueError, match="AI_API_KEY is empty"):
        config.load_config()


def test_unknown_provider_is_refused(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "something")
    with pytest.raises(ValueError, match="must be one of"):
        config.load_config()


def test_key_is_never_printed(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "Groq")
    monkeypatch.setenv("AI_API_KEY", "made-up-key")
    settings = config.load_config()
    assert settings.provider == "groq" and "made-up-key" not in repr(settings)
