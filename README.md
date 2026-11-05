# VoiceDesk AI

VoiceDesk AI is a multi-tenant virtual receptionist platform for clinics, hospitals, hotels, restaurants, schools, and SMBs. The current release provides secure business onboarding, business management, appointment/FAQ tools, and a tenant-scoped browser mock receptionist. Real audio processing, external AI providers, telephony, and live staff transfer are not connected.

## Current project status
Phases 1–5.1 provide the project foundation, authentication, tenant-scoped business APIs, responsive UI, and verified local stabilization. Phase 6 currently provides a persisted, provider-independent voice-session foundation with deterministic mock conversation and a text-based browser experience. It is not real-time voice or production-ready. External SMTP delivery, provider integrations, telephony, backup retention/encryption, centralized monitoring, and production deployment remain unverified.

Phases 7–12 are incomplete. Phase 7 now has optional self-hosted LocalAI adapter scaffolding; mocks remain the default, no LocalAI instance/model is configured or running, and no provider calls or customer-data processing were performed. Phases 8–12 remain unimplemented. Their sequence and blockers are recorded in `PROJECT_PROGRESS.md`.

## Phase 6: Voice receptionist foundation (mock)

### Architecture and data flow
- Authenticated requests resolve the caller's business through the existing `get_current_business` dependency. Every session/history query is scoped to that business; message rows have a composite session/business foreign key.
- `VoiceSession` and `VoiceMessage` store status, timestamps, optional customer association, summary, workflow state, and transcript. Alembic migration `20261105_03` adds the tables and indexes.
- The provider contracts in `backend/app/services/voice_providers.py` separate STT, LLM, TTS, and realtime-session management. The current LLM is deterministic and local; STT/TTS explicitly raise unavailable, and the session manager is a no-op. No external provider keys or network calls are used.
- The browser sends typed text to the API, which loads only that business's saved receptionist settings and FAQs, runs the mock workflow, persists user/assistant messages, and returns the transcript. Microphone permission is optional but audio is not recorded, uploaded, transcribed, or spoken.
- Appointment checks reuse existing business-hour and overlap rules. The mock requires an exact future time with timezone, service, name, and phone. A first turn checks availability; a separate `CONFIRM` turn rechecks and only then creates the appointment/customer. Unsupported cancellation/rescheduling and requests for staff are flagged for follow-up; no live transfer/notification is configured.

### Voice APIs
- `POST /api/v1/voice/sessions` — create/start a session and persist a mock greeting.
- `GET /api/v1/voice/sessions?limit=30&offset=0` — tenant-scoped paginated call history.
- `GET /api/v1/voice/sessions/{session_id}` — tenant-scoped transcript.
- `POST /api/v1/voice/sessions/{session_id}/start` — resume an interrupted/failed session; ended sessions cannot restart.
- `POST /api/v1/voice/sessions/{session_id}/messages` — process a text turn.
- `POST /api/v1/voice/sessions/{session_id}/end` — end an active session and persist its summary/status.

No new environment variables are required for mock mode. Standard local setup applies migrations with `py -3.12 -m alembic upgrade head` from `backend`; use only the explicitly configured target database. Voice tests cover SQLite-backed API workflows plus PostgreSQL persistence/tenant boundaries against `voicedesk_test`.

### Current limitations
- This is a mock text simulator, not STT/TTS, streaming audio, a phone call, or a real LLM.
- The optional browser microphone button only requests permission and toggles the local track; it does not process or transmit audio.
- Human handoff is a history flag only. There is no staff alert, transfer, cancellation/reschedule identity verification, or external provider configuration.
- Deterministic FAQ keyword matching is intentionally limited and must not be presented as a production conversational model.
- Do not enable provider integrations or send real calls/emails without explicit configuration, security review, and cost approval.

## Phase 7 progress: optional self-hosted LocalAI adapter

The backend now contains optional LocalAI-compatible adapters for STT, LLM and TTS, while mock providers remain the defaults. The adapters use LocalAI's OpenAI-compatible chat/transcription/speech endpoints. Audio is size- and MIME-checked before transcription; provider timeouts and transient HTTP/network failures have bounded retries and sanitized errors. The model may select a tenant FAQ by ID, but the backend returns the stored FAQ answer verbatim; unsupported factual answers fall back safely. Booking confirmation still requires a pending booking and an exact explicit confirmation, then the backend rechecks availability before commit.

**No LocalAI service was started, no model was downloaded, and no provider API call or customer-data processing was performed.** There is no STT upload API or browser audio pipeline yet; those are Phase 8 work. Usage/token/cost tracking is also not implemented. Real model quality, multilingual accuracy, latency and hardware requirements remain unverified. Keep all provider settings at `mock` until an explicit approval to process the intended data.

Configuration examples (root `.env.example`):

- `VOICE_LLM_PROVIDER`, `VOICE_STT_PROVIDER`, `VOICE_TTS_PROVIDER`: `mock` by default; `localai` is optional.
- `VOICE_LOCALAI_ENABLED`: explicit additional gate, defaults to `false`.
- `LOCALAI_BASE_URL`: defaults to local `http://127.0.0.1:8080`; plaintext HTTP is restricted to local development hosts, and production requires HTTPS plus `LOCALAI_API_KEY`.
- `LOCALAI_LLM_MODEL`, `LOCALAI_STT_MODEL`, `LOCALAI_TTS_MODEL`: model names configured in the self-hosted LocalAI instance.
- `VOICE_LANGUAGE`, `VOICE_TTS_NAME`, `VOICE_TTS_SPEED`, `VOICE_TTS_FORMAT`, `VOICE_PROVIDER_TIMEOUT_SECONDS`, `VOICE_PROVIDER_RETRIES`, `VOICE_AUDIO_MAX_BYTES`: configurable speech locale/output and bounded processing settings.

### Self-hosted option: costs, licensing and deployment
- The LocalAI runtime currently describes itself as open-source MIT-licensed. There is no per-request cloud/API charge when inference is actually run on owned hardware. That is not zero total cost: CPU/GPU hardware, RAM/VRAM, disk/model storage, electricity, administration, security, and backups are the operator's responsibility.
- Every downloaded model and voice has its own license and terms. Check the exact model card/license, commercial-use restrictions, attribution requirements, voice-use/consent conditions, and language coverage before download or use. No specific model is selected or bundled here.
- LocalAI documents OpenAI-compatible chat, audio transcription (including Whisper-family backends), TTS endpoints, CPU images, and Windows Docker/WSL2-compatible container deployment. Model images/weights can be large and initial model installation requires network access. No optional LocalAI service was added to Compose; starting it or downloading weights is a separate, explicit operator action.
- Multilingual STT and TTS capabilities vary by the installed model/backend; validate representative English and Indian-language utterances (including code-switching) with synthetic/test audio before considering real data. Local inference does not by itself establish privacy: protect the host, API key, network, traces, and model storage, and confirm the runtime does not retain or export inputs under the chosen settings.
- Public references consulted (2026-11-05): [LocalAI project](https://localai.io/), [container deployment](https://localai.io/docs/installation/containers/), [text generation API](https://localai.io/docs/features/text-generation/), [audio transcription](https://localai.io/docs/features/audio-to-text/), and [text-to-audio](https://localai.io/docs/features/text-to-audio/). Licensing and capabilities should be rechecked when choosing concrete models.

Latest project-wide local verification (2026-11-05): backend **47 passed**, including PostgreSQL integration using only `voicedesk_test` at `20261105_03`; `py -3.12 -m pip check` and Python syntax validation passed. Frontend **12 tests across 6 files**, lint, HTTPS-configured production build, and Compose validation passed. PostgreSQL, Redis, and Mailpit were healthy; backend `/health` and `/health/ready` returned HTTP 200. Browser layout checks at desktop, tablet, and mobile widths found no horizontal overflow after a small decorative-layout fix; tablet and mobile screenshots were inspected. No authenticated browser CRUD flow was run. See `PROJECT_PROGRESS.md` for audit fixes and verification detail.

The read-only security review reported no confirmed vulnerabilities. This was not penetration testing or a production security certification. Adapter unit tests stub HTTP transport and do not call LocalAI.

Phases 8–12 remain unimplemented: browser audio, telephony, verified cancellation/rescheduling and escalation, subscriptions/billing, database-backed analytics, comprehensive E2E testing, and production readiness. Telephony remains mock-only and billing is not implemented; no phone numbers, payments, or live calls are configured.

## Tech stack
- Frontend: React, TypeScript, Vite, React Router, React Hook Form, Zod, Lucide React, Tailwind CSS
- Backend: FastAPI, SQLAlchemy, Pydantic, Alembic, Argon2, PyJWT
- Database: PostgreSQL; SQLite is used only for isolated tests
- Local services: PostgreSQL, Redis, Mailpit via Docker Compose
- Voice integrations: provider interfaces and local mocks only; no external AI or telephony vendor is selected or configured

## Project structure
- `frontend/` – Public marketing, auth forms, protected dashboard, reusable business-management UI, and typed API clients.
- `backend/` – FastAPI authentication, business, and mock voice-session APIs, SQLAlchemy models, password/email services, migrations, and tests.
- `docs/` – solution architecture, current database schema, setup guide, and API documentation.
- `frontend/src/design-system.css` – shared design tokens, responsive styles, dialogs, notifications, tables, and calendar treatments.

## Get started (Windows PowerShell)
Prerequisites: Docker Desktop with Compose, Python 3.12, and Node.js 24.

### Install Docker Desktop (manual Windows step)
Install Docker Desktop using Docker's [official Windows instructions](https://docs.docker.com/desktop/setup/install/windows-install/). Use the recommended per-user installation and the WSL 2 Linux-container backend. If WSL is not installed, open PowerShell as Administrator, run `wsl --install`, and restart Windows as requested by Microsoft. Ensure hardware virtualization is enabled and the machine meets Docker's current requirements. Start Docker Desktop from the Start menu and wait until it reports that the engine is running. Then open a new PowerShell terminal and verify:

```powershell
wsl --version
docker --version
docker compose version
docker info
```

Docker Desktop installation, WSL enablement, firmware virtualization, and any required Windows restart require manual action.

1. From the project root, copy the root-level `.env.example` (there is no separate `backend/.env.example`) and generate local-only credentials:

   ```powershell
   Copy-Item .env.example .env
   $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
   $secretBytes = New-Object byte[] 32
   $databasePasswordBytes = New-Object byte[] 32
   $rng.GetBytes($secretBytes)
   $rng.GetBytes($databasePasswordBytes)
   $secret = [Convert]::ToBase64String($secretBytes)
   $databasePassword = [Convert]::ToBase64String($databasePasswordBytes)
   $rng.Dispose()
   $envText = Get-Content .env -Raw
   $envText = $envText -replace '(?m)^SECRET_KEY=.*$', "SECRET_KEY=$secret"
   $envText = $envText -replace '(?m)^POSTGRES_PASSWORD=.*$', "POSTGRES_PASSWORD=$databasePassword"
   [System.IO.File]::WriteAllText((Resolve-Path .env), $envText, [System.Text.UTF8Encoding]::new($false))
   ```

   `.env` is git-ignored. Keep production credentials in a secrets manager; do not reuse these local values.
2. Validate the resolved Compose configuration, start infrastructure, and wait for PostgreSQL and Redis health checks:

   ```powershell
   docker compose config
   docker compose up -d --wait postgres redis mailpit
   docker compose ps
   docker inspect --format='{{.Name}}: {{.State.Health.Status}}' voicedesk-postgres voicedesk-redis
   docker logs voicedesk-mailpit --tail 30
   ```

   PostgreSQL, Redis, and Mailpit ports are bound to `127.0.0.1` for local development.
3. In a backend terminal:

   ```powershell
   Set-Location backend
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   python -m alembic upgrade head
   python -m uvicorn app.main:app --reload
   ```
4. In a separate frontend terminal:

   ```powershell
   Set-Location frontend
   npm ci
   npm test
   npm run lint
   $env:VITE_API_BASE_URL = "https://your-api.example.com"
   npm run build
   npm run dev
   ```

   Production builds require `VITE_API_BASE_URL` to be an HTTPS URL. Set it to the deployed HTTPS API origin for production; for local build-only verification, a placeholder such as `https://localhost:8000` passes validation but does not make the local HTTP backend serve HTTPS.
5. Open `http://localhost:5173`; API docs are at `http://localhost:8000/docs`, and local reset emails at `http://localhost:8025`.

To run the backend suite, use `python -m pytest -q` from `backend`. To stop local services, run `docker compose down`; `docker compose down -v` also deletes the local PostgreSQL data volume.

### Real PostgreSQL integration checks
The default backend tests use isolated SQLite. To run the additional real-PostgreSQL API suite, create a **dedicated disposable database named exactly `voicedesk_test`** and set its URL only for the current PowerShell session. For the Compose instance above:

```powershell
docker exec voicedesk-postgres psql -U postgres -d postgres -c "CREATE DATABASE voicedesk_test"
$escapedPassword = [Uri]::EscapeDataString($databasePassword)
$env:DATABASE_URL = "postgresql+psycopg://postgres:$escapedPassword@localhost:5432/voicedesk_test"
$env:VOICEDESK_TEST_DATABASE_URL = $env:DATABASE_URL
Set-Location backend
python -m alembic upgrade head
python -m pytest tests/test_postgres_integration.py -q
```

Replace the username/password/database host if you changed the Compose settings. The integration test refuses to run unless its target database name is `voicedesk_test`, verifies migrations and DB readiness, exercises auth and CRUD/tenant boundaries against PostgreSQL, closes and reopens the API test client to check persisted rows, and removes only its unique test accounts and related records. It does not restart the PostgreSQL container. PostgreSQL container-restart persistence was separately verified on 2026-11-05 using a temporary uniquely named table and record in `voicedesk_test`; only the PostgreSQL container was restarted, health returned, the record remained, and the temporary table was then removed.

## Authentication
- `GET /health` reports API liveness; `GET /health/ready` checks PostgreSQL and, while auth throttling is enabled, Redis. It returns `503` if either dependency is unavailable.
- `POST /api/v1/auth/register` creates a user and their initial business workspace.
- `POST /api/v1/auth/login` issues a short-lived access JWT and an HttpOnly refresh cookie.
- `POST /api/v1/auth/refresh` rotates a server-tracked refresh session.
- `POST /api/v1/auth/logout` revokes the refresh session and expires the cookie.
- `GET /api/v1/auth/me` returns the authenticated user and business.
- `POST /api/v1/auth/forgot-password` and `/api/v1/auth/reset-password` support single-use, expiring reset tokens sent through SMTP.
- Registration, login, password-reset request, and password-reset completion are rate limited with atomic Redis fixed-window counters per endpoint and client IP. Defaults are 10 requests per 60 seconds; configure `AUTH_RATE_LIMIT_ENABLED`, `AUTH_RATE_LIMIT_REQUESTS`, and `AUTH_RATE_LIMIT_WINDOW_SECONDS`. A limit returns `429` with `Retry-After`. If Redis is unavailable, these routes fail closed with `503`; readiness reports Redis as unavailable too. For reverse-proxy deployments, configure the app server to trust forwarded client IPs only from known proxy addresses, or all clients may share the proxy's limit bucket.
- API docs are available at `http://localhost:8000/docs`.

### Email and password-reset delivery
Local Compose starts Mailpit; the host-run backend uses `SMTP_HOST=localhost` and `SMTP_PORT=1025`, with the captured inbox at `http://localhost:8025`. Password-reset requests return the same generic response whether the account exists or delivery fails. A reset token is single-use and expires after `PASSWORD_RESET_EXPIRE_MINUTES`; when SMTP delivery raises an expected network/protocol error, the pending token is removed and the failure log contains only an event and exception type.

The effective local settings currently point to Mailpit on `localhost:1025` with STARTTLS and SMTP authentication disabled. Production must use a managed SMTP provider or approved relay, a verified sender/domain and deliverability records (SPF, DKIM, and DMARC), TLS (`SMTP_USE_TLS=true`), and a paired username/password when SMTP authentication is used. Keep credentials in a secrets manager, monitor delivery/bounces, use HTTPS for the reset destination, and ensure the frontend/reverse proxy does not log reset-token query strings or send them in referrers/analytics. No real email was sent during Phase 5 verification. The existing `.env` was preserved; its secret values were not inspected or documented.

When an SMTP provider is selected, configure `SMTP_HOST`, the provider's `SMTP_PORT`, `SMTP_FROM_EMAIL` for its verified sender, `SMTP_USE_TLS=true`, and both `SMTP_USER` and `SMTP_PASSWORD` if authentication is required. Put credentials in the deployment secret manager; verify SPF/DKIM/DMARC and perform a controlled staging delivery and bounce check before enabling production password resets. `FRONTEND_ORIGIN` must be the HTTPS origin used to construct reset links. Readiness intentionally checks PostgreSQL and Redis, not SMTP; delivery failures are logged as a sanitized event and exception type and the reset request retains a generic response.

### PostgreSQL backup and non-destructive restore verification
The Windows PowerShell example below uses `pg_dump`/`pg_restore` inside the running PostgreSQL container, writes a custom-format backup to a unique user-local path, and restores only to a newly created database. Before any backup, verify the intended database with `SELECT current_database()` and its Alembic revision. The Phase 5 drill used only `voicedesk_test` at revision `20261103_02`; do not infer that the separate `voicedesk` database has the same schema.

```powershell
$sourceDb = "voicedesk_test"
$identity = docker exec voicedesk-postgres psql -U postgres -d $sourceDb -Atc "SELECT current_database() || '|' || (SELECT version_num FROM alembic_version)"
if ($LASTEXITCODE -ne 0 -or $identity -ne "voicedesk_test|20261103_02") { throw "Unexpected backup source; stop" }
$markerTable = "backup_drill_" + [guid]::NewGuid().ToString("N")
$markerValue = "restore-check-" + [guid]::NewGuid().ToString("N")
docker exec voicedesk-postgres psql -v ON_ERROR_STOP=1 -U postgres -d $sourceDb -c "CREATE TABLE public.$markerTable (marker text PRIMARY KEY); INSERT INTO public.$markerTable VALUES ('$markerValue')"
if ($LASTEXITCODE -ne 0) { throw "Could not create the unique drill marker" }
$sourceTables = @(docker exec voicedesk-postgres psql -U postgres -d $sourceDb -Atc "SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename")
if ($LASTEXITCODE -ne 0) { throw "Could not inspect source schema" }
$backupDir = Join-Path $env:LOCALAPPDATA "VoiceDeskAI\backups"
New-Item -ItemType Directory -Path $backupDir -Force | Out-Null
$backup = Join-Path $backupDir ("voicedesk_test-" + [guid]::NewGuid().ToString("N") + ".dump")
$containerDump = "/tmp/" + [IO.Path]::GetFileName($backup)
docker exec voicedesk-postgres pg_dump -U postgres -d $sourceDb -Fc -f $containerDump
if ($LASTEXITCODE -ne 0) { throw "pg_dump failed" }
docker cp "voicedesk-postgres:$containerDump" $backup
if ($LASTEXITCODE -ne 0) { throw "docker cp failed" }
if ((Get-Item $backup).Length -le 0) { throw "Backup file is empty" }
$restoreDb = "voicedesk_restore_verify_" + [guid]::NewGuid().ToString("N")
$exists = docker exec voicedesk-postgres psql -U postgres -d postgres -Atc "SELECT 1 FROM pg_database WHERE datname = '$restoreDb'"
if ($LASTEXITCODE -ne 0) { throw "Could not check restore target" }
if (($exists | Out-String).Trim() -eq "1") { throw "Restore target already exists; stop" }
docker exec voicedesk-postgres createdb -U postgres $restoreDb
if ($LASTEXITCODE -ne 0) { throw "Could not create isolated restore target" }
docker cp $backup "voicedesk-postgres:$containerDump"
if ($LASTEXITCODE -ne 0) { throw "Could not copy backup into PostgreSQL container" }
docker exec voicedesk-postgres pg_restore --exit-on-error -U postgres -d $restoreDb $containerDump
if ($LASTEXITCODE -ne 0) { throw "Restore failed; preserve the temporary database and investigate" }
$restored = docker exec voicedesk-postgres psql -U postgres -d $restoreDb -Atc "SELECT current_database() || '|' || (SELECT version_num FROM alembic_version)"
if ($LASTEXITCODE -ne 0 -or $restored -ne "$restoreDb|20261103_02") { throw "Restore verification failed; preserve the temporary database" }
$restoredTables = @(docker exec voicedesk-postgres psql -U postgres -d $restoreDb -Atc "SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename")
if ($LASTEXITCODE -ne 0 -or ($sourceTables -join '|') -ne ($restoredTables -join '|')) { throw "Restored schema differs; preserve the temporary database" }
$restoredMarker = docker exec voicedesk-postgres psql -U postgres -d $restoreDb -Atc "SELECT marker FROM public.$markerTable"
if ($LASTEXITCODE -ne 0 -or $restoredMarker -ne $markerValue) { throw "Representative marker failed; preserve the temporary database" }
# Drop only this drill-created database after schema and representative data have been verified.
docker exec voicedesk-postgres dropdb -U postgres $restoreDb
if ($LASTEXITCODE -ne 0) { throw "Could not remove the verified drill-created database" }
docker exec voicedesk-postgres psql -v ON_ERROR_STOP=1 -U postgres -d $sourceDb -c "DROP TABLE public.$markerTable"
if ($LASTEXITCODE -ne 0) { throw "Could not remove the drill-created marker table" }
docker exec voicedesk-postgres rm -f $containerDump
if ($LASTEXITCODE -ne 0) { throw "Could not remove the in-container dump copy" }
```

Never use `pg_restore --clean`, restore over an existing database, delete/prune volumes, or drop any database except the uniquely named database created by the current successful drill. If a restore check fails, leave that temporary database intact for investigation. Dump files contain application data; restrict access, encrypt backups, retain copies off-host, and define recovery objectives before production use.

For production, encrypt the dump before it leaves the trusted database host or use a managed backup service with customer-controlled encryption keys. Suitable deployment choices include a cloud KMS-backed object-store encryption policy, or an approved `age`/GPG key workflow with keys stored separately from backups. BitLocker protects a local Windows volume at rest but is not a substitute for encrypted off-host copies. Define an automated retention schedule (for example, daily snapshots plus tested monthly retention) based on approved RPO/RTO, monitor backup job success, and periodically restore into an isolated database. No backup encryption, off-host copy, automated retention, or production restore was configured or tested in this local review.

**Verified local drill:** created and validated a `voicedesk_test` backup at revision `20261103_02`, restored to `voicedesk_restore_verify_b24f0fd3d2294c0d8c56641f84086933`, matched all 10 public tables and verified a unique marker record, then dropped only that temporary restore database and the marker table created for the drill. The retained custom-format dump is `C:\Users\PRAJWAL K O\AppData\Local\VoiceDeskAI\backups\voicedesk_test-b24f0fd3d2294c0d8c56641f84086933.dump` (21,119 bytes). PostgreSQL volume and pre-existing databases were not removed or reset. This one local drill does not verify production backup encryption, off-host retention, schedule, or RPO/RTO.

### Production deployment checklist
- `APP_ENV` must be explicitly set to `development` or `production`; there is no implicit default. Set `APP_ENV=production`, a unique secret-manager-provided `SECRET_KEY` (at least 32 bytes), `COOKIE_SECURE=true`, and an HTTPS-only `FRONTEND_ORIGIN`.
- Serve the frontend and API only over HTTPS. Production builds require build-time `VITE_API_BASE_URL` and fail unless it is a valid HTTPS URL without embedded credentials, query, or fragment. Production frontend requests also enforce HTTPS.
- Configure PostgreSQL TLS with `POSTGRES_SSLMODE=verify-full` (or `verify-ca`) and install/validate the corresponding CA certificates. If using `DATABASE_URL`, include `sslmode=verify-full` or `verify-ca`. Do not reuse local Compose credentials.
- Keep `AUTH_RATE_LIMIT_ENABLED=true`; set trusted proxy addresses narrowly so client-IP throttling cannot be spoofed. Store database, SMTP, Redis, and signing secrets in a managed secret store.
- Apply Alembic migrations as an explicit deployment/release step with a verified target database; API startup does not auto-run migrations. Compose provides local PostgreSQL, Redis and Mailpit only, with restart policies, local PostgreSQL persistence, loopback-bound ports, and health checks; it is not a production application deployment.
- Configure centralized access-controlled logs, alerting, metrics, and monitoring for PostgreSQL, Redis, SMTP delivery, and the hosting platform. These external production controls were not exercised locally.
- STARTTLS uses the system trust store and certificate/hostname verification. Local Mailpit remains configured without TLS; no email was sent during review.

### Compose and operational limits
Compose runs only local PostgreSQL, Redis, and Mailpit; no API/frontend deployment or service `depends_on` orchestration is defined. The inspected containers use `unless-stopped`. PostgreSQL has a named persistent volume and a `pg_isready` health check; Redis has a `redis-cli ping` health check and an image-created anonymous `/data` volume; Mailpit's current image supplies a `/mailpit readyz` health check and has no configured persistent inbox volume. Host ports are loopback-bound. Redis rate-limit state and Mailpit inbox persistence across container replacement are not production guarantees. Health checks establish local process/service readiness only, not alert delivery or application end-to-end health.

### Logging and monitoring
API error logs use event/key-value fields and include only the HTTP method/route template or a dependency event and exception type. They deliberately omit exception text and traceback to avoid logging SQL parameters, SMTP responses, request data, credentials, or tokens. `/health` is liveness; `/health/ready` checks PostgreSQL and Redis when rate limiting is enabled. SMTP is not a readiness dependency; delivery failures are surfaced through sanitized logs and the generic password-reset response. Production still needs centralized log collection with access controls/retention, alerting, metrics/traces, and infrastructure monitoring; do not enable request-body/header logging or log reset URLs.

## Phase 3 API coverage
- Business profile: `GET/PUT /api/v1/business`.
- Receptionist configuration: `GET/PUT /api/v1/receptionist`.
- Customers: `GET/POST /api/v1/customers`, `GET/PUT/DELETE /api/v1/customers/{customer_id}`.
- Appointments: `GET/POST /api/v1/appointments`, `GET/PUT/DELETE /api/v1/appointments/{appointment_id}`, and `POST /api/v1/appointments/{appointment_id}/cancel`.
- FAQs: `GET/POST /api/v1/knowledge/faqs`, `GET/PUT/DELETE /api/v1/knowledge/faqs/{faq_id}`.
- Business-management requests require authentication and are scoped to the user's owned business. Appointment/customer references are tenant-constrained, and active appointment conflicts return `409`.

## Phase 4 UI/UX coverage
- Public site: landing, product capabilities, how it works, industries, pricing status, FAQ, contact, and footer.
- Authentication: responsive sign-up, login, forgot-password, and reset-password flows with validation, password visibility, and error states.
- Dashboard: responsive sidebar/mobile drawer, account menu, overview with real upcoming appointments, and clear unavailable-feature status.
- Business management: profile, working hours/timezone, receptionist preferences, searchable/filterable customers, customer details, appointment list/calendar, and searchable FAQ management.
- Shared interaction patterns: accessible dialogs and delete confirmations, toast notifications, loading/error/empty states, retry controls, and pagination where supported by the API.
- Receptionist configuration stores preferences only; it does not place or receive calls.

## Phase 6 UI and verification
- Dashboard includes a responsive Live voice lab and Call history page. The simulator clearly labels text replies as mock and exposes permission/error/processing/session states without representing microphone input as recognized speech.
- **Passed:** Alembic migration applied forward to the explicitly verified `voicedesk_test` database only; final revision `20261105_03`. The PostgreSQL integration test verifies voice FAQ response, cross-tenant denial, end status, and transcript persistence across client restart.
- **Passed:** Backend full suite: 38 tests, including PostgreSQL integration against only `voicedesk_test`; `py -3.12 -m pip check`: no broken requirements.
- **Passed:** Frontend tests: 10 across 6 files; `npm run lint`; production `npm run build` with `VITE_API_BASE_URL=https://localhost:8000`.
- **Passed:** `docker compose config -q`; PostgreSQL, Redis, and Mailpit were healthy in the Windows PowerShell execution environment.
- **Not implemented / not tested:** Real STT/TTS/LLM providers, streaming audio, telephony, live handoff, external SMTP delivery, production deployment, and paid services. This verification does not establish production readiness.

## Validation
- Frontend production build: `npm run build`.
- Frontend lint: `npm run lint`.
- Frontend automated auth/customer/appointment/FAQ flows: `npm test`.
- Backend tests (CRUD, authentication, security, tenancy, health/readiness): `python -m pytest -q`.
- PostgreSQL migration SQL generation: `python -m alembic upgrade head --sql` from `backend`.
- Backend pinned-dependency scan: `python -m pip_audit -r requirements.txt --no-deps --disable-pip` (install `pip-audit` separately if needed).
- npm dependency scan: `npm audit`.
- For a production frontend build in Windows PowerShell, set `$env:VITE_API_BASE_URL` to the real HTTPS API origin before `npm run build`; the build intentionally fails if this is missing or insecure.
- **Passed (2026-11-05):** In the Windows PowerShell execution environment, Docker 29.9.2/Linux and Compose v5.6.1 worked; `docker compose config --quiet` passed, and PostgreSQL, Redis, and Mailpit were healthy. The current PowerShell process was not verified as VS Code's integrated terminal.
- **Passed:** `voicedesk_test` was verified at `20261103_02`. A uniquely tagged record survived a normal restart of only the PostgreSQL container. The safe backup/restore drill matched the schema/revision and marker record in a unique temporary DB, then removed only its own temporary DB/table. The retained dump is recorded above. No existing database or volume was deleted/reset.
- **Passed:** Backend 35 tests (including PostgreSQL integration) using only `voicedesk_test`; `py -3.12 -m pip check`; `pip-audit -r requirements.txt --no-deps --disable-pip` found no known vulnerabilities; frontend 9 tests across 5 files, lint, production build, and full `npm audit` including development dependencies (0 vulnerabilities). `npm audit --omit=dev` also reported 0 vulnerabilities. Production HTTPS/database-TLS/environment configuration tests passed. A production build rejected an HTTP API URL and succeeded with an HTTPS URL.
- **Passed:** SMTP STARTTLS now uses a default certificate-verifying SSL context; a mock-only test verifies certificate and hostname validation without sending email. Production configuration with no explicit `APP_ENV` or an unrecognized environment now fails validation.
- **Failed, resolved:** Initial backend URL/config test attempts failed due redacted URL rendering and settings tests inheriting `DATABASE_URL`. Corrected the ephemeral test URL and isolated test configuration; the final backend suite passed. No migration or destructive database operation resulted from failed attempts.
- **Skipped intentionally:** No real SMTP email/provider delivery, external production deployment, or paid/external monitoring was used.
- **Unverified:** Production SMTP setup/deliverability, encrypted/off-host backup retention and recovery objectives, centralized monitoring/alerting, production TLS certificates/secrets management, and whether VS Code's integrated terminal shares this execution environment. Local verification does not establish production readiness.
- Historical environment checks from 2026-11-04 reported Docker and WSL unavailable. They are superseded by the successful Windows PowerShell verification above.

## Notes
- The mock voice session/transcript APIs are implemented; real AI/voice providers, audio processing, telephony, live handoff, integrations, analytics, billing, and production deployment are not implemented.
- The receptionist's saved instructions and availability are consumed by the deterministic mock workflow, not a live AI or telephony service.
- PostgreSQL migration and CRUD/tenant integration have now been verified against the dedicated local `voicedesk_test` database. The default backend tests continue to use isolated SQLite; the full run also included the opt-in PostgreSQL integration test.
- Docker engine, Compose configuration, service health, PostgreSQL migration/integration/restart persistence, and one isolated local backup/restore drill were verified on 2026-11-05 in the Windows PowerShell execution environment. Production backup scheduling/retention, centralized monitoring, and deployment operations remain unverified.
- Frontend Vitest/Testing Library tests exercise authentication, customer, appointment, FAQ, and mock voice UI flows with API boundary stubs; backend API persistence and tenant tests are separate.
- Redis-backed authentication rate limiting and safe exception logging are implemented with tests. Production HTTPS, secure cookie, SMTP TLS, and verified PostgreSQL TLS requirements are enforced by configuration. Local Phase 5 verification is complete; external production SMTP, backup retention, centralized monitoring, and deployment operations remain outstanding.
- Mailpit is a local development mail catcher, not a production email service.
- Set `COOKIE_SECURE=true` behind HTTPS in production and configure `FRONTEND_ORIGIN`, `VITE_API_BASE_URL`, `POSTGRES_SSLMODE=verify-full` (with CA certificates), SMTP, database credentials, and a strong `SECRET_KEY`.

### Historical Docker/WSL environment diagnosis (2026-11-04)
Checks at that time reported Docker and WSL unavailable in the execution environment. This historical diagnosis was superseded by the successful Windows PowerShell verification on 2026-11-05 above; it is not the current infrastructure status.
