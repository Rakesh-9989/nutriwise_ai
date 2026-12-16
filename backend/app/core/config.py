from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env."""

    APP_NAME: str = "NutriWise"
    MONGODB_URI: str = "mongodb://localhost:27017/"
    DATABASE_NAME: str = "nutriwise"
    FRONTEND_URL: str = "http://localhost:5173"
    JWT_SECRET: str = "replace_with_a_random_secret"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    OPENAI_API_KEY: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )


settings = Settings()
