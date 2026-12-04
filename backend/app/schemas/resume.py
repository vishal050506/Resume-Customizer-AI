from typing import Literal

from pydantic import BaseModel, Field

CustomizationSection = Literal["summary", "skills", "experience", "projects"]
ExportFormat = Literal["pdf", "docx", "txt"]
CustomizationTone = Literal["professional", "concise", "executive"]


class FileMetadata(BaseModel):
    """Metadata describing the uploaded resume file."""

    filename: str
    size_bytes: int
    content_type: str
    file_extension: str
    extracted_char_count: int


class SkillCategory(BaseModel):
    """Categorized technical or soft skill group for ATS readability."""

    category: str = Field(
        description="Skill category label (e.g., Frontend, Backend, Databases & Caching, Tools)."
    )
    items: list[str] = Field(
        default_factory=list,
        description="Skills belonging to this category ordered by JD relevance.",
    )


class ExperienceItem(BaseModel):
    """Structured work experience entry."""

    role: str = Field(description="Job title or role held by the candidate.")
    company: str = Field(description="Employer or organization name.")
    duration: str = Field(default="", description="Employment dates if present in resume.")
    location: str = Field(default="", description="Job location if present in resume.")
    bullets: list[str] = Field(
        default_factory=list,
        description="Tailored, action-oriented achievement bullets aligned to the JD.",
    )


class EducationItem(BaseModel):
    """Structured education entry."""

    degree: str = Field(
        description="Degree, diploma, or program name with CGPA/percentage if present."
    )
    institution: str = Field(description="School, university, or institution name.")
    year: str = Field(default="", description="Graduation year or date range if present.")
    location: str = Field(default="", description="Institution city/state/country if present.")
    details: str = Field(default="", description="Honors, GPA, or relevant coursework if present.")


class ProjectItem(BaseModel):
    """Structured project entry."""

    name: str = Field(description="Project title.")
    description: str = Field(default="", description="Brief overview of the project.")
    technologies: list[str] = Field(
        default_factory=list,
        description="Technologies or tools used in the project.",
    )
    bullets: list[str] = Field(
        default_factory=list,
        description="Key project accomplishments tailored to the JD.",
    )


class CustomizedResumeContent(BaseModel):
    """Structured tailored resume returned to the client and used for exports."""

    full_name: str = Field(default="", description="Candidate full name from the original resume.")
    email: str = Field(default="", description="Candidate email address if present.")
    phone: str = Field(default="", description="Candidate phone/mobile number if present.")
    location: str = Field(default="", description="Candidate city/country if present.")
    portfolio: str = Field(default="", description="Portfolio website URL if present.")
    github: str = Field(default="", description="GitHub handle or URL if present.")
    linkedin: str = Field(default="", description="LinkedIn handle or URL if present.")
    contact_info: str = Field(
        default="",
        description="Fallback combined contact line preserved from original resume.",
    )
    summary: str = Field(
        description="Rewritten professional summary/objective tailored to the target JD."
    )
    skill_categories: list[SkillCategory] = Field(
        default_factory=list,
        description=(
            "Categorized skills (e.g., Frontend, Backend, Databases, AI & Integrations, Tools)."
        ),
    )
    skills: list[str] = Field(
        default_factory=list,
        description=(
            "Flat list of relevant skills from the resume ordered with JD-matching skills first."
        ),
    )
    experience: list[ExperienceItem] = Field(
        default_factory=list,
        description="Work experience entries with bullets reordered/rephrased for the JD.",
    )
    projects: list[ProjectItem] = Field(
        default_factory=list,
        description="Relevant project entries if present in the original resume.",
    )
    education: list[EducationItem] = Field(
        default_factory=list,
        description="Education entries preserved faithfully from the original resume.",
    )
    certifications: list[str] = Field(
        default_factory=list,
        description="Certifications if present in the original resume.",
    )
    honors_and_awards: list[str] = Field(
        default_factory=list,
        description="Honors, awards, and notable rankings if present in the original resume.",
    )
    volunteer_experience: list[str] = Field(
        default_factory=list,
        description="Volunteer or community leadership entries if present in the original resume.",
    )
    plain_text: str = Field(
        default="",
        description="Clean, ATS-friendly plain-text rendering of the tailored resume.",
    )


class ResumeAnalysis(BaseModel):
    """JD alignment, ATS scoring, and keyword gap insights."""

    match_score: int = Field(
        ge=0,
        le=100,
        description="Estimated percentage match (0-100) between the original resume and the JD.",
    )
    ats_score: int = Field(
        ge=0,
        le=100,
        description="Estimated ATS-friendliness score (0-100) of the customized resume.",
    )
    match_summary: str = Field(
        description="Concise 2-3 sentence assessment of alignment and key improvements made."
    )
    matched_keywords: list[str] = Field(
        default_factory=list,
        description="JD keywords/skills already supported by the candidate's resume.",
    )
    missing_keywords: list[str] = Field(
        default_factory=list,
        description=(
            "Important JD keywords/skills not found in the resume "
            "that the candidate could add if truthful."
        ),
    )
    ats_recommendations: list[str] = Field(
        default_factory=list,
        description="Actionable recommendations to improve ATS compatibility and role fit.",
    )
    change_highlights: list[str] = Field(
        default_factory=list,
        description="Clear summary of the major edits made relative to the original resume.",
    )


class LLMCustomizationResult(BaseModel):
    """Structured schema expected directly from the Gemini API."""

    is_valid_resume: bool = Field(
        default=True,
        description=(
            "True ONLY if the uploaded document is genuinely a candidate resume or CV. "
            "False for unrelated documents (presentations, assignments, invoices, notes, etc.)."
        ),
    )
    rejection_reason: str = Field(
        default="",
        description=(
            "If is_valid_resume is False, a clear 1-sentence explanation of what the document "
            "appears to be and why it cannot be tailored as a resume."
        ),
    )
    extracted_resume_text: str = Field(
        default="",
        description=(
            "When a scanned/image PDF is attached directly, transcribe its readable text here."
        ),
    )
    customized_resume: CustomizedResumeContent
    analysis: ResumeAnalysis


class CustomizeResumeResponse(BaseModel):
    """Full API response for POST /api/v1/resumes/customize."""

    file_metadata: FileMetadata
    original_resume_text: str
    customized_resume: CustomizedResumeContent
    analysis: ResumeAnalysis
    model_used: str


class ExportResumeRequest(BaseModel):
    """Request payload for exporting a tailored resume."""

    customized_resume: CustomizedResumeContent
    format: ExportFormat = "pdf"
    filename: str = Field(default="tailored_resume", min_length=1, max_length=100)


class CoverLetterRequest(BaseModel):
    """Request payload for generating a tailored cover letter."""

    resume_text: str = Field(min_length=50, max_length=50_000)
    job_description: str = Field(min_length=50, max_length=25_000)
    tone: CustomizationTone = "professional"


class CoverLetterLLMResult(BaseModel):
    """Structured cover letter output expected from Gemini."""

    subject_line: str = Field(description="Concise email/application subject line.")
    cover_letter: str = Field(description="Complete, ready-to-send cover letter body.")
    key_talking_points: list[str] = Field(
        default_factory=list,
        description="Main strengths emphasized in the cover letter.",
    )


class CoverLetterResponse(CoverLetterLLMResult):
    """API response for POST /api/v1/resumes/cover-letter."""

    model_used: str
