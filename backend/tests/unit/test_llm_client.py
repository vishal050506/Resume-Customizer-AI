import pytest

from app.core.config import Settings
from app.core.exceptions import LLMConfigurationError
from app.schemas.resume import ResumeAnalysis
from app.services.llm_client import GeminiLLMClient
from app.services.prompts import build_resume_customization_prompt


@pytest.mark.anyio
async def test_missing_api_key_raises_configuration_error() -> None:
    client = GeminiLLMClient(Settings(gemini_api_key=""))
    with pytest.raises(LLMConfigurationError):
        await client.generate_structured(
            system_prompt="System",
            user_prompt="User",
            response_schema=ResumeAnalysis,
        )


def test_build_resume_customization_prompt_contains_inputs() -> None:
    prompt = build_resume_customization_prompt(
        resume_text="Experienced Python developer.",
        job_description="Looking for a FastAPI backend engineer.",
        sections=["summary", "skills"],
        tone="concise",
    )
    assert "Target Tone: concise" in prompt
    assert "summary, skills" in prompt
    assert "Looking for a FastAPI backend engineer." in prompt
    assert "Experienced Python developer." in prompt
