# Local Setup Guide (Windows PowerShell)

## Prerequisites

- Windows 10/11 with Docker Desktop, Docker Compose, and WSL 2 for the local dependency containers
- Python 3.12
- Node.js compatible with the frontend toolchain (Node 24 was used in the latest recorded verification)

The API and frontend run directly in separate terminals. Compose starts PostgreSQL, Redis, and Mailpit only.

## Configure environment

From the project root, create `.env` only if one does not already exist. This preserves existing credentials and configuration:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Set a strong local `SECRET_KEY` and `POSTGRES_PASSWORD`. Compose requires the latter. The backend loads the root `.env`; do not commit it. The Vite frontend reads its own env files or process environment, not the root file by default. `VITE_API_BASE_URL` defaults in the frontend to the local API; production builds require HTTPS.

## Start local dependencies

From the repository root:

```powershell
docker compose config -q
docker compose up -d --wait postgres redis mailpit
docker compose ps
```

The Compose ports bind to loopback. Mailpit's inbox is available at `http://localhost:8025`; its SMTP port is `1025`. No database reset or volume deletion is required for normal setup.

## Backend

In a new PowerShell terminal:

```powershell
Set-Location backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m alembic upgrade head
python -m uvicorn app.main:app --reload
```

The application settings load the `.env` at the repository root. The local database defaults to `voicedesk`; Alembic migrations affect the configured application database. Do not point setup or migrations at production data.

## Frontend

In a second PowerShell terminal:

```powershell
Set-Location frontend
npm ci
npm run dev
```

Open `http://localhost:5173`. The backend API is at `http://localhost:8000`; OpenAPI UI is `http://localhost:8000/docs`.

## Tests and checks

Backend dependencies must be installed in the activated backend virtual environment:

```powershell
Set-Location backend
.\.venv\Scripts\Activate.ps1
python -m pytest -q
python -m pip check
```

PostgreSQL integration tests require `VOICEDESK_TEST_DATABASE_URL` and are intentionally restricted to the database named `voicedesk_test`; they verify its Alembic revision. Never substitute a production or general development URL. Tests using SQLite do not require Docker.

Frontend:

```powershell
Set-Location frontend
npm ci
npm test -- --reporter=dot
npm run lint
$env:VITE_API_BASE_URL = "https://api.example.test"
npm run build
Remove-Item Env:\VITE_API_BASE_URL
```

The HTTPS value above is a non-routable build-time example, not a real service endpoint. Production builds reject an HTTP API origin.

## Password-reset email

In local Compose configuration, the backend sends SMTP to Mailpit at `localhost:1025` without TLS or authentication. Reset messages are captured at `http://localhost:8025`; they are not sent externally. For production, select an SMTP provider, configure credentials in a secret manager, enable certificate-validated TLS, verify sender-domain DNS and delivery/bounce handling, and test in a controlled staging environment. Do not put credentials in the repository.

## Safety and limitations

- Never overwrite `.env`; do not expose connection strings, tokens, or credentials in logs or documentation.
- Do not use `docker compose down -v`, prune commands, database resets, or destructive migrations for routine setup.
- Confirm Docker and PostgreSQL are available before running migrations or integration tests.
- No live STT/LLM/TTS model, phone provider, audio upload, staff transfer, or production hosting is configured. The voice UI is a text-only mock.
- Production secrets management, HTTPS termination, encrypted/off-host backup retention, recovery objectives, monitoring, and alerting need separate operational setup.
