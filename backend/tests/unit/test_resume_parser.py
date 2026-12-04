from io import BytesIO

import fitz
import pytest
from docx import Document

from app.core.config import Settings
from app.core.exceptions import (
    FileTooLargeError,
    InvalidResumeDocumentError,
    ResumeParseError,
    UnsupportedFileError,
)
from app.services.resume_parser import ResumeParserService


def _build_pdf_bytes(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return bytes(pdf_bytes)


def _build_docx_bytes(paragraphs: list[str], table_row: list[str] | None = None) -> bytes:
    doc = Document()
    for para in paragraphs:
        doc.add_paragraph(para)
    if table_row:
        table = doc.add_table(rows=1, cols=len(table_row))
        for idx, value in enumerate(table_row):
            table.rows[0].cells[idx].text = value
    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_parse_valid_pdf() -> None:
    parser = ResumeParserService(Settings())
    sample_text = (
        "Alex Johnson\nSenior Python Engineer with 6 years building FastAPI and Next.js apps."
    )
    extracted, meta = parser.parse_bytes(
        content=_build_pdf_bytes(sample_text),
        filename="alex_resume.pdf",
        content_type="application/pdf",
    )
    assert "Alex Johnson" in extracted
    assert "FastAPI" in extracted
    assert meta.filename == "alex_resume.pdf"
    assert meta.file_extension == ".pdf"
    assert meta.size_bytes > 0


def test_parse_valid_docx_including_tables() -> None:
    parser = ResumeParserService(Settings())
    docx_bytes = _build_docx_bytes(
        paragraphs=[
            "Priya Sharma",
            "Backend Developer experienced with Python, FastAPI, PostgreSQL, and Gemini API.",
        ],
        table_row=["priya@example.com", "github.com/priya"],
    )
    extracted, meta = parser.parse_bytes(
        content=docx_bytes,
        filename="priya_resume.docx",
        content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
    assert "Priya Sharma" in extracted
    assert "priya@example.com" in extracted
    assert meta.file_extension == ".docx"


def test_reject_unsupported_extension() -> None:
    parser = ResumeParserService(Settings())
    with pytest.raises(UnsupportedFileError):
        parser.parse_bytes(
            content=b"Plain text resume content that is long enough to pass length check.",
            filename="resume.txt",
            content_type="text/plain",
        )


def test_reject_spoofed_pdf_bytes() -> None:
    parser = ResumeParserService(Settings())
    with pytest.raises(UnsupportedFileError):
        parser.parse_bytes(
            content=b"NOT_A_REAL_PDF_FILE_CONTENT_LONG_ENOUGH_FOR_TEST",
            filename="fake.pdf",
            content_type="application/pdf",
        )


def test_reject_empty_file() -> None:
    parser = ResumeParserService(Settings())
    with pytest.raises(ResumeParseError):
        parser.parse_bytes(
            content=b"",
            filename="empty.pdf",
            content_type="application/pdf",
        )


def test_reject_oversized_file() -> None:
    parser = ResumeParserService(Settings(max_upload_size_bytes=100))
    with pytest.raises(FileTooLargeError):
        parser.parse_bytes(
            content=b"%PDF-" + b"0" * 150,
            filename="huge.pdf",
            content_type="application/pdf",
        )


def test_reject_insufficient_text() -> None:
    parser = ResumeParserService(Settings(min_resume_text_length=50))
    with pytest.raises(ResumeParseError):
        parser.parse_bytes(
            content=_build_pdf_bytes("Too short"),
            filename="short.pdf",
            content_type="application/pdf",
        )


def test_reject_too_many_pages() -> None:
    parser = ResumeParserService(Settings())
    doc = fitz.open()
    for i in range(11):
        page = doc.new_page()
        page.insert_text((72, 72), f"Page {i + 1} of an unrelated report document.")
    pdf_bytes = bytes(doc.tobytes())
    doc.close()

    with pytest.raises(InvalidResumeDocumentError):
        parser.parse_bytes(
            content=pdf_bytes,
            filename="report.pdf",
            content_type="application/pdf",
        )
