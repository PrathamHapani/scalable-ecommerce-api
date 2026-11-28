from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

path = Path.cwd()
env_path = path / ".env"


class PaystackConfig(BaseSettings):
    BASE_URL: str = "https://api.paystack.co/"
    SECRET_KEY: str = ""
    CALLBACK_URL: str = "http://127.0.0.1:8000/cart/verify-payment"

    model_config = SettingsConfigDict(
        case_sensitive=True,
        env_prefix="PAYSTACK_",
        env_file=env_path,
        env_file_encoding="utf-8",
        extra="ignore",
    )


class Settings(BaseSettings):
    APP_NAME: str = "E-Commerce API"
    APP_VERSION: str = "0.2.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False

    SQLALCHEMY_DATABASE_URL: str = ""
    TEST_SQLALCHEMY_DATABASE_URL: str = ""
    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 10

    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0

    JWT_SECRET_KEY: str = ""
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRY_TIME: int = 20  # minutes
    REFRESH_TOKEN_EXPIRY_TIME: int = 14  # days
    FORGET_PASSWORD_EXPIRY_TIME: int = 5  # minutes

    STRIPE_PUBLISHABLE_KEY: str = ""
    STRIPE_SECRET_KEY: str = ""

    MAIL_SECRET_KEY: str = ""
    MAIL_FROM: str = Field(
        default="noreply@example.com",
        validation_alias=AliasChoices("MAIL_FROM", "SWIFTBUY_MAIL"),
    )
    MAIL_PORT: int = 465
    SMTP_SERVER: str = "smtp.gmail.com"

    RATE_LIMIT_REQUESTS: int = 60
    RATE_LIMIT_WINDOW_SECONDS: int = 60
    CORS_ORIGINS: str = "*"

    paystack_config: PaystackConfig = PaystackConfig()

    model_config = SettingsConfigDict(
        env_file=env_path,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        if self.CORS_ORIGINS.strip() == "*":
            return ["*"]
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


settings = Settings()
