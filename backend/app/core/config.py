from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "FlowPilot AI"
    APP_ENV: str = "development"
    DEBUG: bool = False
    API_PREFIX: str = "/api"

    # Security
    JWT_SECRET_KEY: str = "dev-only-change-me-in-production-32-bytes-minimum"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    # Optional Fernet key (32 urlsafe base64 bytes). Derived deterministically from JWT_SECRET_KEY if empty.
    ENCRYPTION_KEY: str = ""

    # Database
    DATABASE_URL: str = "postgresql+psycopg2://flowpilot:flowpilot@localhost:5432/flowpilot"

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173"

    # AI / OpenAI
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_TIMEOUT_SECONDS: float = 30.0

    # Knowledge / Storage
    STORAGE_DIR: str = "./storage"
    MAX_UPLOAD_SIZE_MB: int = 10
    CHUNK_SIZE: int = 800
    CHUNK_OVERLAP: int = 150
    ALLOW_LOCAL_EMBEDDING_FALLBACK: bool = True

    # Workflow Engine
    DEFAULT_NODE_TIMEOUT_SECONDS: float = 20.0
    MAX_EXECUTION_SECONDS: float = 120.0
    ALLOW_PRIVATE_NETWORK_REQUESTS: bool = False

    # Email
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = "noreply@flowpilot.local"
    SMTP_USE_TLS: bool = True
    ALLOW_MOCK_EMAIL: bool = True

    # Rate Limiting
    RATE_LIMIT_REQUESTS: int = 120
    RATE_LIMIT_WINDOW_SECONDS: int = 60

    # Demo Seeding
    SEED_DEMO_DATA: bool = True
    DEMO_ADMIN_EMAIL: str = "admin@flowpilot.ai"
    DEMO_ADMIN_PASSWORD: str = "FlowPilot!2026"

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def uploads_dir(self) -> str:
        return f"{self.STORAGE_DIR}/uploads"

    @property
    def faiss_dir(self) -> str:
        return f"{self.STORAGE_DIR}/faiss"


@lru_cache
def get_settings() -> Settings:
    return Settings()
