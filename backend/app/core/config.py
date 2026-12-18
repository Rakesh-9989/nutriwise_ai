from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env."""

    APP_NAME: str = "NutriWise"
    APP_ENV: str = "development"
    MONGODB_URI: str = "mongodb://localhost:27017/"
    DATABASE_NAME: str = "nutriwise"
    FRONTEND_URL: str = "http://localhost:5173"
    SERVE_FRONTEND: bool = False
    FRONTEND_DIST_DIR: str = ""
    JWT_SECRET: str = "replace_with_a_random_secret"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    OTP_DELIVERY_CHANNEL: str = ""
    BREVO_API_KEY: str = ""
    BREVO_SENDER_EMAIL: str = ""
    BREVO_SENDER_NAME: str = "NutriWise"
    BREVO_API_URL: str = "https://api.brevo.com/v3/smtp/email"
    SMTP_HOST: str = "smtp-relay.brevo.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_SENDER: str = ""
    SMTP_SENDER_NAME: str = "NutriWise"
    OTP_EXPIRE_MINUTES: int = 10

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )


settings = Settings()
