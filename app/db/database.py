from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.core.config import settings

# Determine if we use SQLite or Postgres based on the URL
# For local dev without docker, async sqlite is often easiest: "sqlite+aiosqlite:///./firewall.db"
# For production: "postgresql+asyncpg://user:pass@host/db"
engine = create_async_engine(
    settings.DATABASE_URL, 
    echo=False, 
    # specific arguments for sqlite concurrency
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {}
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine, 
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)

async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
