"""CRAC COMPUTER — FastAPI Application Factory"""

from fastapi import FastAPI

from app.core.config import settings
from app.core.dependencies import Base, SessionLocal


def create_app() -> FastAPI:
    app = FastAPI(
        title="CRAC COMPUTER API",
        version="0.1.0",
        description="Institute Management API for CRAC COMPUTER",
        docs_url="/api/v1/docs",
        redoc_url="/api/v1/redoc",
        openapi_url="/api/v1/openapi.json",
    )

    @app.get("/", include_in_schema=False)
    async def root():
        return {"message": "CRAC COMPUTER API", "version": "0.1.0"}

    @app.get("/health", include_in_schema=False)
    async def health():
        from app.core.dependencies import db_health
        return db_health()

    return app


# Provide a way to get a DB session for startup
def get_db():
    """Get a sync DB session."""
    return SessionLocal()