import asyncio
import logging
from collections.abc import AsyncIterator
from typing import Protocol, TypeVar

from fastapi import status
from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import BaseModel
from pydantic import ValidationError as PydanticValidationError

from app.core.config import Settings
from app.core.exceptions import LLMConfigurationError, LLMServiceError

logger = logging.getLogger(__name__)

TModel = TypeVar("TModel", bound=BaseModel)

_PLACEHOLDER_KEYS = {"", "your-gemini-api-key-here", "changeme"}


class LLMClientProtocol(Protocol):
    """Protocol for structured LLM generation clients."""

    @property
    def model_name(self) -> str:
        """Return the active model identifier."""
        ...

    async def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_schema: type[TModel],
        file_bytes: bytes | None = None,
        file_mime_type: str | None = None,
    ) -> TModel:
        """Generate a response parsed into the provided Pydantic schema."""
        ...

    def generate_structured_stream(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_schema: type[TModel],
        file_bytes: bytes | None = None,
        file_mime_type: str | None = None,
    ) -> AsyncIterator[tuple[str, TModel | None]]:
        """Stream partial text deltas followed by the final validated Pydantic model."""
        ...


class GeminiLLMClient:
    """Async wrapper around the Google Gen AI SDK (`google-genai`)."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client: genai.Client | None = None

    @property
    def model_name(self) -> str:
        """Return the configured Gemini model name."""
        return self._settings.gemini_model

    def _get_client(self) -> genai.Client:
        api_key = self._settings.gemini_api_key.strip()
        if api_key in _PLACEHOLDER_KEYS:
            raise LLMConfigurationError(
                "Gemini API key is missing. Set GEMINI_API_KEY in backend/.env."
            )
        if self._client is None:
            self._client = genai.Client(api_key=api_key)
        return self._client

    async def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_schema: type[TModel],
        file_bytes: bytes | None = None,
        file_mime_type: str | None = None,
    ) -> TModel:
        """Call Gemini asynchronously and return a validated Pydantic model."""
        client = self._get_client()
        config = types.GenerateContentConfig(
            system_instruction=system_prompt,
            response_mime_type="application/json",
            response_schema=response_schema,
            temperature=self._settings.gemini_temperature,
        )

        contents: str | types.Content = user_prompt
        if file_bytes is not None and file_mime_type is not None:
            contents = types.Content(
                role="user",
                parts=[
                    types.Part.from_bytes(data=file_bytes, mime_type=file_mime_type),
                    types.Part.from_text(text=user_prompt),
                ],
            )

        try:
            response = await asyncio.wait_for(
                client.aio.models.generate_content(
                    model=self._settings.gemini_model,
                    contents=contents,
                    config=config,
                ),
                timeout=self._settings.gemini_timeout_seconds,
            )
        except asyncio.TimeoutError as exc:
            logger.warning(
                "Gemini request timed out after %.1fs", self._settings.gemini_timeout_seconds
            )
            raise LLMServiceError(
                "The AI service timed out while processing your resume. Please try again.",
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            ) from exc
        except genai_errors.APIError as exc:
            logger.error("Gemini API error (code=%s): %s", exc.code, exc.message)
            if exc.code == 429:
                raise LLMServiceError(
                    "Gemini API rate limit exceeded. Please wait a moment and try again.",
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                ) from exc
            if exc.code in {401, 403}:
                raise LLMConfigurationError(
                    "Gemini API authentication failed. Please check GEMINI_API_KEY."
                ) from exc
            raise LLMServiceError(
                "The AI service returned an error while tailoring your resume. Please try again."
            ) from exc
        except LLMConfigurationError:
            raise
        except Exception as exc:
            logger.exception("Unexpected error communicating with Gemini API")
            raise LLMServiceError(
                "Unexpected error communicating with the AI service. Please try again."
            ) from exc

        if response.parsed is not None and isinstance(response.parsed, response_schema):
            return response.parsed

        if response.text:
            try:
                return response_schema.model_validate_json(response.text)
            except PydanticValidationError as exc:
                logger.error("Failed to validate Gemini JSON payload: %s", exc)

        raise LLMServiceError(
            "The AI service returned an invalid or empty response. Please try again."
        )

    async def generate_structured_stream(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_schema: type[TModel],
        file_bytes: bytes | None = None,
        file_mime_type: str | None = None,
    ) -> AsyncIterator[tuple[str, TModel | None]]:
        """Stream Gemini chunks and yield the validated Pydantic model at completion."""
        client = self._get_client()
        config = types.GenerateContentConfig(
            system_instruction=system_prompt,
            response_mime_type="application/json",
            response_schema=response_schema,
            temperature=self._settings.gemini_temperature,
        )

        contents: str | types.Content = user_prompt
        if file_bytes is not None and file_mime_type is not None:
            contents = types.Content(
                role="user",
                parts=[
                    types.Part.from_bytes(data=file_bytes, mime_type=file_mime_type),
                    types.Part.from_text(text=user_prompt),
                ],
            )

        collected_parts: list[str] = []
        try:
            stream = await asyncio.wait_for(
                client.aio.models.generate_content_stream(
                    model=self._settings.gemini_model,
                    contents=contents,
                    config=config,
                ),
                timeout=self._settings.gemini_timeout_seconds,
            )
            async for chunk in stream:
                delta = chunk.text or ""
                if delta:
                    collected_parts.append(delta)
                    yield delta, None
        except asyncio.TimeoutError as exc:
            logger.warning(
                "Gemini stream timed out after %.1fs",
                self._settings.gemini_timeout_seconds,
            )
            raise LLMServiceError(
                "The AI service timed out while processing your resume. Please try again.",
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            ) from exc
        except genai_errors.APIError as exc:
            logger.error("Gemini API stream error (code=%s): %s", exc.code, exc.message)
            if exc.code == 429:
                raise LLMServiceError(
                    "Gemini API rate limit exceeded. Please wait a moment and try again.",
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                ) from exc
            if exc.code in {401, 403}:
                raise LLMConfigurationError(
                    "Gemini API authentication failed. Please check GEMINI_API_KEY."
                ) from exc
            raise LLMServiceError(
                "The AI service returned an error while tailoring your resume. Please try again."
            ) from exc
        except LLMConfigurationError:
            raise
        except Exception as exc:
            logger.exception("Unexpected error streaming from Gemini API")
            raise LLMServiceError(
                "Unexpected error communicating with the AI service. Please try again."
            ) from exc

        full_json = "".join(collected_parts).strip()
        if full_json:
            try:
                parsed = response_schema.model_validate_json(full_json)
                yield "", parsed
                return
            except PydanticValidationError as exc:
                logger.error("Failed to validate streamed Gemini JSON payload: %s", exc)

        raise LLMServiceError(
            "The AI service returned an invalid or empty response. Please try again."
        )
