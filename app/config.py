"""Configuration management for the multi-agent application."""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # OpenAI Configuration
    openai_api_key: str
    openai_model: str = "gpt-4o-mini"

    # Langfuse Configuration
    langfuse_public_key: str
    langfuse_secret_key: str
    langfuse_url: str
    langfuse_tracing_enabled: bool = True
    langfuse_otlp_enabled: bool = False  # Disable OTLP if your Langfuse doesn't support it

    # Application Settings
    app_name: str = "Multi-Agent Observability System"
    debug: bool = False

    # Database Configuration
    database_url: str = "sqlite+aiosqlite:///data/sample_data.db"

    # File Operations Configuration
    files_base_path: str = "data/files"

    # HiddenLayer Configuration
    hiddenlayer_enabled: bool = True
    hiddenlayer_client_id: str = ""
    hiddenlayer_client_secret: str = ""
    hiddenlayer_environment: str = "prod-eu"
    hiddenlayer_analyze_input: bool = True
    hiddenlayer_analyze_output: bool = True
    hiddenlayer_fail_open: bool = True
    hiddenlayer_timeout: int = 10

    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
