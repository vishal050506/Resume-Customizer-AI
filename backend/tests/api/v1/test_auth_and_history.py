from io import BytesIO
from pathlib import Path

import fitz
from fastapi.testclient import TestClient

from app.api.deps import get_llm_client
from app.core.config import Settings
from app.main import create_app
from tests.api.v1.test_resumes import FakeLLMClient


def _make_pdf(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    data = bytes(doc.tobytes())
    doc.close()
    return data


def _isolated_settings(tmp_path: Path) -> Settings:
    db_path = tmp_path / "test_app.db"
    return Settings(
        database_url=f"sqlite:///{db_path}",
        jwt_secret_key="test-secret-key-for-unit-tests-only-12345",
        gemini_api_key="fake-key",
    )


def test_register_login_and_me(tmp_path: Path) -> None:
    app = create_app(app_settings=_isolated_settings(tmp_path))

    with TestClient(app) as client:
        reg = client.post(
            "/api/v1/auth/register",
            json={
                "email": "Vishal@Example.com",
                "full_name": "Vishal Verma",
                "password": "StrongPassword123",
            },
        )
        assert reg.status_code == 201
        token = reg.json()["access_token"]
        assert reg.json()["user"]["email"] == "vishal@example.com"

        dup = client.post(
            "/api/v1/auth/register",
            json={
                "email": "vishal@example.com",
                "full_name": "Vishal Verma",
                "password": "StrongPassword123",
            },
        )
        assert dup.status_code == 409

        bad_login = client.post(
            "/api/v1/auth/login",
            json={"email": "vishal@example.com", "password": "wrong"},
        )
        assert bad_login.status_code == 401

        login = client.post(
            "/api/v1/auth/login",
            json={"email": "vishal@example.com", "password": "StrongPassword123"},
        )
        assert login.status_code == 200

        unauth_me = client.get("/api/v1/auth/me")
        assert unauth_me.status_code == 401

        me = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert me.status_code == 200
        assert me.json()["full_name"] == "Vishal Verma"


def test_authenticated_customize_saves_and_deletes_history(tmp_path: Path) -> None:
    app = create_app(app_settings=_isolated_settings(tmp_path))
    app.dependency_overrides[get_llm_client] = lambda: FakeLLMClient()

    jd = (
        "Looking for a Senior Python Backend Developer experienced in FastAPI, "
        "SQLAlchemy, Docker, and cloud deployment."
    )
    resume_text = (
        "Alex Johnson\nalex@example.com\nSoftware Engineer with 4 years of Python, "
        "FastAPI, PostgreSQL, and Docker experience."
    )

    with TestClient(app) as client:
        reg = client.post(
            "/api/v1/auth/register",
            json={
                "email": "alex@example.com",
                "full_name": "Alex Johnson",
                "password": "StrongPassword123",
            },
        )
        headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

        custom = client.post(
            "/api/v1/resumes/customize",
            headers=headers,
            data={"job_description": jd, "tone": "professional"},
            files={
                "resume_file": (
                    "alex_resume.pdf",
                    BytesIO(_make_pdf(resume_text)),
                    "application/pdf",
                )
            },
        )
        assert custom.status_code == 200

        listing = client.get("/api/v1/history", headers=headers)
        assert listing.status_code == 200
        items = listing.json()
        assert len(items) == 1
        assert items[0]["filename"] == "alex_resume.pdf"
        assert items[0]["match_score"] == 84

        history_id = items[0]["id"]
        detail = client.get(f"/api/v1/history/{history_id}", headers=headers)
        assert detail.status_code == 200
        assert detail.json()["result"]["customized_resume"]["full_name"] == "Alex Johnson"

        deleted = client.delete(f"/api/v1/history/{history_id}", headers=headers)
        assert deleted.status_code == 204

        missing = client.get(f"/api/v1/history/{history_id}", headers=headers)
        assert missing.status_code == 404
