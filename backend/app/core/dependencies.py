"""CRAC COMPUTER — Core Dependencies and Database Session"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from typing import Generator

from app.core.config import settings

# Create engine from DATABASE_URL (SQLite for local, PostgreSQL for prod)
# SQLite: use `sqlite:///` prefix; for async support add `?asyncio`
# Important: SQLite with check_same_thread=False allows multi-threaded access
engine_kwargs = {}
if settings.database_url.startswith("sqlite"):
    engine_kwargs["connect_args"] = {"check_same_thread": False}

sync_engine = create_engine(
    settings.database_url,
    echo=False,
    **engine_kwargs,
)

# Session factory
SessionLocal = sessionmaker(
    bind=sync_engine,
    autoflush=False,
    autocommit=False,
)

# Base model class
Base = declarative_base()


# Dependency to get DB session (sync generator for FastAPI Depends)
def get_db() -> Generator:
    """Yield a sync DB session, ensuring it's closed after use."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Health check query
def db_health() -> dict:
    """Return DB health status."""
    try:
        with sync_engine.connect() as conn:
            conn.exec_driver_sql("SELECT 1")
        return {"status": "ok", "message": "Database connection healthy"}
    except Exception as e:
        return {"status": "error", "message": str(e)}