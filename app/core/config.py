from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "LLM Firewall"
    PROJECT_VERSION: str = "0.1.0"
    
    # Provider Settings
    OPENAI_API_KEY: str | None = None
    
    # Redis Settings
    REDIS_URL: str = "redis://localhost:6379"
    
    # PostgreSQL Settings (Production)
    # DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/llm_firewall"
    
    # SQLite Settings (Local MVP)
    DATABASE_URL: str = "sqlite+aiosqlite:///./firewall.db"

    # JWT Authentication Settings
    SECRET_KEY: str = "super_secret_enterprise_fw_key"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    
    # Static Admin Identity (For MVP default setup)
    ADMIN_USERNAME: str = "admin"
    # Plain text for MVP (fallback used in verify_password):
    ADMIN_PASSWORD_HASH: str = "password123"
    
    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()
