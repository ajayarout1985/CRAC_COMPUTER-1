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

The initial revision is an empty baseline. The next revision adds user accounts
and rotating refresh sessions. Migrations use the SQLAlchemy metadata in
`app.core.dependencies.Base`.

## Authentication

- `POST /api/v1/auth/login` returns a short-lived bearer access token and sets
  HttpOnly refresh and CSRF cookies.
- `GET /api/v1/auth/csrf` provides the CSRF token needed to restore a browser
  session after a page reload.
- `POST /api/v1/auth/refresh` rotates the refresh token. It requires the
  matching `crac_csrf` cookie and `X-CSRF-Token` header.
- `POST /api/v1/auth/logout`, `GET /api/v1/auth/me`, and
  `POST /api/v1/auth/password-change` provide session and account operations.
- `GET/POST /api/v1/auth/users` and
  `PATCH /api/v1/auth/users/{user_id}/active` are super-admin-only.
- Access tokens are not stored in the database; refresh tokens are stored only
  as SHA-256 hashes. Passwords are hashed with Argon2id.

Create the first super-admin on the server after applying migrations:

```powershell
python -m app.cli bootstrap-admin
```

The command prompts for the email and password without accepting passwords as
command-line arguments. It refuses to run once any account exists.

Browser clients should keep access and CSRF tokens in memory, send the access
token as a bearer token, and send the CSRF token in `X-CSRF-Token` for refresh
and logout. The HttpOnly cookies and CSRF bootstrap endpoint support separate
frontend/API hosts on the same site. Configure `CORS_ORIGINS` explicitly and
use HTTPS in production.

## Run and test

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
python -m pytest
```

The API is versioned under `/api/v1`; Swagger UI is at `/api/v1/docs` and
ReDoc is at `/api/v1/redoc`. `/api/v1/health` checks database readiness and
`/api/v1/version` reports the service and API versions.
