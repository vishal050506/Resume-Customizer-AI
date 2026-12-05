from collections.abc import AsyncIterator
from typing import Any

from app.core.config import Settings
from app.core.exceptions import AppError, InvalidResumeDocumentError, ValidationError
from app.schemas.resume import (
    CoverLetterLLMResult,
    CoverLetterResponse,
    CustomizationSection,
    CustomizationTone,
    CustomizeResumeResponse,
    LLMCustomizationResult,
)
from app.services.llm_client import LLMClientProtocol
from app.services.prompts import (
    COVER_LETTER_SYSTEM_PROMPT,
    RESUME_CUSTOMIZATION_SYSTEM_PROMPT,
    build_cover_letter_prompt,
    build_resume_customization_prompt,
    build_scanned_pdf_customization_prompt,
)
from app.services.resume_exporter import ResumeExporterService
from app.services.resume_parser import ResumeParserService

DEFAULT_SECTIONS: list[CustomizationSection] = ["summary", "skills", "experience", "projects"]


class ResumeCustomizerService:
    """Orchestrates resume parsing, Gemini customization, and cover letter generation."""

    def __init__(
        self,
        *,
        settings: Settings,
        parser: ResumeParserService,
        llm_client: LLMClientProtocol,
        exporter: ResumeExporterService,
    ) -> None:
        self._settings = settings
        self._parser = parser
        self._llm_client = llm_client
        self._exporter = exporter

    def _validate_job_description(self, job_description: str) -> str:
        cleaned = job_description.strip()
        if not cleaned:
            raise ValidationError("Job description cannot be empty.")
        if len(cleaned) < self._settings.min_jd_length:
            raise ValidationError(
                f"Job description must be at least {self._settings.min_jd_length} characters long."
            )
        if len(cleaned) > self._settings.max_jd_length:
            raise ValidationError(
                f"Job description cannot exceed {self._settings.max_jd_length} characters."
            )
        return cleaned

    async def customize_resume(
        self,
        *,
        file_bytes: bytes,
        filename: str | None,
        content_type: str | None,
        job_description: str,
        sections: list[CustomizationSection] | None = None,
        tone: CustomizationTone = "professional",
    ) -> CustomizeResumeResponse:
        """Parse an uploaded resume and tailor it to the given job description."""
        validated_jd = self._validate_job_description(job_description)
        resume_text, file_metadata = self._parser.parse_for_customization(
            content=file_bytes,
            filename=filename,
            content_type=content_type,
        )

        selected_sections = sections or DEFAULT_SECTIONS
        if resume_text is not None:
            user_prompt = build_resume_customization_prompt(
                resume_text=resume_text,
                job_description=validated_jd,
                sections=selected_sections,
                tone=tone,
            )
            result = await self._llm_client.generate_structured(
                system_prompt=RESUME_CUSTOMIZATION_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                response_schema=LLMCustomizationResult,
            )
        else:
            user_prompt = build_scanned_pdf_customization_prompt(
                job_description=validated_jd,
                sections=selected_sections,
                tone=tone,
            )
            result = await self._llm_client.generate_structured(
                system_prompt=RESUME_CUSTOMIZATION_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                response_schema=LLMCustomizationResult,
                file_bytes=file_bytes,
                file_mime_type="application/pdf",
            )

        if not result.is_valid_resume:
            raise InvalidResumeDocumentError(
                result.rejection_reason
                or "The uploaded document does not appear to be a resume or CV. "
                "Please upload a valid resume (PDF or DOCX)."
            )

        effective_original_text = resume_text or result.extracted_resume_text.strip()
        if resume_text is None and effective_original_text:
            file_metadata = file_metadata.model_copy(
                update={"extracted_char_count": len(effective_original_text)}
            )

        customized_resume = result.customized_resume.model_copy(
            update={
                "plain_text": self._exporter.render_plain_text(result.customized_resume),
            }
        )

        return CustomizeResumeResponse(
            file_metadata=file_metadata,
            original_resume_text=effective_original_text,
            customized_resume=customized_resume,
            analysis=result.analysis,
            model_used=self._llm_client.model_name,
        )

    async def customize_resume_stream(
        self,
        *,
        file_bytes: bytes,
        filename: str | None,
        content_type: str | None,
        job_description: str,
        sections: list[CustomizationSection] | None = None,
        tone: CustomizationTone = "professional",
    ) -> AsyncIterator[tuple[str, dict[str, Any]]]:
        """Yield real-time SSE progress, delta chunks, and final tailored resume payload."""
        try:
            validated_jd = self._validate_job_description(job_description)
            yield (
                "status",
                {"stage": "parsing", "message": "Extracting text from your resume…"},
            )

            resume_text, file_metadata = self._parser.parse_for_customization(
                content=file_bytes,
                filename=filename,
                content_type=content_type,
            )

            selected_sections = sections or DEFAULT_SECTIONS
            yield (
                "status",
                {
                    "stage": "generating",
                    "message": "Tailoring your resume with Resume AI Engine…",
                },
            )

            if resume_text is not None:
                user_prompt = build_resume_customization_prompt(
                    resume_text=resume_text,
                    job_description=validated_jd,
                    sections=selected_sections,
                    tone=tone,
                )
                stream = self._llm_client.generate_structured_stream(
                    system_prompt=RESUME_CUSTOMIZATION_SYSTEM_PROMPT,
                    user_prompt=user_prompt,
                    response_schema=LLMCustomizationResult,
                )
            else:
                user_prompt = build_scanned_pdf_customization_prompt(
                    job_description=validated_jd,
                    sections=selected_sections,
                    tone=tone,
                )
                stream = self._llm_client.generate_structured_stream(
                    system_prompt=RESUME_CUSTOMIZATION_SYSTEM_PROMPT,
                    user_prompt=user_prompt,
                    response_schema=LLMCustomizationResult,
                    file_bytes=file_bytes,
                    file_mime_type="application/pdf",
                )

            chars_received = 0
            final_result: LLMCustomizationResult | None = None
            async for delta, parsed in stream:
                if parsed is not None:
                    final_result = parsed
                elif delta:
                    chars_received += len(delta)
                    yield (
                        "chunk",
                        {"delta": delta, "chars_received": chars_received},
                    )

            if final_result is None:
                raise InvalidResumeDocumentError(
                    "The AI service did not return a complete response."
                )

            if not final_result.is_valid_resume:
                raise InvalidResumeDocumentError(
                    final_result.rejection_reason
                    or "The uploaded document does not appear to be a resume or CV. "
                    "Please upload a valid resume (PDF or DOCX)."
                )

            effective_original_text = resume_text or final_result.extracted_resume_text.strip()
            if resume_text is None and effective_original_text:
                file_metadata = file_metadata.model_copy(
                    update={"extracted_char_count": len(effective_original_text)}
                )

            customized_resume = final_result.customized_resume.model_copy(
                update={
                    "plain_text": self._exporter.render_plain_text(final_result.customized_resume),
                }
            )

            response_payload = CustomizeResumeResponse(
                file_metadata=file_metadata,
                original_resume_text=effective_original_text,
                customized_resume=customized_resume,
                analysis=final_result.analysis,
                model_used=self._llm_client.model_name,
            )
            yield ("complete", response_payload.model_dump(mode="json"))
        except AppError as exc:
            yield (
                "error",
                {
                    "code": exc.code,
                    "message": exc.message,
                    "status_code": exc.status_code,
                },
            )

    async def generate_cover_letter(
        self,
        *,
        resume_text: str,
        job_description: str,
        tone: CustomizationTone = "professional",
    ) -> CoverLetterResponse:
        """Generate a tailored cover letter from parsed resume text and a JD."""
        validated_jd = self._validate_job_description(job_description)
        cleaned_resume = resume_text.strip()
        if len(cleaned_resume) < self._settings.min_resume_text_length:
            min_len = self._settings.min_resume_text_length
            raise ValidationError(f"Resume text must be at least {min_len} characters long.")

        user_prompt = build_cover_letter_prompt(
            resume_text=cleaned_resume,
            job_description=validated_jd,
            tone=tone,
        )
        result = await self._llm_client.generate_structured(
            system_prompt=COVER_LETTER_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            response_schema=CoverLetterLLMResult,
        )
        return CoverLetterResponse(
            subject_line=result.subject_line,
            cover_letter=result.cover_letter,
            key_talking_points=result.key_talking_points,
            model_used=self._llm_client.model_name,
        )
