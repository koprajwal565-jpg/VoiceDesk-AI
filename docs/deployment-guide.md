# Production deployment guide

## Recommended architecture
- Frontend: Vercel or a static host such as Cloudflare Pages.
- API: Render, Fly.io, Railway, or an approved container platform.
- PostgreSQL: managed PostgreSQL with TLS, automated backups, and credentials in a secret manager.
- Redis: managed Redis for authentication and endpoint rate limiting.
- SMTP: a transactional provider with verified DNS and TLS.

The frontend requires `VITE_API_BASE_URL=https://api.example.com`. The API requires
`APP_ENV=production`, `FRONTEND_ORIGIN=https://app.example.com`, a 32-byte-or-longer
`SECRET_KEY`, secure cookies, verified PostgreSQL TLS, and SMTP TLS.

## Database migration
1. Set `DATABASE_URL` only to the approved production database.
2. Run `alembic upgrade head` from `backend`.
3. Verify `alembic current`.
4. Run readiness and smoke tests.

## API container
The Render blueprint in `render.yaml` defines the API container and asks for its
database, Redis, frontend origin, and SMTP settings without embedding credentials.
Set `DATABASE_URL` with PostgreSQL `sslmode=verify-ca` or `verify-full`; provide
all secret values through the hosting platform's secret manager.

Build from `backend/Dockerfile`. Start with:

`uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips=*`

The container health check is `GET /health/ready`.
Build it locally with:

`docker build -t voicedesk-api ./backend`

Before starting, set production environment variables through the hosting platform's
secret manager. Do not bake secrets into the image or Docker context.

## Frontend
Deploy from the repository root to Vercel using `vercel.json`. Set
`VITE_API_BASE_URL` to the public HTTPS API origin in Vercel's project environment
variables. The API must allow the exact HTTPS frontend origin through `FRONTEND_ORIGIN`.
Build the frontend container only with the real HTTPS API origin:

`docker build --build-arg VITE_API_BASE_URL=https://api.example.com -t voicedesk-web ./frontend`

## Persistent storage
The MVP currently does not persist uploaded audio files. Browser recordings are processed
in memory and bounded to `VOICE_AUDIO_MAX_BYTES`. Conversation transcripts are stored in
PostgreSQL. Future object storage will require private encrypted storage and a retention
policy.
