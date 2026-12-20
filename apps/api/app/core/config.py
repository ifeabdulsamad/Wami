"""Application settings loaded from environment variables.

Secrets are read from the server environment only. Nothing here is ever sent to
the browser, and no secret value is logged or returned by an endpoint.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration for the Wami AI API."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_env: str = "development"
    app_name: str = "Wami AI"
    app_version: str = "0.1.0"
    api_v1_prefix: str = "/api/v1"
    frontend_origin: str = "http://localhost:3000"

    verification_token_pepper: str | None = None
    verification_link_ttl_hours: int = 24

    supabase_url: str | None = None
    supabase_service_role_key: str | None = None
    supabase_jwt_secret: str | None = None

    # Temporary: identity is taken from configuration instead of a verified JWT so the
    # delivery and confirmation flow can be exercised before T-005 lands. Refused
    # outside APP_ENV=development.
    dev_auth_bypass: bool = False
    dev_vendor_profile_id: str | None = None

    verification_link_base_url: str = "http://localhost:3000"

    # Geocoder. Nominatim is keyless; the User-Agent is required by its usage policy.
    maps_user_agent: str = "WamiAI-dev/0.1 (ifabdulsamad@gmail.com)"
    maps_country_code: str = "ng"
    maps_search_limit: int = 3

    # Language model adapter (T-012). DeepSeek is the approved fallback provider; the
    # Awarri adapter stays unbuilt until its credentials and base URL are supplied.
    llm_provider: str = ""
    llm_api_key: str | None = None
    llm_base_url: str | None = None
    llm_model: str | None = None
    llm_timeout_seconds: float = 30.0

    @property
    def database_configured(self) -> bool:
        """True only when server-side Supabase credentials are present."""
        return bool(self.supabase_url and self.supabase_service_role_key)


@lru_cache
def get_settings() -> Settings:
    """Return a cached settings instance."""
    return Settings()
