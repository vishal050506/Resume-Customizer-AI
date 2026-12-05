from collections.abc import Iterator
from functools import lru_cache
from typing import Any

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import Settings, get_settings


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


@lru_cache
def _get_engine_cached(database_url: str) -> Engine:
    connect_args: dict[str, Any] = {}
    if database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
    return create_engine(database_url, connect_args=connect_args, pool_pre_ping=True)


def get_engine(settings: Settings | None = None) -> Engine:
    """Return a SQLAlchemy Engine for the configured DATABASE_URL."""
    resolved = settings or get_settings()
    return _get_engine_cached(resolved.database_url)


def get_session_factory(settings: Settings | None = None) -> sessionmaker[Session]:
    """Return a configured SQLAlchemy session factory."""
    engine = get_engine(settings)
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def init_db(settings: Settings | None = None) -> None:
    """Create database tables if they do not exist."""
    import app.models.history  # noqa: F401
    import app.models.user  # noqa: F401

    engine = get_engine(settings)
    Base.metadata.create_all(bind=engine)


def get_db_session(settings: Settings) -> Iterator[Session]:
    """Yield a database session and close it cleanly."""
    session_factory = get_session_factory(settings)
    db = session_factory()
    try:
        yield db
    finally:
        db.close()
