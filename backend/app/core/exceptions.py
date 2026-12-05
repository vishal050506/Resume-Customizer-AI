from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse


class AppError(Exception):
    """Base application exception."""

    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        code: str = "app_error",
    ) -> None:
        self.message = message
        self.status_code = status_code
        self.code = code
        super().__init__(message)


class NotFoundError(AppError):
    """Raised when a requested resource cannot be found."""

    def __init__(self, message: str = "Resource not found") -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_404_NOT_FOUND,
            code="not_found",
        )


class AuthenticationError(AppError):
    """Raised when credentials or JWT tokens are invalid or missing."""

    def __init__(self, message: str = "Authentication required") -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="unauthorized",
        )


class ConflictError(AppError):
    """Raised when a unique resource (such as email) already exists."""

    def __init__(self, message: str = "Resource already exists") -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_409_CONFLICT,
            code="conflict",
        )


class ValidationError(AppError):
    """Raised when input validation fails."""

    def __init__(self, message: str) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="validation_error",
        )


class UnsupportedFileError(AppError):
    """Raised when an uploaded file has an unsupported type."""

    def __init__(self, message: str) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            code="unsupported_file_type",
        )


class FileTooLargeError(AppError):
    """Raised when an uploaded file exceeds the maximum allowed size."""

    def __init__(self, message: str) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            code="file_too_large",
        )


class ResumeParseError(AppError):
    """Raised when resume text extraction fails or yields empty content."""

    def __init__(self, message: str) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="resume_parse_error",
        )


class InvalidResumeDocumentError(AppError):
    """Raised when the uploaded document is not a resume or CV."""

    def __init__(
        self,
        message: str = (
            "The uploaded document does not appear to be a resume or CV. "
            "Please upload a valid resume (PDF or DOCX)."
        ),
    ) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="invalid_resume_document",
        )


class LLMConfigurationError(AppError):
    """Raised when the LLM provider is not properly configured."""

    def __init__(self, message: str = "LLM service is not configured") -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            code="llm_not_configured",
        )


class LLMServiceError(AppError):
    """Raised when the upstream LLM provider fails or times out."""

    def __init__(
        self,
        message: str = "Failed to generate response from the LLM provider",
        status_code: int = status.HTTP_502_BAD_GATEWAY,
    ) -> None:
        super().__init__(
            message=message,
            status_code=status_code,
            code="llm_service_error",
        )


def register_exception_handlers(app: FastAPI) -> None:
    """Register global exception handlers on the FastAPI app."""

    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": exc.code, "message": exc.message}},
        )
