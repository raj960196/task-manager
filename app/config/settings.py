# Standard library imports
from typing import TypedDict

# Third-party imports
from pydantic_settings import BaseSettings, SettingsConfigDict


class AllowedOriginResponseDict(TypedDict):
    """
    This is a TypedDict for allowed origin response.
    """
    allow_origins: list
    allow_headers: list
    allow_methods: list


class AppSettings(BaseSettings):
    # APP Configurations
    APP_NAME: str = "Task Manager API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    APP_PREFIX: str = ""

    # CORS Configurations
    ALLOWED_ORIGINS: str = "*"
    ALLOWED_METHODS: str = "*"
    ALLOWED_HEADERS: str = "*"

    # Database Configurations
    DB_URL: str = "sqlite+aiosqlite:///tasks.db"
    DB_ECHO: bool = False
    DB_AUTOFLUSH: bool = False
    DB_AUTOCOMMIT: bool = False

    # Logger Configurations
    LOGGER_NAME: str = "task_manager_logger"
    INTERVAL: int = 1
    LOG_BACKUP_COUNT: int = 7

    # Auth Configurations
    JWT_SECRET_KEY: str = "super_secret_key_for_task_manager_assessment"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_LIFETIME: str = "0,1,0,0"  # 1 hour
    JWT_REMEMBER_ME_LIFETIME: str = "7,0,0,0"   # 7 days
    JWT_VERIFICATION_TOKEN_LIFETIME: str = "1,0,0,0"
    JWT_FORGOT_PASSWORD_TOKEN_LIFETIME: str = "0,0,15,0"

    # Rate Limit Configurations
    RATE_LIMIT_LIMIT: int = 100
    RATE_LIMIT_WINDOW: int = 60

    # Dynamically set the environment file
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def get_allowed_origin_settings(self) -> AllowedOriginResponseDict:
        """
        Function to return allowed origins, headers, and methods.
        """
        return {
            "allow_origins": self.ALLOWED_ORIGINS.split(","),
            "allow_headers": self.ALLOWED_HEADERS.split(","),
            "allow_methods": self.ALLOWED_METHODS.split(","),
        }


# Load settings
app_settings = AppSettings()
