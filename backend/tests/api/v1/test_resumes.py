from collections.abc import AsyncIterator
from io import BytesIO
from typing import TypeVar

import fitz
from docx import Document
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.api.deps import get_llm_client
from app.core.config import Settings
from app.core.exceptions import LLMServiceError
from app.main import create_app
from app.schemas.resume import (
    CoverLetterLLMResult,
    CustomizedResumeContent,
    EducationItem,
    ExperienceItem,
    LLMCustomizationResult,
    ResumeAnalysis,
)

TModel = TypeVar("TModel", bound=BaseModel)


class FakeLLMClient:
    """Deterministic fake LLM client for API integration tests."""

    def __init__(self, *, should_fail: bool = False, valid_resume: bool = True) -> None:
        self._should_fail = should_fail
        self._valid_resume = valid_resume
        self.received_file_bytes: bytes | None = None

    @property
    def model_name(self) -> str:
        return "gemini-3.5-flash"

    async def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_schema: type[TModel],
        file_bytes: bytes | None = None,
        file_mime_type: str | None = None,
    ) -> TModel:
        self.received_file_bytes = file_bytes
        if self._should_fail:
            raise LLMServiceError("Upstream Gemini service unavailable")

        if response_schema is LLMCustomizationResult:
            result = LLMCustomizationResult(
                is_valid_resume=self._valid_resume,
                rejection_reason=(
                    ""
                    if self._valid_resume
                    else "The uploaded file appears to be discussion notes rather than a resume."
                ),
                extracted_resume_text=(
                    "Alex Johnson\nalex@example.com\nSoftware Engineer with Python and FastAPI."
                    if file_bytes is not None and self._valid_resume
                    else ""
                ),
                customized_resume=CustomizedResumeContent(
                    full_name="Alex Johnson",
                    contact_info="alex@example.com",
                    summary="Python & FastAPI Engineer aligned with cloud API delivery.",
                    skills=["Python", "FastAPI", "Docker", "PostgreSQL"],
                    experience=[
                        ExperienceItem(
                            role="Software Engineer",
                            company="Acme Corp",
                            duration="2021 - Present",
                            bullets=["Designed RESTful FastAPI endpoints and automated tests."],
                        )
                    ],
                    education=[
                        EducationItem(
                            degree="B.S. Computer Science",
                            institution="Tech University",
                            year="2021",
                        )
                    ],
                ),
                analysis=ResumeAnalysis(
                    match_score=84,
                    ats_score=91,
                    match_summary="Strong backend alignment with Python and FastAPI.",
                    matched_keywords=["Python", "FastAPI", "REST API"],
                    missing_keywords=["Kubernetes"],
                    ats_recommendations=["Add quantified latency metrics where truthful."],
                    change_highlights=["Aligned summary and reordered FastAPI bullets."],
                ),
            )
            return response_schema.model_validate(result.model_dump())

        if response_schema is CoverLetterLLMResult:
            cover = CoverLetterLLMResult(
                subject_line="Application for Backend Engineer — Alex Johnson",
                cover_letter="Dear Hiring Manager,\n\nI am excited to apply...",
                key_talking_points=["FastAPI expertise", "Production API ownership"],
            )
            return response_schema.model_validate(cover.model_dump())

        raise AssertionError(f"Unexpected schema: {response_schema}")

    async def generate_structured_stream(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_schema: type[TModel],
        file_bytes: bytes | None = None,
        file_mime_type: str | None = None,
    ) -> AsyncIterator[tuple[str, TModel | None]]:
        if self._should_fail:
            raise LLMServiceError("Upstream Gemini service unavailable")

        yield ('{"customized_resume":', None)
        yield (' {"full_name": "Alex Johnson"}}', None)
        result = await self.generate_structured(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_schema=response_schema,
            file_bytes=file_bytes,
            file_mime_type=file_mime_type,
        )
        yield ("", result)


def _make_pdf(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    data = bytes(doc.tobytes())
    doc.close()
    return data


def _make_docx(text: str) -> bytes:
    doc = Document()
    doc.add_paragraph(text)
    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()


_SAMPLE_JD = (
    "We are seeking a Senior Backend Engineer with strong experience in Python, "
    "FastAPI, REST APIs, Docker, and cloud deployment."
)
_SAMPLE_RESUME = (
    "Alex Johnson\nalex@example.com\nSoftware Engineer with 4 years of Python, "
    "FastAPI, PostgreSQL, and Docker experience building scalable APIs."
)


def test_customize_resume_pdf_success(test_settings: Settings) -> None:
    app = create_app(app_settings=test_settings)
    app.dependency_overrides[get_llm_client] = lambda: FakeLLMClient()

    with TestClient(app) as test_client:
        response = test_client.post(
            "/api/v1/resumes/customize",
            data={"job_description": _SAMPLE_JD, "tone": "professional"},
            files={"resume_file": ("resume.pdf", _make_pdf(_SAMPLE_RESUME), "application/pdf")},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["model_used"] == "gemini-3.5-flash"
    assert body["file_metadata"]["filename"] == "resume.pdf"
    assert body["analysis"]["match_score"] == 84
    assert "ALEX JOHNSON" in body["customized_resume"]["plain_text"]


def test_customize_resume_docx_with_sections(test_settings: Settings) -> None:
    app = create_app(app_settings=test_settings)
    app.dependency_overrides[get_llm_client] = lambda: FakeLLMClient()
    docx_mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

    with TestClient(app) as test_client:
        response = test_client.post(
            "/api/v1/resumes/customize",
            data={
                "job_description": _SAMPLE_JD,
                "sections": "summary,skills",
                "tone": "concise",
            },
            files={"resume_file": ("resume.docx", _make_docx(_SAMPLE_RESUME), docx_mime)},
        )

    assert response.status_code == 200
    assert response.json()["file_metadata"]["file_extension"] == ".docx"


def test_customize_resume_rejects_short_jd(client: TestClient) -> None:
    response = client.post(
        "/api/v1/resumes/customize",
        data={"job_description": "Too short"},
        files={"resume_file": ("resume.pdf", _make_pdf(_SAMPLE_RESUME), "application/pdf")},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_customize_resume_rejects_invalid_file_type(client: TestClient) -> None:
    response = client.post(
        "/api/v1/resumes/customize",
        data={"job_description": _SAMPLE_JD},
        files={"resume_file": ("resume.txt", _SAMPLE_RESUME.encode("utf-8"), "text/plain")},
    )
    assert response.status_code == 415
    assert response.json()["error"]["code"] == "unsupported_file_type"


def test_customize_resume_rejects_invalid_section(client: TestClient) -> None:
    response = client.post(
        "/api/v1/resumes/customize",
        data={"job_description": _SAMPLE_JD, "sections": "summary,unknown_section"},
        files={"resume_file": ("resume.pdf", _make_pdf(_SAMPLE_RESUME), "application/pdf")},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_customize_resume_handles_missing_gemini_key(test_settings: Settings) -> None:
    app = create_app(app_settings=test_settings.model_copy(update={"gemini_api_key": ""}))
    with TestClient(app) as test_client:
        response = test_client.post(
            "/api/v1/resumes/customize",
            data={"job_description": _SAMPLE_JD},
            files={"resume_file": ("resume.pdf", _make_pdf(_SAMPLE_RESUME), "application/pdf")},
        )
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "llm_not_configured"


def test_customize_resume_scanned_pdf_uses_multimodal_fallback(
    test_settings: Settings,
) -> None:
    fake_llm = FakeLLMClient(valid_resume=True)
    app = create_app(app_settings=test_settings)
    app.dependency_overrides[get_llm_client] = lambda: fake_llm

    # Simulate an image-only / scanned PDF with no extractable text layer.
    doc = fitz.open()
    doc.new_page()
    scanned_pdf = bytes(doc.tobytes())
    doc.close()

    with TestClient(app) as test_client:
        response = test_client.post(
            "/api/v1/resumes/customize",
            data={"job_description": _SAMPLE_JD},
            files={"resume_file": ("scanned_resume.pdf", scanned_pdf, "application/pdf")},
        )

    assert response.status_code == 200
    assert fake_llm.received_file_bytes == scanned_pdf
    assert "Alex Johnson" in response.json()["original_resume_text"]


def test_customize_resume_rejects_non_resume_document(test_settings: Settings) -> None:
    app = create_app(app_settings=test_settings)
    app.dependency_overrides[get_llm_client] = lambda: FakeLLMClient(valid_resume=False)

    non_resume_text = (
        "Final Discussion Round Agenda: Q3 architecture review, action items, "
        "and sprint retrospective notes for engineering leadership."
    )
    with TestClient(app) as test_client:
        response = test_client.post(
            "/api/v1/resumes/customize",
            data={"job_description": _SAMPLE_JD},
            files={"resume_file": ("notes.pdf", _make_pdf(non_resume_text), "application/pdf")},
        )

    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "invalid_resume_document"
    assert "discussion notes" in body["error"]["message"]


def test_customize_resume_handles_upstream_llm_error(test_settings: Settings) -> None:
    app = create_app(app_settings=test_settings)
    app.dependency_overrides[get_llm_client] = lambda: FakeLLMClient(should_fail=True)

    with TestClient(app) as test_client:
        response = test_client.post(
            "/api/v1/resumes/customize",
            data={"job_description": _SAMPLE_JD},
            files={"resume_file": ("resume.pdf", _make_pdf(_SAMPLE_RESUME), "application/pdf")},
        )
    assert response.status_code == 502
    assert response.json()["error"]["code"] == "llm_service_error"


def test_customize_resume_stream_success(test_settings: Settings) -> None:
    app = create_app(app_settings=test_settings)
    app.dependency_overrides[get_llm_client] = lambda: FakeLLMClient()

    with TestClient(app) as test_client:
        response = test_client.post(
            "/api/v1/resumes/customize/stream",
            data={"job_description": _SAMPLE_JD, "tone": "professional"},
            files={"resume_file": ("resume.pdf", _make_pdf(_SAMPLE_RESUME), "application/pdf")},
        )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    body = response.text
    assert "event: status" in body
    assert "event: chunk" in body
    assert "event: complete" in body
    assert "Alex Johnson" in body


def test_customize_resume_stream_emits_error_event(test_settings: Settings) -> None:
    app = create_app(app_settings=test_settings)
    app.dependency_overrides[get_llm_client] = lambda: FakeLLMClient(valid_resume=False)

    with TestClient(app) as test_client:
        response = test_client.post(
            "/api/v1/resumes/customize/stream",
            data={"job_description": _SAMPLE_JD},
            files={"resume_file": ("notes.pdf", _make_pdf(_SAMPLE_RESUME), "application/pdf")},
        )

    assert response.status_code == 200
    assert "event: error" in response.text
    assert "invalid_resume_document" in response.text


def test_export_resume_formats(client: TestClient) -> None:
    resume_payload = {
        "full_name": "Alex Johnson",
        "contact_info": "alex@example.com",
        "summary": "Backend Engineer.",
        "skills": ["Python", "FastAPI"],
        "experience": [
            {
                "role": "Engineer",
                "company": "Acme",
                "duration": "2022 - Present",
                "location": "Remote",
                "bullets": ["Built APIs."],
            }
        ],
    }

    for fmt, expected_prefix, expected_mime in [
        ("pdf", b"%PDF-", "application/pdf"),
        ("docx", b"PK", "wordprocessingml"),
        ("txt", b"ALEX JOHNSON", "text/plain"),
    ]:
        response = client.post(
            "/api/v1/resumes/export",
            json={
                "customized_resume": resume_payload,
                "format": fmt,
                "filename": "alex_tailored",
            },
        )
        assert response.status_code == 200
        assert expected_mime in response.headers["content-type"]
        assert f'filename="alex_tailored.{fmt}"' in response.headers["content-disposition"]
        assert response.content.startswith(expected_prefix)


def test_generate_cover_letter_success(test_settings: Settings) -> None:
    app = create_app(app_settings=test_settings)
    app.dependency_overrides[get_llm_client] = lambda: FakeLLMClient()

    with TestClient(app) as test_client:
        response = test_client.post(
            "/api/v1/resumes/cover-letter",
            json={
                "resume_text": _SAMPLE_RESUME,
                "job_description": _SAMPLE_JD,
                "tone": "professional",
            },
        )

    assert response.status_code == 200
    body = response.json()
    assert body["model_used"] == "gemini-3.5-flash"
    assert "Alex Johnson" in body["subject_line"]
    assert len(body["key_talking_points"]) == 2
