"""
Configuration management using Pydantic settings.

This module provides centralized configuration for the home assistant application,
including paths, API settings, and runtime options.
"""

from pathlib import Path
from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    # Paths
    CONFIG_DIR: Path = Path.home() / ".home_assistant"
    CREDENTIALS_DIR: Optional[Path] = None

    # Google API Scopes
    GMAIL_SCOPES: List[str] = ["https://www.googleapis.com/auth/gmail.modify"]
    CALENDAR_SCOPES: List[str] = ["https://www.googleapis.com/auth/calendar"]

    # Claude API
    CLAUDE_API_KEY: str = ""  # Required for AI-powered features
    CLAUDE_MODEL: str = "claude-sonnet-4-5-20250929"  # Default model

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FILE: Optional[Path] = None

    # Features
    MAX_EMAIL_RESULTS: int = 100
    DEFAULT_CALENDAR: str = "primary"

    model_config = SettingsConfigDict(
        env_prefix="HA_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Set default credentials dir if not provided
        if self.CREDENTIALS_DIR is None:
            self.CREDENTIALS_DIR = self.CONFIG_DIR / "credentials"

        # Set default log file if not provided
        if self.LOG_FILE is None:
            self.LOG_FILE = self.CONFIG_DIR / "app.log"

    def ensure_directories(self) -> None:
        """Create necessary directories if they don't exist."""
        self.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        if self.CREDENTIALS_DIR:
            self.CREDENTIALS_DIR.mkdir(parents=True, exist_ok=True)

    @property
    def client_secret_path(self) -> Path:
        """Path to Google OAuth client secret file."""
        return self.CREDENTIALS_DIR / "client_secret.json"

    @property
    def token_path(self) -> Path:
        """Path to stored OAuth token."""
        return self.CREDENTIALS_DIR / "token.pickle"

    @property
    def all_google_scopes(self) -> List[str]:
        """Combined list of all Google API scopes."""
        return list(set(self.GMAIL_SCOPES + self.CALENDAR_SCOPES))


# Global settings instance
settings = Settings()
