import json
from collections.abc import AsyncIterator
from typing import Annotated, cast

from fastapi import APIRouter, File, Form, UploadFile
from fastapi.responses import Response, StreamingResponse

from app.api.deps import (
    HistoryRepoDep,
    OptionalUserDep,
    ResumeCustomizerDep,
    ResumeExporterDep,
)
from app.core.exceptions import ValidationError
from app.schemas.resume import (
    CoverLetterRequest,
    CoverLetterResponse,
    CustomizationSection,
    CustomizationTone,
    CustomizeResumeResponse,
    ExportResumeRequest,
)

router = APIRouter()

_ALLOWED_SECTIONS: set[str] = {"summary", "skills", "experience", "projects"}


def _parse_sections(raw_sections: str | None) -> list[CustomizationSection] | None:
    if raw_sections is None or not raw_sections.strip():
        return None
    parsed: list[CustomizationSection] = []
    for item in raw_sections.split(","):
        cleaned = item.strip().lower()
        if not cleaned:
            continue
        if cleaned not in _ALLOWED_SECTIONS:
            allowed = ", ".join(sorted(_ALLOWED_SECTIONS))
            raise ValidationError(f"Invalid section '{cleaned}'. Allowed values: {allowed}.")
        section = cast(CustomizationSection, cleaned)
        if section not in parsed:
            parsed.append(section)
    return parsed or None


@router.post(
    "/customize",
    response_model=CustomizeResumeResponse,
    summary="Customize an uploaded resume against a job description",
)
async def customize_resume(
    service: ResumeCustomizerDep,
    current_user: OptionalUserDep,
    history_repo: HistoryRepoDep,
    resume_file: Annotated[
        UploadFile, File(description="Candidate resume uploaded as PDF (.pdf) or DOCX (.docx).")
    ],
    job_description: Annotated[str, Form(description="Target job description text.")],
    sections: Annotated[
        str | None,
        Form(description="Optional comma-separated sections: summary,skills,experience,projects"),
    ] = None,
    tone: Annotated[
        CustomizationTone,
        Form(description="Writing tone for tailored content."),
    ] = "professional",
) -> CustomizeResumeResponse:
    """Parse an uploaded PDF/DOCX resume and tailor it to the target JD."""
    file_bytes = await resume_file.read()
    parsed_sections = _parse_sections(sections)

    result = await service.customize_resume(
        file_bytes=file_bytes,
        filename=resume_file.filename,
        content_type=resume_file.content_type,
        job_description=job_description,
        sections=parsed_sections,
        tone=tone,
    )
    if current_user is not None:
        history_repo.create(
            user_id=current_user.id,
            filename=result.file_metadata.filename,
            job_description=job_description,
            tone=tone,
            match_score=result.analysis.match_score,
            ats_score=result.analysis.ats_score,
            model_used=result.model_used,
            response_json=result.model_dump_json(),
        )
    return result


@router.post(
    "/customize/stream",
    summary="Stream resume customization progress and output over SSE",
)
async def customize_resume_stream(
    service: ResumeCustomizerDep,
    current_user: OptionalUserDep,
    history_repo: HistoryRepoDep,
    resume_file: Annotated[
        UploadFile, File(description="Candidate resume uploaded as PDF (.pdf) or DOCX (.docx).")
    ],
    job_description: Annotated[str, Form(description="Target job description text.")],
    sections: Annotated[
        str | None,
        Form(description="Optional comma-separated sections: summary,skills,experience,projects"),
    ] = None,
    tone: Annotated[
        CustomizationTone,
        Form(description="Writing tone for tailored content."),
    ] = "professional",
) -> StreamingResponse:
    """Stream Server-Sent Events (status, chunk, complete, error) during resume tailoring."""
    file_bytes = await resume_file.read()
    parsed_sections = _parse_sections(sections)

    async def event_stream() -> AsyncIterator[str]:
        async for event_name, payload in service.customize_resume_stream(
            file_bytes=file_bytes,
            filename=resume_file.filename,
            content_type=resume_file.content_type,
            job_description=job_description,
            sections=parsed_sections,
            tone=tone,
        ):
            if event_name == "complete" and current_user is not None:
                parsed_complete = CustomizeResumeResponse.model_validate(payload)
                history_repo.create(
                    user_id=current_user.id,
                    filename=parsed_complete.file_metadata.filename,
                    job_description=job_description,
                    tone=tone,
                    match_score=parsed_complete.analysis.match_score,
                    ats_score=parsed_complete.analysis.ats_score,
                    model_used=parsed_complete.model_used,
                    response_json=parsed_complete.model_dump_json(),
                )
            yield f"event: {event_name}\ndata: {json.dumps(payload)}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.post(
    "/export",
    summary="Export customized resume as PDF, DOCX, or TXT",
)
async def export_resume(
    payload: ExportResumeRequest,
    exporter: ResumeExporterDep,
) -> Response:
    """Render and download the tailored resume in PDF, DOCX, or plain-text format."""
    file_bytes, media_type, download_filename = exporter.export(
        resume=payload.customized_resume,
        fmt=payload.format,
        filename=payload.filename,
    )
    return Response(
        content=file_bytes,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{download_filename}"'},
    )


@router.post(
    "/cover-letter",
    response_model=CoverLetterResponse,
    summary="Generate a tailored cover letter from resume text and JD",
)
async def generate_cover_letter(
    payload: CoverLetterRequest,
    service: ResumeCustomizerDep,
) -> CoverLetterResponse:
    """Generate a tailored cover letter aligned with the target job description."""
    return await service.generate_cover_letter(
        resume_text=payload.resume_text,
        job_description=payload.job_description,
        tone=payload.tone,
    )
