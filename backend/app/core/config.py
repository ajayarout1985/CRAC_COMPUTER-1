"""CRAC COMPUTER — Application Configuration"""

from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env file."""

    # Application
    app_env: str = Field(default="development", env="APP_ENV")
    log_level: str = Field(default="INFO", env="LOG_LEVEL")

    # Server
    api_host: str = Field(default="127.0.0.1", env="API_HOST")
    api_port: int = Field(default=8000, env="API_PORT")

    # Database
    database_url: str = Field(
        default="postgresql://crac_user:crac_pass@localhost:5432/crac_computer",
        env="DATABASE_URL",
    )

    # Security
    secret_key: str = Field(
        default="change-this-to-a-secret-key",
        env="SECRET_KEY",
    )
    algorithm: str = Field(default="HS256", env="ALGORITHM")
    jwt_access_token_minutes: int = Field(default=30, env="JWT_ACCESS_TOKEN_MINUTES")
    jwt_refresh_token_days: int = Field(default=7, env="JWT_REFRESH_TOKEN_DAYS")

    # CORS — comma-separated list of allowed origins
    cors_origins: str = Field(
        default="http://localhost:4200,http://127.0.0.1:4200",
        env="CORS_ORIGINS",
    )

    # Frontend base URL (for API redirects, password reset, etc.)
    frontend_base_url: str = Field(
        default="http://localhost:4200", env="FRONTEND_BASE_URL"
    )

    # Storage
    storage_root: Path = Field(
        default=Path("./static"),
        env="STORAGE_ROOT",
    )
    public_asset_base_url: str = Field(
        default="http://localhost:8000/static",
        env="PUBLIC_ASSET_BASE_URL",
    )

    # Institute configuration
    institute_name: str = Field(
        default="CRAC COMPUTER", env="INSTITUTE_NAME"
    )
    institute_address: str = Field(
        default="Agarapada, Bhadrak – 756115, Odisha, India",
        env="INSTITUTE_ADDRESS",
    )
    institute_phone: str = Field(
        default="+91-XXXX-XXXXXX", env="INSTITUTE_PHONE"
    )
    institute_email: str = Field(
        default="contact@craccomputer.local", env="INSTITUTE_EMAIL"
    )
    institute_website: str = Field(
        default="http://localhost:8000", env="INSTITUTE_WEBSITE"
    )

    # Currency
    default_currency: str = Field(default="INR", env="DEFAULT_CURRENCY")

    class Config:
        """Pydantic Settings configuration."""

        # Read from .env file and environment variables
        env_file = ".env"
        env_file_encoding = "utf-8"


# Singleton instance
settings = Settings()

# Convenience aliases
API_V1_PREFIX = "/api/v1"
STORAGE_ROOT_PATH = settings.storage_root
PUBLIC_ASSET_BASE_URL = settings.public_asset_base_url
DEFAULT_CURRENCY = settings.default_currency

# Convenience aliases
API_V1_PREFIX = "/api/v1"
STORAGE_ROOT_PATH = settings.storage_root
PUBLIC_ASSET_BASE_URL = settings.public_asset_base_url
DEFAULT_CURRENCY = settings.default_currency