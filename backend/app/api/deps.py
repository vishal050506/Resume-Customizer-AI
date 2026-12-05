from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db_session
from app.core.exceptions import AuthenticationError
from app.core.security import decode_access_token
from app.models.user import User
from app.repositories.history_repository import HistoryRepository
from app.repositories.user_repository import UserRepository
from app.services.llm_client import GeminiLLMClient, LLMClientProtocol
from app.services.resume_customizer import ResumeCustomizerService
from app.services.resume_exporter import ResumeExporterService
from app.services.resume_parser import ResumeParserService

_bearer_scheme = HTTPBearer(auto_error=False)


def get_app_settings() -> Settings:
    """Dependency providing application settings."""
    return get_settings()


SettingsDep = Annotated[Settings, Depends(get_app_settings)]


def get_db(settings: SettingsDep) -> Iterator[Session]:
    """Dependency providing a SQLAlchemy session."""
    yield from get_db_session(settings)


DbSessionDep = Annotated[Session, Depends(get_db)]


def get_user_repository(db: DbSessionDep) -> UserRepository:
    """Dependency providing the UserRepository."""
    return UserRepository(db)


def get_history_repository(db: DbSessionDep) -> HistoryRepository:
    """Dependency providing the HistoryRepository."""
    return HistoryRepository(db)


UserRepoDep = Annotated[UserRepository, Depends(get_user_repository)]
HistoryRepoDep = Annotated[HistoryRepository, Depends(get_history_repository)]


def get_optional_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)],
    settings: SettingsDep,
    user_repo: UserRepoDep,
) -> User | None:
    """Return the authenticated User if a valid Bearer token is provided, else None."""
    if credentials is None or not credentials.credentials:
        return None
    user_id = decode_access_token(credentials.credentials, settings)
    user = user_repo.get_by_id(user_id)
    if user is None:
        raise AuthenticationError("User account not found.")
    return user


def get_current_user(
    user: Annotated[User | None, Depends(get_optional_current_user)],
) -> User:
    """Require an authenticated User."""
    if user is None:
        raise AuthenticationError("Authentication required. Please sign in.")
    return user


OptionalUserDep = Annotated[User | None, Depends(get_optional_current_user)]
CurrentUserDep = Annotated[User, Depends(get_current_user)]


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
