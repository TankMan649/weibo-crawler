"""Configuration management using pydantic-settings."""

from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Weibo credentials
    weibo_cookie: str = Field(..., description="Weibo authentication cookie")

    # Rate limiting
    rate_limit_per_second: float = Field(
        0.2, ge=0.01, le=10.0, description="Requests per second"
    )
    max_concurrent_requests: int = Field(
        5, ge=1, le=20, description="Maximum concurrent requests"
    )

    # Retry configuration
    max_retries: int = Field(3, ge=0, le=10, description="Maximum retry attempts")
    retry_wait_seconds: int = Field(
        5, ge=1, le=60, description="Seconds to wait between retries"
    )

    # Output configuration
    output_dir: Path = Field(Path("./output"), description="Output directory path")
    default_export_format: str = Field(
        "json", description="Default export format (json/csv/excel/sqlite/parquet)"
    )

    # Logging
    log_level: str = Field("INFO", description="Logging level")
    log_file: Optional[str] = Field(None, description="Log file path")

    # User agent
    use_random_user_agent: bool = Field(
        True, description="Use random user agent rotation"
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    def model_post_init(self, __context) -> None:
        """Create output directory if it doesn't exist."""
        self.output_dir.mkdir(parents=True, exist_ok=True)


# Global settings instance
settings: Optional[Settings] = None


def get_settings() -> Settings:
    """Get or create settings instance."""
    global settings
    if settings is None:
        settings = Settings()
    return settings
