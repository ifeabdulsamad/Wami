"""Config-driven selection of the language model provider.

Only providers that have actually been approved and configured can be built. A missing
key is a configuration error the caller can report, not a silent fallback to a fake
model in production.
"""

from __future__ import annotations

from app.core.config import Settings
from app.integrations.llm.base import LLMProvider, LLMProviderUnavailableError
from app.integrations.llm.providers.deepseek import DeepSeekProvider
from app.integrations.llm.providers.fake import FakeLLMProvider

SUPPORTED_PROVIDERS: tuple[str, ...] = ("deepseek", "fake")


def build_llm_provider(settings: Settings) -> LLMProvider:
    """Return the configured provider, or raise ``LLMProviderUnavailableError``.

    ``fake`` is only available outside production, and tests construct it directly.
    """
    name = (settings.llm_provider or "").strip().lower()
    if not name:
        raise LLMProviderUnavailableError(
            "No language model provider is configured. Set LLM_PROVIDER and LLM_API_KEY."
        )

    if name == "deepseek":
        if not settings.llm_api_key:
            raise LLMProviderUnavailableError(
                "LLM_PROVIDER=deepseek but LLM_API_KEY is empty."
            )
        return DeepSeekProvider(
            api_key=settings.llm_api_key,
            base_url=settings.llm_base_url or None,
            model=settings.llm_model or None,
            timeout_s=settings.llm_timeout_seconds,
        )

    if name == "fake":
        if settings.app_env == "production":
            raise LLMProviderUnavailableError(
                "The fake language model is not available in production"
            )
        return FakeLLMProvider()

    if name in {"awaari", "awarri"}:
        raise LLMProviderUnavailableError(
            "The Awarri adapter is not enabled yet: no approved base URL, model or key "
            "(ADR-002). Use LLM_PROVIDER=deepseek for now."
        )

    raise LLMProviderUnavailableError(
        f"Unknown LLM_PROVIDER '{name}'. Supported: {', '.join(SUPPORTED_PROVIDERS)}."
    )
