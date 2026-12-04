from typing import Annotated

from fastapi import Depends

from app.core.config import Settings, get_settings
from app.services.llm_client import GeminiLLMClient, LLMClientProtocol
from app.services.resume_customizer import ResumeCustomizerService
from app.services.resume_exporter import ResumeExporterService
from app.services.resume_parser import ResumeParserService


def get_app_settings() -> Settings:
    """Dependency providing application settings."""
    return get_settings()


SettingsDep = Annotated[Settings, Depends(get_app_settings)]


def get_resume_parser_service(settings: SettingsDep) -> ResumeParserService:
    """Dependency providing the resume file parser service."""
    return ResumeParserService(settings=settings)


def get_resume_exporter_service() -> ResumeExporterService:
    """Dependency providing the resume exporter service."""
    return ResumeExporterService()


def get_llm_client(settings: SettingsDep) -> LLMClientProtocol:
    """Dependency providing the configured Gemini LLM client."""
    return GeminiLLMClient(settings=settings)


ResumeParserDep = Annotated[ResumeParserService, Depends(get_resume_parser_service)]
ResumeExporterDep = Annotated[ResumeExporterService, Depends(get_resume_exporter_service)]
LLMClientDep = Annotated[LLMClientProtocol, Depends(get_llm_client)]


def get_resume_customizer_service(
    settings: SettingsDep,
    parser: ResumeParserDep,
    llm_client: LLMClientDep,
    exporter: ResumeExporterDep,
) -> ResumeCustomizerService:
    """Dependency providing the resume customization orchestrator."""
    return ResumeCustomizerService(
        settings=settings,
        parser=parser,
        llm_client=llm_client,
        exporter=exporter,
    )


ResumeCustomizerDep = Annotated[ResumeCustomizerService, Depends(get_resume_customizer_service)]
