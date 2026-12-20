# Backend

FastAPI service for CRAC COMPUTER. Run commands from this directory.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Copy the repository `.env.example` to `.env` at the repository root or set
environment variables directly. Development and tests default to SQLite;
production settings require a PostgreSQL `DATABASE_URL` and a secret key of at
least 32 characters. PostgreSQL is available locally through the root
`docker-compose.yml`.

## Migrations

```powershell
alembic upgrade head
alembic downgrade -1
```

The initial revision is intentionally an empty baseline: domain tables are
introduced alongside their models in later phases. The migration environment
uses the SQLAlchemy metadata in `app.core.dependencies.Base`.

## Run and test

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
python -m pytest
```

The API is versioned under `/api/v1`; Swagger UI is at `/api/v1/docs` and
ReDoc is at `/api/v1/redoc`. `/api/v1/health` checks database readiness and
`/api/v1/version` reports the service and API versions.
