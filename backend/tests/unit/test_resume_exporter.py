from io import BytesIO

from docx import Document

from app.schemas.resume import (
    CustomizedResumeContent,
    EducationItem,
    ExperienceItem,
    ProjectItem,
    SkillCategory,
)
from app.services.resume_exporter import ResumeExporterService


def _sample_resume() -> CustomizedResumeContent:
    return CustomizedResumeContent(
        full_name="Alex Johnson",
        email="alex@example.com",
        phone="+1-555-0100",
        portfolio="alex.dev",
        github="alexjohnson",
        linkedin="alexjohnson",
        summary="Backend engineer specializing in Python, FastAPI, and AI integrations.",
        skill_categories=[
            SkillCategory(category="Backend", items=["Python", "FastAPI", "PostgreSQL"]),
            SkillCategory(category="AI & Integrations", items=["Gemini API"]),
        ],
        skills=["Python", "FastAPI", "Gemini API", "PostgreSQL"],
        experience=[
            ExperienceItem(
                role="Senior Software Engineer",
                company="Acme Corp",
                duration="2022 - Present",
                location="Remote",
                bullets=["Built resilient FastAPI microservices handling 10k req/min."],
            )
        ],
        education=[
            EducationItem(
                degree="B.S. Computer Science",
                institution="State University",
                year="2020",
                location="San Francisco, CA",
            )
        ],
        projects=[
            ProjectItem(
                name="Resume AI",
                description="LLM-powered resume tailoring service.",
                technologies=["Python", "FastAPI"],
                bullets=["Integrated Gemini structured output APIs."],
            )
        ],
        certifications=["AWS Certified Developer"],
        honors_and_awards=["Finalist, National Hackathon 2024"],
        volunteer_experience=["Tech Mentor, Local Coding Club"],
    )


def test_export_txt() -> None:
    exporter = ResumeExporterService()
    content, media_type, filename = exporter.export(
        resume=_sample_resume(),
        fmt="txt",
        filename="../my resume!",
    )
    decoded = content.decode("utf-8")
    assert "ALEX JOHNSON" in decoded
    assert "Built resilient FastAPI microservices" in decoded
    assert media_type.startswith("text/plain")
    assert filename == "my_resume.txt"


def test_export_docx() -> None:
    exporter = ResumeExporterService()
    content, media_type, filename = exporter.export(
        resume=_sample_resume(),
        fmt="docx",
        filename="alex_tailored",
    )
    doc = Document(BytesIO(content))
    table_text = "\n".join(
        cell.text for table in doc.tables for row in table.rows for cell in row.cells
    )
    full_text = table_text + "\n" + "\n".join(p.text for p in doc.paragraphs)
    assert "Alex Johnson" in full_text
    assert "Email: alex@example.com" in full_text
    assert "Backend: Python, FastAPI, PostgreSQL" in full_text
    assert "Finalist, National Hackathon 2024" in full_text
    assert "wordprocessingml" in media_type
    assert filename == "alex_tailored.docx"


def test_export_pdf() -> None:
    exporter = ResumeExporterService()
    content, media_type, filename = exporter.export(
        resume=_sample_resume(),
        fmt="pdf",
        filename="alex_tailored",
    )
    assert content.startswith(b"%PDF-")
    assert media_type == "application/pdf"
    assert filename == "alex_tailored.pdf"
