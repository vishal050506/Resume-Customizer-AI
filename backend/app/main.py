import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.deps import get_app_settings
from app.api.v1.router import api_router
from app.core.config import Settings, get_settings
from app.core.database import init_db
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging
from app.schemas.common import RootResponse

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app_instance: FastAPI) -> AsyncIterator[None]:
    """Manage application startup and shutdown lifecycle."""
    override_fn = app_instance.dependency_overrides.get(get_app_settings)
    settings = override_fn() if override_fn is not None else get_settings()
    init_db(settings)
    logger.info(
        "Starting %s v%s (%s)",
        settings.app_name,
        settings.app_version,
        settings.environment,
    )
    yield
    logger.info("Shutting down %s", settings.app_name)


def create_app(app_settings: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = app_settings or get_settings()
    setup_logging(settings.log_level)

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        debug=settings.debug,
        lifespan=lifespan,
    )
    if app_settings is not None:
        application.dependency_overrides[get_app_settings] = lambda: settings

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(application)
    application.include_router(api_router, prefix=settings.api_v1_prefix)

    @application.get("/", response_model=RootResponse, tags=["root"])
    async def root() -> RootResponse:
        return RootResponse(
            message=f"{settings.app_name} is running",
            version=settings.app_version,
            docs_url="/docs",
        )

    return application


app = create_app()
