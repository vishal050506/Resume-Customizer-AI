from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_app_settings
from app.core.config import Settings
from app.main import create_app


@pytest.fixture
def test_settings() -> Settings:
    """Provide isolated test settings."""
    return Settings(
        app_name="Resume Customizer API",
        app_version="0.1.0",
        environment="development",
        debug=True,
    )


@pytest.fixture
def client(test_settings: Settings) -> Iterator[TestClient]:
    """Provide a FastAPI TestClient with overridden settings."""
    application = create_app(app_settings=test_settings)
    application.dependency_overrides[get_app_settings] = lambda: test_settings
    with TestClient(application) as test_client:
        yield test_client
