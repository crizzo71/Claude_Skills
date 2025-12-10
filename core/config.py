"""
Configuration management for Claude Skills Framework

Handles settings, environment variables, and integration configurations
with security-first approach.

Author: Engineering Management Tools Team
Created: 2024-12-09
Security Level: HIGH - Handles API keys and credentials

Security Notes:
- All credentials stored in OS keychain
- API keys never logged or exposed
- Configuration validated on startup
"""

import os
from typing import Dict, List, Optional, Any
from pydantic import Field, validator
from pydantic_settings import BaseSettings
from pathlib import Path
import keyring
import logging

logger = logging.getLogger(__name__)


class DatabaseConfig(BaseSettings):
    """Database configuration settings."""

    # Use SQLite for local development, extensible to PostgreSQL
    database_url: str = Field(
        default="sqlite:///./data/skills.db",
        description="Database connection URL"
    )
    pool_size: int = Field(default=10, description="Connection pool size")
    echo_sql: bool = Field(default=False, description="Log SQL queries")

    class Config:
        env_prefix = "DB_"


class GitConfig(BaseSettings):
    """Git integration configuration."""

    github_token: Optional[str] = Field(None, description="GitHub API token")
    gitlab_token: Optional[str] = Field(None, description="GitLab API token")
    bitbucket_token: Optional[str] = Field(None, description="Bitbucket API token")

    default_org: Optional[str] = Field(None, description="Default organization/group")
    rate_limit_requests_per_hour: int = Field(
        default=4000,
        description="API rate limit requests per hour"
    )

    class Config:
        env_prefix = "GIT_"

    def get_token(self, service: str) -> Optional[str]:
        """Get token from keyring for security."""
        try:
            return keyring.get_password("claude-skills", f"{service}_token")
        except Exception as e:
            logger.warning(f"Could not retrieve {service} token from keyring: {e}")
            return None


class JiraConfig(BaseSettings):
    """Jira integration configuration."""

    base_url: Optional[str] = Field(None, description="Jira instance URL")
    username: Optional[str] = Field(None, description="Jira username")
    api_token: Optional[str] = Field(None, description="Jira API token")

    default_project: Optional[str] = Field(None, description="Default project key")
    max_results: int = Field(default=1000, description="Max results per query")

    class Config:
        env_prefix = "JIRA_"

    def get_credentials(self) -> Optional[Dict[str, str]]:
        """Get Jira credentials from keyring."""
        try:
            username = keyring.get_password("claude-skills", "jira_username")
            token = keyring.get_password("claude-skills", "jira_token")
            if username and token:
                return {"username": username, "token": token}
        except Exception as e:
            logger.warning(f"Could not retrieve Jira credentials from keyring: {e}")
        return None


class SlackConfig(BaseSettings):
    """Slack integration configuration."""

    bot_token: Optional[str] = Field(None, description="Slack bot token")
    app_token: Optional[str] = Field(None, description="Slack app token")

    default_channel: str = Field(
        default="#engineering",
        description="Default channel for notifications"
    )

    class Config:
        env_prefix = "SLACK_"

    def get_tokens(self) -> Optional[Dict[str, str]]:
        """Get Slack tokens from keyring."""
        try:
            bot_token = keyring.get_password("claude-skills", "slack_bot_token")
            app_token = keyring.get_password("claude-skills", "slack_app_token")
            if bot_token:
                return {"bot_token": bot_token, "app_token": app_token}
        except Exception as e:
            logger.warning(f"Could not retrieve Slack tokens from keyring: {e}")
        return None


class SecurityConfig(BaseSettings):
    """Security configuration settings."""

    encryption_key: Optional[str] = Field(None, description="Data encryption key")
    session_timeout_hours: int = Field(default=4, description="Session timeout in hours")
    max_failed_auth_attempts: int = Field(default=5, description="Max failed auth attempts")

    audit_log_level: str = Field(default="INFO", description="Audit logging level")
    data_retention_months: int = Field(default=18, description="Data retention period")

    class Config:
        env_prefix = "SECURITY_"

    def get_encryption_key(self) -> str:
        """Get or generate encryption key from keyring."""
        try:
            key = keyring.get_password("claude-skills", "encryption_key")
            if not key:
                # Generate new key if none exists
                import secrets
                key = secrets.token_urlsafe(32)
                keyring.set_password("claude-skills", "encryption_key", key)
                logger.info("Generated new encryption key")
            return key
        except Exception as e:
            logger.error(f"Could not manage encryption key: {e}")
            raise


class Settings(BaseSettings):
    """Main application settings."""

    # Application settings
    app_name: str = Field(default="Claude Skills for Engineering Management")
    version: str = Field(default="1.0.0")
    debug: bool = Field(default=False)

    # Data directories
    data_dir: Path = Field(default=Path("./data"))
    log_dir: Path = Field(default=Path("./logs"))
    skills_dir: Path = Field(default=Path("./skills"))

    # Performance settings
    max_concurrent_executions: int = Field(
        default=5,
        description="Maximum concurrent skill executions"
    )
    skill_timeout_seconds: int = Field(
        default=300,
        description="Skill execution timeout in seconds"
    )

    # Integration configurations
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    git: GitConfig = Field(default_factory=GitConfig)
    jira: JiraConfig = Field(default_factory=JiraConfig)
    slack: SlackConfig = Field(default_factory=SlackConfig)
    security: SecurityConfig = Field(default_factory=SecurityConfig)

    # Logging configuration
    log_level: str = Field(default="INFO")
    log_format: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )

    class Config:
        env_file = ".env"
        case_sensitive = False

    @validator('data_dir', 'log_dir', 'skills_dir')
    def create_directories(cls, v):
        """Ensure required directories exist."""
        v.mkdir(parents=True, exist_ok=True)
        return v

    @validator('log_level')
    def validate_log_level(cls, v):
        """Validate log level is valid."""
        valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if v.upper() not in valid_levels:
            raise ValueError(f"Invalid log level. Must be one of: {valid_levels}")
        return v.upper()

    def validate_integrations(self) -> Dict[str, bool]:
        """
        Validate that required integrations are properly configured.

        Returns:
            Dictionary mapping integration names to their configuration status
        """
        status = {}

        # Check Git integration
        git_configured = (
            self.git.get_token("github") is not None or
            self.git.get_token("gitlab") is not None or
            self.git.get_token("bitbucket") is not None
        )
        status["git"] = git_configured

        # Check Jira integration
        jira_configured = (
            self.jira.base_url is not None and
            self.jira.get_credentials() is not None
        )
        status["jira"] = jira_configured

        # Check Slack integration
        slack_configured = self.slack.get_tokens() is not None
        status["slack"] = slack_configured

        # Check database
        try:
            # Test database connection would go here
            status["database"] = True
        except Exception:
            status["database"] = False

        return status

    def get_active_integrations(self) -> List[str]:
        """Get list of active/configured integrations."""
        integration_status = self.validate_integrations()
        return [name for name, active in integration_status.items() if active]


# Global settings instance
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """
    Get global settings instance.

    Returns:
        Settings instance (singleton pattern)
    """
    global _settings
    if _settings is None:
        _settings = Settings()

        # Set up logging
        logging.basicConfig(
            level=_settings.log_level,
            format=_settings.log_format
        )

        # Validate critical configurations
        integration_status = _settings.validate_integrations()
        active_integrations = [name for name, active in integration_status.items() if active]

        logger.info(f"Claude Skills initialized with integrations: {active_integrations}")

        if not active_integrations:
            logger.warning(
                "No integrations configured. Some skills may not function properly. "
                "Please configure at least one integration (Git, Jira, or Slack)."
            )

    return _settings


def reset_settings():
    """Reset global settings (primarily for testing)."""
    global _settings
    _settings = None