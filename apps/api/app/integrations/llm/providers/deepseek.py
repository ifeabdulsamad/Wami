"""DeepSeek adapter.

Selected as the approved fallback provider for T-012. The owner supplied a key on
2026-12-19 and `GET /user/balance` confirmed it; the base URL is ``https://api.deepseek.com``
and the configured model is ``deepseek-flash``. The Awarri/Awaari adapter remains open
until that account's credentials and base URL are supplied (ADR-002).
"""

from __future__ import annotations

from app.integrations.llm.providers.openai_compatible import OpenAICompatibleProvider

DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEEPSEEK_DEFAULT_MODEL = "deepseek-chat"


class DeepSeekProvider(OpenAICompatibleProvider):
    name = "deepseek"
    default_base_url = DEEPSEEK_BASE_URL
    default_model = DEEPSEEK_DEFAULT_MODEL
