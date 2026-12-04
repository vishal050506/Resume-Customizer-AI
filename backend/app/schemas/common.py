from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Response schema for the liveness check endpoint."""

    status: str
    version: str
    environment: str


class ReadinessResponse(BaseModel):
    """Response schema for the readiness check endpoint."""

    status: str


class RootResponse(BaseModel):
    """Response schema for the root endpoint."""

    message: str
    version: str
    docs_url: str
