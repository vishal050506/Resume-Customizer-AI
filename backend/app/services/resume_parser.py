import re
from io import BytesIO
from pathlib import Path

import fitz
from docx import Document

from app.core.config import Settings
from app.core.exceptions import (
    FileTooLargeError,
    InvalidResumeDocumentError,
    ResumeParseError,
    UnsupportedFileError,
)
from app.schemas.resume import FileMetadata

MAX_RESUME_PAGES = 10

ALLOWED_EXTENSIONS = {".pdf", ".docx"}
ALLOWED_CONTENT_TYPES = {
    ".pdf": {"application/pdf", "application/x-pdf", "application/octet-stream"},
    ".docx": {
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/octet-stream",
    },
}


class ResumeParserService:
    """Validates uploaded resume files and extracts clean text."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def parse_bytes(
        self,
        *,
        content: bytes,
        filename: str | None,
        content_type: str | None,
    ) -> tuple[str, FileMetadata]:
        """Validate file type/size and extract normalized resume text."""
        extracted, metadata = self.parse_for_customization(
            content=content,
            filename=filename,
            content_type=content_type,
        )
        if extracted is None:
            raise ResumeParseError(
                "Could not extract enough readable text from the resume. "
                "If this is a scanned/image-only PDF, please upload a text-based PDF or DOCX."
            )
        return extracted, metadata

    def parse_for_customization(
        self,
        *,
        content: bytes,
        filename: str | None,
        content_type: str | None,
    ) -> tuple[str | None, FileMetadata]:
        """Validate file and return extracted text, or None for scanned PDFs."""
        safe_name = Path(filename or "resume").name
        extension = Path(safe_name).suffix.lower()

        if extension not in ALLOWED_EXTENSIONS:
            raise UnsupportedFileError(
                "Unsupported file type. Please upload a PDF (.pdf) or Word (.docx) resume."
            )

        size_bytes = len(content)
        if size_bytes == 0:
            raise ResumeParseError("The uploaded file is empty.")

        if size_bytes > self._settings.max_upload_size_bytes:
            max_mb = self._settings.max_upload_size_bytes / (1024 * 1024)
            raise FileTooLargeError(
                f"File size exceeds the maximum allowed limit of {max_mb:.1f} MB."
            )

        normalized_content_type = (content_type or "application/octet-stream").lower()
        if (
            normalized_content_type
            and normalized_content_type not in ALLOWED_CONTENT_TYPES[extension]
        ):
            raise UnsupportedFileError(
                f"Content type '{normalized_content_type}' does not match '{extension}'."
            )

        if extension == ".pdf":
            raw_text = self._extract_pdf_text(content)
        else:
            raw_text = self._extract_docx_text(content)

        cleaned_text = self._normalize_text(raw_text)
        has_enough_text = len(cleaned_text) >= self._settings.min_resume_text_length

        if not has_enough_text and extension != ".pdf":
            raise ResumeParseError("Could not extract enough readable text from the Word document.")

        metadata = FileMetadata(
            filename=safe_name,
            size_bytes=size_bytes,
            content_type=normalized_content_type,
            file_extension=extension,
            extracted_char_count=len(cleaned_text),
        )
        return (cleaned_text if has_enough_text else None), metadata

    @staticmethod
    def _extract_pdf_text(content: bytes) -> str:
        if not content.startswith(b"%PDF"):
            raise UnsupportedFileError("The uploaded .pdf file is not a valid PDF document.")

        try:
            with fitz.open(stream=content, filetype="pdf") as document:
                if document.is_encrypted:
                    raise ResumeParseError(
                        "Password-protected PDFs are not supported. Please upload an unlocked PDF."
                    )
                if len(document) > MAX_RESUME_PAGES:
                    raise InvalidResumeDocumentError(
                        f"The uploaded PDF has {len(document)} pages, which exceeds the "
                        f"{MAX_RESUME_PAGES}-page limit for a resume or CV."
                    )
                pages = [str(page.get_text("text")) for page in document]
        except (ResumeParseError, InvalidResumeDocumentError):
            raise
        except Exception as exc:
            raise ResumeParseError(
                "Failed to read the PDF file. Please verify it is not corrupted."
            ) from exc

        return "\n".join(pages)

    @staticmethod
    def _extract_docx_text(content: bytes) -> str:
        if not content.startswith(b"PK"):
            raise UnsupportedFileError("The uploaded .docx file is not a valid Word document.")

        try:
            document = Document(BytesIO(content))
        except Exception as exc:
            raise ResumeParseError(
                "Failed to read the DOCX file. Please verify it is not corrupted."
            ) from exc

        lines: list[str] = []
        for paragraph in document.paragraphs:
            text = paragraph.text.strip()
            if text:
                lines.append(text)

        # Many resume templates arrange contact info or skills inside Word tables.
        for table in document.tables:
            for row in table.rows:
                row_cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if row_cells:
                    lines.append(" | ".join(dict.fromkeys(row_cells)))

        return "\n".join(lines)

    @staticmethod
    def _normalize_text(text: str) -> str:
        lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines()]
        compact_lines: list[str] = []
        previous_blank = False
        for line in lines:
            if not line:
                if not previous_blank and compact_lines:
                    compact_lines.append("")
                previous_blank = True
            else:
                compact_lines.append(line)
                previous_blank = False
        return "\n".join(compact_lines).strip()
