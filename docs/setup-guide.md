# VoiceDesk AI Setup Guide

## Prerequisites
- Node.js 18+
- Python 3.12
- PostgreSQL 16+
- Redis 7+
- Docker and Docker Compose

## Environment setup
1. Copy `.env.example` to `.env`.
2. Replace `SECRET_KEY` with a randomly generated secret.
3. Configure PostgreSQL and SMTP as needed. Docker Compose provides local PostgreSQL and Mailpit.
4. Leave AI provider values empty until those features are implemented.

## Frontend setup
```bash
cd frontend
npm install
npm run dev
```

## Backend setup
From PowerShell:
```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m alembic upgrade head
python -m uvicorn app.main:app --reload
```

## Database setup
```bash
docker compose up -d postgres redis mailpit
```

Mailpit captures local reset-password messages at `http://localhost:8025`. Configure `SMTP_HOST=localhost` and `SMTP_PORT=1025` when the backend runs on the host machine.

## Testing
```powershell
cd backend
python -m pytest -q
```
```powershell
cd frontend
npm run build
npm run lint
```

## Notes
- AI and voice features require external credentials and are not implemented yet.
- Auth routes require PostgreSQL and the Alembic migration; tests use an isolated in-memory SQLite database.
