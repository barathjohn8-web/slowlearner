from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    GROQ_API_KEY: str | None = None
    GROQ_MODEL: str = "llama-3.1-8b-instant"
    DATABASE_URL: str = "sqlite:///./dev.db"
    VECTOR_DB: str = "faiss"
    JWT_SECRET: str | None = None
    USE_FAISS: bool = False
    FAISS_INDEX_PATH: str | None = None
    CORS_ORIGINS: str = "http://127.0.0.1:8000,http://localhost:8000"

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()
