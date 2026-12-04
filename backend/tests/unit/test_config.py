from app.core.config import Settings, get_settings


def test_default_settings() -> None:
    settings = Settings()
    assert settings.api_v1_prefix == "/api/v1"
    assert settings.environment == "development"
    assert "http://localhost:3000" in settings.cors_origins


def test_get_settings_is_cached() -> None:
    get_settings.cache_clear()
    first = get_settings()
    second = get_settings()
    assert first is second
