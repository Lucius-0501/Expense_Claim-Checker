"""One small client for the OpenAI-compatible endpoint."""
import logging

import httpx

from . import config

log = logging.getLogger("llm")


def configured() -> bool:
    return bool(config.LLM_API_KEY and config.LLM_BASE_URL and config.LLM_MODEL)


def chat(messages: list, timeout: float = 30) -> str | None:
    """The reply text, or None if the model is unconfigured or the call fails."""
    if not configured():
        return None
    try:
        response = httpx.post(
            f"{config.LLM_BASE_URL.rstrip('/')}/chat/completions",
            headers={"Authorization": f"Bearer {config.LLM_API_KEY}"},
            json={"model": config.LLM_MODEL, "temperature": 0, "messages": messages},
            timeout=timeout,
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"].strip()
    except (httpx.HTTPError, KeyError, ValueError, TypeError, AttributeError) as exc:
        status = getattr(getattr(exc, "response", None), "status_code", "")
        log.warning("LLM call failed: %s %s", type(exc).__name__, status)
        return None
