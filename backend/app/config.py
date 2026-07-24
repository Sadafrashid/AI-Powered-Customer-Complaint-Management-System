"""
Central application configuration, loaded from environment variables / .env
"""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    groq_api_key: str = ""
    groq_model_primary: str = "gemma2-9b-it"
    groq_model_fallback: str = "llama-3.3-70b-versatile"

    database_url: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/pharma_complaints"

    frontend_origin: str = "http://localhost:5173"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
