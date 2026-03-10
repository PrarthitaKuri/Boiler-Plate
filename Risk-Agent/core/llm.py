from crewai import LLM
from core.config import settings


def get_llm(temperature: float = None) -> LLM:
    """
    Returns a configured LLM instance.
    Uses Gemini by default; swap model via LLM_MODEL env var.
    """
    return LLM(
        model=settings.LLM_MODEL,
        temperature=temperature if temperature is not None else settings.LLM_TEMPERATURE,
        api_key=settings.GEMINI_API_KEY,
    )


# Shared default LLM instance used across all agents
default_llm = get_llm()
