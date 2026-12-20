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

The revisions establish the baseline, add user accounts and rotating refresh
sessions, then add public course, enquiry, certificate-verification, and
rate-limit tables. Migrations use the SQLAlchemy metadata in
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

## Public website API

- `GET /api/v1/public/institute` returns configured institute identity and
  address. Phone, email and website remain unset until official details are
  supplied.
- `GET /api/v1/public/courses` and
  `GET /api/v1/public/courses/{slug}` return published, active courses only.
  The catalogue is empty until courses are created and published.
- `POST /api/v1/public/enquiries` validates and stores enquiries with explicit
  consent. It allows five requests per client IP per hour.
- `POST /api/v1/public/certificate-verification` accepts a verification token
  and returns only approved minimal fields for issued certificates. It allows
  30 requests per client IP per minute; verification tokens are stored as
  SHA-256 hashes.

Rate-limit keys are HMACed with `SECRET_KEY`. Do not trust proxy-supplied
client IP headers unless the deployment proxy is explicitly configured.
The website's privacy and terms pages are clearly marked drafts and must be
reviewed with the institute before production.

## Run and test

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
python -m pytest
```

The API is versioned under `/api/v1`; Swagger UI is at `/api/v1/docs` and
ReDoc is at `/api/v1/redoc`. `/api/v1/health` checks database readiness and
`/api/v1/version` reports the service and API versions.
