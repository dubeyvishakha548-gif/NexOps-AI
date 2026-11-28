from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "NexOps AI"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False
    ENABLE_SCHEDULER: bool = False

    DATABASE_URL: str = "sqlite:///./nexops_ai.db"
    SECRET_KEY: str
    ADMIN_EMAIL: str | None = None

    CORS_ORIGINS: str = "http://localhost:5173"

    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2:3b"
    OLLAMA_TIMEOUT_SECONDS: float = 45.0

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
