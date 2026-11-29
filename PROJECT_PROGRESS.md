# Project Progress

## Final production sprint (2026-11-28)

- The incorrect `httpx2`-only backend dependency entry was corrected and validated alongside `httpx`.
- The backend virtual environment was recreated with the documented Python 3.12 runtime.
- Backend suite: 50 passed, 1 PostgreSQL integration test skipped in SQLite runs.
- Dedicated PostgreSQL database `voicedesk_test` was created and migrated to Alembic head `20261124_08`.
- PostgreSQL integration test: passed.
- Frontend unit tests: 12 passed across 6 files.
- Frontend lint: passed with no warnings.
- Playwright Chromium workflow: passed against the real API and PostgreSQL database.
- Handoff statuses now include `rejected`; staff assignment, priority, history, notifications and tenant isolation are implemented.
- Receptionist session, AI, token, audio, STT and TTS limits are enforced by backend usage accounting.
- Real LocalAI/STT/TTS provider credentials and production hosting remain external configuration tasks.

## Current verified snapshot (2026-11-24)

This summary supersedes contradictory early-phase assumptions below; the dated phase entries are historical checkpoints, not current environment status.

- **Repository:** The local `main` branch was checked against `origin/main` before this documentation work and matched. Documentation and assets are local, uncommitted changes; no commit or push was made. `.env` was not read, overwritten, or modified and remains ignored by Git.
- **Latest verification:** Backend tests: 46 passed, 1 PostgreSQL-only integration test skipped because `VOICEDESK_TEST_DATABASE_URL` was not set. Frontend: 12 passed across 6 files. Oxlint, the production build with an HTTPS test API origin, Python syntax checks, `pip check`, Compose config validation, and offline Alembic SQL generation passed. No backend/frontend source defect was identified in this run.
- **Local app and screenshots:** The API and Vite frontend were started locally. Health endpoints responded, and four new genuine browser screenshots (landing, login, registration, dashboard) were captured using a synthetic account and an isolated SQLite preview database outside the repository. Together with the existing actual UI captures, `docs/assets/screenshots/` contains 16 screenshots. No real customer data, external AI, email delivery, or phone call was used.
- **Documentation and diagrams:** README now includes setup, stack, features, API overview, status, roadmap, relative screenshot links, and diagrams. Five Mermaid sources and five corresponding SVG assets cover system architecture, application workflow, text mock receptionist, database ER, and local deployment.
- **Production status:** Not production-ready or deployment-certified. External SMTP delivery, live audio/AI/telephony, off-host encrypted backup policy and retention, recovery objectives, centralized monitoring/alerting, and production deployment remain unverified or unconfigured. See the Phase 5 and Phase 6 notes below.
- **Current implementation update:** Phase 8 guarded appointment cancellation/rescheduling and Phase 9 tenant-scoped human handoff are implemented. Phase 10/11 now include a provider-gated browser audio route, MediaRecorder client path, and tenant-scoped provider usage ledger; LocalAI remains disabled by default and no model was downloaded or contacted.
- **Current verification:** Backend suite **49 passed, 1 PostgreSQL-only test skipped** because `VOICEDESK_TEST_DATABASE_URL` is not configured in this shell. Frontend suite **12 passed across 6 files**, lint and HTTPS-configured production build passed. Alembic offline SQL reaches `20261124_06`. No database, volume, `.env`, provider, or external service was modified.
- **Latest implementation:** Added a tenant-scoped `/api/v1/analytics/summary` endpoint backed by live customer, appointment, receptionist-session, handoff, and provider-usage tables. The dashboard Analytics route now displays those real counts and explicitly avoids sample data.
- **Latest verification:** After the analytics change, backend tests remained **49 passed, 1 skipped**; frontend tests remained **12 passed**, with lint and the HTTPS-configured production build passing. `git diff --check` passed.
- **Implementation status on 2026-11-24:** Staff handoff UI, notification reads, monthly usage counters/limits, usage history, analytics, deployment files, PostgreSQL test guards, and Playwright harness were added. No real provider, SMTP, paid service, production database, or deployment was used.
- **Actual final local verification:** Backend **50 passed, 1 skipped**; frontend **12 passed across 6 files**; lint passed with one non-blocking React effect warning; HTTPS production build passed; Python syntax and `pip check` passed; Docker Compose and offline Alembic SQL generation passed. PostgreSQL and Playwright are CONFIGURATION REQUIRED: `VOICEDESK_TEST_DATABASE_URL` is not set.

## Phase 1: Project Foundation and Architecture
Status: Completed and validated

### Completed tasks
- Inspected the workspace and confirmed it was empty.
- Defined the product scope and SaaS architecture for VoiceDesk AI.
- Chose the core technology stack: React + TypeScript + Vite frontend, FastAPI + SQLAlchemy backend, PostgreSQL + Redis. Gemini and LiveKit appeared in early planning only; neither is integrated.
- Created the initial project structure and environment configuration.
- Added architecture and database design docs.
- Scaffolded the frontend application shell and backend API skeleton.
- Validated the frontend production build and the backend health tests.

### Validation summary
- Frontend: `npm run build` succeeded.
- Backend: `py -3.12 -m pytest tests/test_health.py -q` succeeded.

### Important notes
- External AI providers and telephony services remain optional and will be integrated only when API credentials are available.
- The current codebase is a foundation and should remain modular for later feature implementation.

## Phase 2: Landing Page, Authentication, and Dashboard
Status: Completed and validated

### Completed
- Responsive public landing page with navigation, hero, feature highlights, setup steps, industries, concept-only product previews, FAQ, and footer.
- Responsive sign-up, login, forgot-password, and reset-password screens with Zod validation and API error states.
- Registration-time business onboarding (business name and industry).
- FastAPI auth endpoints with Argon2 password hashing, access JWTs, HttpOnly refresh cookies, database-backed refresh rotation/revocation, and password reset email delivery.
- SQLAlchemy user, business, refresh-session, and password-reset token models plus Alembic migration.
- Authenticated dashboard shell with responsive sidebar, navigation, sign-out, business profile, and truthful empty states for features not implemented yet.
- Local Mailpit service for testing password reset email.
- Backend authentication tests for registration, validation, login, protected profile, refresh rotation, logout, and password reset.
- Browser smoke-tested mobile navigation, form validation, registration-to-dashboard, and logout using a temporary local SQLite database.
- Upgraded Zod to the patched v4 line after an audit finding.

### Phase 2 completion notes
- AI/voice, calls, customers, appointments, knowledge base, analytics, settings editing, rate limiting, and production email delivery are not implemented.
- Dashboard sections outside the initial business profile are navigation shells with clear no-data/integration states, not working domain modules.
- Billing is not enabled.
- At the time of this phase's validation, Docker was unavailable in the execution environment, so Compose services could not be started or validated. The PostgreSQL migration was validated by generating offline SQL; it was not applied to a live PostgreSQL server.

### Validation summary
- Frontend production build: passed.
- Frontend lint: passed.
- Backend tests: 8 passed.
- Alembic offline SQL generation: passed.
- Browser UI/API smoke test (temporary SQLite): registration, dashboard, and logout passed.
- `npm audit`: 0 vulnerabilities.

## Phase 3: Core Business Management
Status: Implemented; automated checks pass. Live PostgreSQL validation remains pending; the earlier phase validation environment did not have Docker available.

### Completed
- Added Alembic migration `20261103_02` for business settings, receptionist settings, customers, appointments, and FAQs.
- Added authenticated REST APIs with Pydantic validation, business-scoped data access, conflict/not-found handling, search, CRUD, and appointment cancellation.
- Enforced same-business appointment/customer references with a composite database foreign key. Appointment writes serialize per business and reject overlapping active appointments.
- Added connected responsive dashboard pages for business settings, receptionist configuration, customers, appointments, and FAQs, with loading, empty, error, and success states.
- Added tenant-isolation and CRUD tests, plus required-field validation coverage.
- Updated API, database, and setup documentation to reflect the implemented routes and schema.

### Validation summary
- Frontend `npm run lint`: passed with 0 warnings.
- Frontend `npm run build`: passed.
- Backend `py -3.12 -m pytest -q`: 16 passed; one upstream Starlette/AnyIO deprecation warning.
- Backend `py -3.12 -m alembic upgrade head --sql`: passed for the full PostgreSQL migration chain.
- Live PostgreSQL migration/operation and browser smoke tests were not run in this environment.

### Remaining limitations
- Receptionist settings are persisted configuration only; no AI or telephony runtime consumes them yet.
- Services are appointment text labels, not entries in a service catalog.
- Appointments cannot overlap active appointments but no PostgreSQL exclusion constraint is present.
- Calls/transcripts, AI voice, analytics, billing, team members, document knowledge ingestion, and production deployment remain unimplemented.

## Phase 4: Complete UI/UX Development
Status: Implemented; frontend/backend automated checks and browser smoke tests pass. Live PostgreSQL validation remains pending.

### Completed
- Audited the public, authentication, and dashboard route surfaces and updated the interface to a consistent B2B SaaS design system with neutral backgrounds, navy typography, restrained teal accents, responsive layouts, and Lucide icons.
- Completed the public landing page sections for features, how it works, industries, product preview, pricing availability, FAQ, contact, and footer without invented pricing, metrics, or testimonials.
- Refined sign-up, login, forgot-password, and reset-password pages with responsive layouts, accessible labels, validation/error states, and password visibility controls.
- Improved authenticated navigation with responsive mobile drawer behavior, keyboard Escape handling, account menu/sign-out, and a real-data overview instead of sample activity or metrics.
- Added reusable accessible dialogs, destructive confirmations, notifications, and consistent retry, loading, empty, and error states.
- Improved customers with email/phone filters, pagination, details, add/edit dialogs, and confirmed deletion; extended the API client and customers endpoint to support the filters.
- Improved appointments with list/calendar views, timezone-aware dates, details, status filtering, pagination, add/edit, cancellation, and confirmed deletion.
- Reorganized FAQ management with search, add/edit/delete dialogs, and clear empty/error states. Added save feedback/retry controls to business and receptionist settings.
- Updated README with current feature status, APIs, limitations, and verification instructions.

### Validation summary
- Frontend `npm run lint`: passed.
- Frontend `npm run build`: passed (TypeScript build and Vite production bundle).
- Backend `py -3.12 -m pytest -q`: 17 passed; one upstream Starlette/AnyIO deprecation warning.
- Backend `py -3.12 -m alembic upgrade head --sql`: passed for the full PostgreSQL migration chain.
- Browser smoke tests against a temporary SQLite-backed API: signup, logout/login, customer create/filter/edit/details/delete, appointment create/calendar/details/edit/cancel/delete, FAQ create/edit/delete, business/receptionist settings saves, primary mobile route widths, and mobile drawer close/Escape passed.
- Mobile checks at 375px found no horizontal overflow on the public landing, auth pages, and primary workspace pages.

### Remaining limitations
- Live PostgreSQL migration and operation testing could not be performed; browser API checks used a temporary SQLite database.
- At Phase 4 completion, no dedicated frontend test runner existed; Phase 5 has since added Vitest and Testing Library coverage.
- AI/voice, real call history, integrations, analytics, billing, and production deployment remain out of scope/not implemented.
- Unauthenticated refresh-session restoration and deliberately invalid login produce expected HTTP 401 responses; these are not application exceptions.

## Phase 5: Technical Stabilization
Status: **Local Phase 5 verification completed on 2026-11-05.** Production deployment is not approved or verified; external SMTP, backup retention/encryption, centralized monitoring, and deployment operations remain outstanding. Phase 6 mock foundation is now implemented and locally verified.

### Final local operational verification (2026-11-05)
- **Passed — backup/restore drill:** Before database work, inspected the Compose services, running containers, named volume mounts, restart policies, and validated the Compose configuration. Confirmed the source was exactly `voicedesk_test` at Alembic revision `20261103_02`. Created a uniquely named marker record, produced a custom-format `pg_dump`, verified the archive, and restored it only into a drill-created verification database. The restored revision and public tables matched, and the marker record was present. Dropped only that drill-created restore database and marker table after successful verification. Confirmed no drill marker or restore database remained. The retained backup is stored outside the repository in a local application-data directory. No existing database or volume was deleted, reset, pruned, or recreated.
- **Passed — production configuration review and fixes:** Production settings now require HTTPS `FRONTEND_ORIGIN`, secure cookies, a strong signing secret, enabled auth limiting, SMTP TLS, and PostgreSQL `sslmode=verify-ca` or `verify-full` (including `DATABASE_URL` overrides). Access/refresh/reset lifetimes are constrained. Production frontend API URLs must use HTTPS and cannot include URL credentials, query strings, or fragments. Tests cover these checks. `.env.example` documents `POSTGRES_SSLMODE`; local Mailpit configuration remains unchanged.
- **Passed — health/logging/email review:** `/health` is liveness; `/health/ready` checks PostgreSQL and Redis when auth limiting is enabled. SMTP is deliberately not a readiness dependency; password-reset delivery errors are visible through sanitized event/type logs and a generic API response. Application error logging omits exception text/tracebacks and untrusted request paths/queries; secret-bearing settings are excluded from repr. Effective local SMTP is Mailpit at `localhost:1025`, TLS/auth disabled. No real email was sent.
- **Passed — final backend:** `py -3.12 -m alembic current` reported `20261103_02 (head)` with `DATABASE_URL` and `VOICEDESK_TEST_DATABASE_URL` both explicitly targeting only `voicedesk_test`. Backend full suite: **33 passed**, including the PostgreSQL integration test. `py -3.12 -m pip check`: **No broken requirements found**.
- **Passed — final frontend:** **9 tests passed across 5 files**; `npm run lint` passed; `npm run build` passed (TypeScript and Vite production build).
- **Passed — final infrastructure:** Docker engine and Compose CLI were reachable; `docker compose config --quiet` passed. PostgreSQL, Redis, and Mailpit were running and healthy; PostgreSQL restart policy was `unless-stopped`, and the named PostgreSQL data volume remained mounted. Final database identity/revision remained `voicedesk_test` / `20261103_02`.
- **Failed, resolved:** One initial Alembic connection probe used SQLAlchemy's default password-redacted URL rendering; the corrected test-only URL was constructed without printing the credential. Initial production-config test cases also inherited the test `DATABASE_URL`; tests now isolate that environment variable. The final full suite and checks above passed. No migration or destructive operation resulted from either failed attempt.
- **Skipped:** No real SMTP/provider delivery, production deployment, or external monitoring/alerting was exercised. The retained local dump is an operational drill artifact, not proof of scheduled/off-host/encrypted backups.
- **Unverified production requirements:** Choose an SMTP provider and verify sender/domain DNS (SPF/DKIM/DMARC), staging delivery and bounce handling; configure production secret management, PostgreSQL TLS certificates and HTTPS proxy/origin; set backup encryption, off-host retention, schedule and tested recovery objectives; configure centralized monitoring, alerting and access-controlled log retention. The current shell is Windows PowerShell, but it is not confirmed as VS Code's integrated terminal. No claim of production readiness is made.

## Phase 5.1: Final Security and Production-Readiness Review
Status: Focused review completed on 2026-11-05. Local findings were fixed and tested; **production readiness remains unverified**. No Phase 6 or voice AI work was started.

### Review findings and remediation
- **HIGH — SMTP STARTTLS certificate validation:** Password-reset email used STARTTLS without explicitly supplying a verifying SSL context. Fixed by using Python's default trust store context, which requires a trusted certificate and hostname match. A mock SMTP test verifies both checks; no real mail was sent.
- **HIGH — implicit development environment:** `APP_ENV` defaulted to development, so an omitted deployment setting could leave the known development signing key accepted. Fixed by requiring an explicit `APP_ENV` value restricted to `development` or `production`; production secret checks run in the settings model validator. Added tests for missing/unknown environment and weak production secrets. The existing `.env` was preserved.
- **Production frontend URL:** Runtime checks already rejected insecure production API URLs, but the build could still emit a production bundle configured with HTTP. Vite now requires a valid HTTPS `VITE_API_BASE_URL` for non-development builds. Verified the production build rejects HTTP and succeeds with HTTPS; runtime validation remains in place.

### Review coverage
- Auth: Argon2 password hashing; access/refresh JWT type separation and expiry; database-backed refresh rotation/revocation; hashed, expiring, single-use reset tokens; Redis endpoint/IP rate limits with fail-closed behavior; business-scoped authorization and tenant ownership checks; CORS allowlist; HttpOnly/SameSite refresh cookie with Secure enforced in production; sanitized logs and secret-redacted settings.
- Database and migrations: PostgreSQL production settings require `sslmode=verify-ca` or `verify-full` (including `DATABASE_URL` overrides). Alembic remains an explicit release operation rather than running automatically at API startup. Live integration ran only against `voicedesk_test`; no destructive migration/reset was run.
- SMTP: Local Mailpit settings were unchanged. STARTTLS is certificate-verified when enabled; production still requires selecting a provider, verified sender/domain and credentials in a secret manager. No email was sent.
- Docker: Compose configuration validated. PostgreSQL, Redis and Mailpit were running/healthy with `unless-stopped`; PostgreSQL uses a named persistent volume and `pg_isready`; Redis uses `redis-cli ping` and its image-created anonymous `/data` volume; Mailpit's current image supplies `/mailpit readyz` and no inbox volume is configured. Compose contains no API/frontend deployment or app dependency orchestration. Do not rely on Redis rate-limit state or Mailpit inbox persistence across replacement.
- Backups: A local backup/restore drill passed in Phase 5 (recorded above). Production backup encryption, off-host copies, automated retention, job monitoring, RPO/RTO, and recurring restore validation are not configured/tested. Recommended options are a managed backup/object-store service with KMS-backed encryption or approved `age`/GPG envelope encryption, separate key custody, and a retention schedule derived from recovery objectives; BitLocker alone does not provide off-host backup protection.
- Operations: No centralized monitoring/alerting, production deployment manifest, or secret-manager integration is configured. `/health/ready` checks PostgreSQL and Redis but not SMTP; SMTP delivery failures are logged in sanitized form. Production SMTP, certificate infrastructure, secret handling, and monitoring cannot be validated from this local environment.

### Phase 5.1 verification
- **Passed:** Backend full suite **35 passed**, with PostgreSQL integration configured only for verified `voicedesk_test` at `20261103_02`; `py -3.12 -m pip check`; `pip-audit -r requirements.txt --no-deps --disable-pip` reported no known vulnerabilities.
- **Passed:** Frontend **9 tests across 5 files**, lint, production build with an HTTPS API URL, full `npm audit` (including development dependencies) with 0 vulnerabilities; `npm audit --omit=dev` also reported 0 vulnerabilities. Negative production build check rejected HTTP.
- **Passed:** Docker Compose configuration and service health rechecked; no databases, volumes, or credentials were reset or deleted.
- **Not verified:** Real SMTP/provider delivery, production certificates/network paths, secret-manager integration, encrypted/off-host backup retention, scheduled restore/monitoring, alerting, production deployment, and VS Code integrated terminal identity. Local checks do not constitute production readiness.
- **Next:** Phase 5.1 review is complete. Before Phase 6, complete a deployment-specific readiness checklist for provider SMTP, secrets, TLS, backups/recovery objectives, and monitoring. Begin voice AI only in a separately scoped Phase 6 after that decision.

## Phase 6: Real-Time Voice AI Foundation
Status: **Provider-independent mock foundation implemented and local checks passed.** This does not deliver real-time audio, connect paid providers, initiate phone calls, or establish production readiness.

### Architecture inspection and implementation plan
- **Existing backend surfaces:** `Business`, `ReceptionistSettings`, `FAQ`, `Customer`, and `Appointment` are in `backend/app/models/auth.py`. Authenticated tenant context comes from `get_current_business`; business settings, FAQs, customers, and appointment CRUD already have APIs. Appointment creation uses business row locking, tenant-scoped customer validation, interval constraints, and overlap checks; reuse those semantics rather than create a separate appointment store.
- **Existing frontend surfaces:** the authenticated dashboard has placeholder routes/navigation for Live calls and Call history. The typed API client already centralizes auth/cookie and API URL handling. New pages will use these routes and the existing dashboard shell, toast and styles.
- **Plan:** (1) introduce typed provider-independent STT/LLM/TTS/session contracts and a deterministic mock LLM; (2) add tenant-bound session/message persistence, Alembic migration and authenticated start/message/history/end APIs; (3) implement a safe receptionist workflow that answers only from that business's FAQs, asks when details are missing, checks booking availability, and confirms bookings only after successful DB writes; unsupported/ambiguous cancel/reschedule flows are handed to a human rather than falsely claimed; (4) add a responsive typed browser mock voice screen and call-history view, clearly labeling audio/transcription/speech as unavailable; (5) add isolated/API/PostgreSQL and frontend tests, verify build and dependencies, then document evidence and remaining limits.
- No real phone or email actions will be used. No provider credentials or costs are assumed. Existing `.env`, databases and Docker volumes must remain untouched. All live DB verification/test operations are limited to an explicitly verified `voicedesk_test`.

### Implemented foundation and final local verification
- **Backend architecture:** Added `SpeechToTextProvider`, `LanguageModelProvider`, `TextToSpeechProvider`, and `RealtimeSessionManager` protocols with local mocks. Mock STT/TTS explicitly report unavailable; the session manager is a no-op; the deterministic local LLM does not call external services.
- **Persistence/API:** Added `VoiceSession` and `VoiceMessage`, migration `20261105_03`, tenant-scoped session/history/transcript endpoints, start/resume, text-message processing, and end/summary. Messages use a composite session/business foreign key. Migration was applied only after verifying `current_database() = voicedesk_test` and revision `20261103_02`; afterward the same database reported `20261105_03`.
- **Receptionist workflow:** Business settings and FAQ reads are tenant-scoped. The mock asks for exact booking details and timezone, verifies configured hours and overlap, then requires explicit confirmation and a second check before booking. It stores a customer only after the appointment succeeds. Cancellation/rescheduling and requests for staff are flagged for follow-up and never falsely reported as completed.
- **Frontend:** Added responsive Live voice lab and Call history pages. Text transcript, session states, duration, optional microphone permission/mute state, errors and handoff indication are shown. Microphone audio is not recorded, uploaded, transcribed, or played; there is no real STT/TTS.
- **Backend tests — passed:** `py -3.12 -m pytest -q`: **38 passed**, including the PostgreSQL integration test. The integration environment set both `DATABASE_URL` and `VOICEDESK_TEST_DATABASE_URL` only to `voicedesk_test`; it checked tenant denial, FAQ-generated voice response, session termination, and message persistence after API-client restart. SQLite-backed tests cover booking confirmation, invalid booking, handoff, and provider timeout/resume.
- **Frontend tests — passed:** **10 tests across 6 files**, including mock session, transcript, and end-call flow. `npm run lint` passed without warnings. Production `npm run build` passed with `VITE_API_BASE_URL=https://localhost:8000`.
- **Dependencies — passed:** `py -3.12 -m pip check`: no broken requirements.
- **Infrastructure — passed:** `docker compose config -q` succeeded. PostgreSQL, Redis, and Mailpit were healthy. The current PowerShell process is not confirmed to be VS Code's integrated terminal.
- **Failed, resolved:** The first new UI test exposed that jsdom lacks `Element.scrollTo`; guarded transcript autoscroll so it remains supported where available. The first lint run also flagged synchronous state updates in the history mount effect; loading now updates from async completion, and lint is clean.
- **Not run by design:** Real phone calls, external SMTP, provider-backed STT/LLM/TTS, streaming audio, live staff transfer, and production deployment/monitoring. No paid provider configuration or credential was added. The existing `.env` and pre-existing databases/volumes were preserved.
- **Remaining limitations:** Provider integrations require separate explicit selection/configuration and cost/security review. The browser microphone control only demonstrates permission/mute state. Human handoff is a persisted flag, not a notification or transfer. The deterministic FAQ matching and text booking syntax are a development mock and are not production conversational intelligence.
- **Next recommended step:** Define an approved provider/telephony architecture and cost/security boundary (including audio consent, retention, identity verification, and human escalation) before a separately authorized provider-integration phase. Do not describe the current mock as voice AI.

## Phases 7–12: Implementation roadmap and staged progress
Status: **Incomplete.** Phase 7 has optional self-hosted LocalAI adapter scaffolding; phases 8–12 remain unimplemented. No provider API calls, real phone calls, payments, or production deployment have been performed.

### Inspection findings
- Workspace Git status cannot be obtained: the workspace root is not a Git repository. Files are left in place; no assumption is made that the tree is clean.
- Backend currently contains authenticated auth/business/customer/appointment/FAQ/voice APIs, a single combined auth/business data model module, three Alembic revisions through `20261105_03`, and unit/API plus opt-in `voicedesk_test` PostgreSQL tests.
- Voice provider protocols and mock STT/TTS/realtime/LLM already exist in `backend/app/services/voice_providers.py`. Phase 7 now adds optional LocalAI-compatible adapters, but the active configuration remains mock-default; there is no audio upload/processing endpoint, provider usage tracking, or live provider verification.
- Phase 6 UI requests microphone permission only; it does not transmit or process audio. Existing account settings/FAQ/appointment/customer APIs are tenant scoped, and booking requires explicit confirmation and a second availability check. Cancel/reschedule intentionally hand off.
- Environment examples list blank AI/LiveKit placeholders; those variable names do not prove credentials exist or authorize use. The actual `.env` values were not read or modified. Compose currently provides only PostgreSQL, Redis, and Mailpit.
- Dashboard analytics/integrations are placeholders. There are no subscription/plan/usage/payment models, telephony numbers or provider settings, webhook event tables, or end-to-end browser tests.
- A read-only security review scoped to the new LocalAI adapters, provider configuration, voice-turn guards, and related tests reported no findings. This was not a comprehensive security review of the entire application or production deployment.

### Ordered plan and gates
1. **Phase 7 — AI/STT/TTS:** user selected a self-hosted/open-source preference; the initial LocalAI-compatible adapters and mocked tests are in place. Before enabling, select exact STT/LLM/TTS model versions after checking price, licensing, data handling, language/format support, hardware, and timeout/retry behavior. Add usage accounting and complete integration tests. Keep providers disabled by default; do not make real provider calls until separately authorized.
2. **Phase 8 — browser audio:** implement only after an STT/LLM/TTS adapter is selected. Add explicit recording/transmission consent, bounded audio size/type/duration, lifecycle cleanup, interrupt handling, text fallback, and measured end-to-end latency from actual runs. No raw audio retention by default.
3. **Phase 9 — telephony:** agree on provider and webhook model before adding public endpoints. Require signed timestamped webhooks, idempotency/replay protection, tenant lookup by assigned number, event state transitions, and mock provider tests. Number purchase/activation and outbound calls remain prohibited absent explicit authorization.
4. **Phase 10 — workflows:** improve availability rules/service durations and implement verified cancellation/rescheduling, duplicate-safe customer/lead capture, knowledge retrieval, and configurable handoff. Require appointment/customer identity verification suitable to the eventual caller channel; do not add caller-facing destructive actions before that model is tested.
5. **Phase 11 — subscriptions/analytics:** define configurable plan/limit semantics and usage data model first. Add backend-enforced limits and database-backed analytics, then payment integration only after provider fee/regional-availability review and explicit test-mode authorization. Do not display synthetic metrics or claim payment from frontend state.
6. **Phase 12 — readiness:** incorporate the read-only security review, address confirmed issues, add tenant/concurrency/provider/webhook/billing/E2E coverage, inspect retention/deletion controls, validate local dependencies and Docker, and document production deployment/privacy/legal-review prerequisites. Do not deploy or publish.

### Current execution gate
- **Provider preferences received:** self-hosted/open-source AI where practical, mock providers as default, multilingual English/Indian-language support, privacy, and no paid API use, provider calls, live customer-data processing, real phone calls, phone-number purchases, or payments without separate approval. Telephony remains mock-only; billing is not selected.
- **Phase 7 initial slice implemented:** added LocalAI-compatible chat, transcription, and TTS adapters over its documented OpenAI-compatible endpoints; language/voice/speed/format controls; audio MIME/size validation; configured timeouts and bounded retries; safe configuration validation; explicit `VOICE_LOCALAI_ENABLED=false` and mock provider defaults. LLM FAQ replies must reference a tenant-provided FAQ ID, and the server substitutes that stored answer verbatim. Booking commits require a pending booking and explicit current confirmation; contact capture requires the collection workflow state and server-side field validation. This is adapter scaffolding, not a fully implemented or verified AI integration.
- **Phase 7 slice tests — passed:** backend `46 passed`, including the full PostgreSQL integration test. The test target was verified before and after as `voicedesk_test`, revision `20261105_03`; tests set both DB URL variables to that database. LocalAI HTTP transport is stubbed; no LocalAI process or model is running and no provider API call/data processing occurred.
- **Verification issue, resolved:** One fresh test invocation passed a SQLAlchemy URL whose password had been redacted by its default string conversion, so the PostgreSQL integration fixture could not authenticate (45 passed, 1 setup error). The rerun passed the URL only through the child process environment, without printing it; preflight and postflight both confirmed `voicedesk_test` / `20261105_03`, and all 46 tests passed. No database or credentials were changed.
- **LocalAI option review:** LocalAI runtime describes itself as MIT-licensed and supports CPU Docker deployment plus compatible chat/STT/TTS endpoints. No model was chosen; individual model/voice licenses, commercial use, multilingual quality, retention and hardware must be reviewed before enabling. Runtime inference has no per-request cloud bill but consumes operator hardware/storage/electricity/administration. Official docs links and caveats are recorded in README.
- **Other verification:** Python `pip check` passed; Compose config validation passed and PostgreSQL/Redis/Mailpit were running. Frontend tests passed (**10 tests across 6 files**), lint passed, and the HTTPS-configured production build passed. No migration/schema change, container start, model download, or `.env` edit occurred for this slice.
- **Remaining:** Phase 7 usage/token accounting and end-to-end live model validation are incomplete. Phase 8 audio capture/transmission, Phase 9 telephony, Phase 10 verified cancellation/rescheduling and escalation, Phase 11 subscription/usage limits and actual analytics, and Phase 12 comprehensive E2E/readiness work remain. Provider selection for telephony and billing is intentionally deferred.
- Continue phases sequentially with external processing disabled. Database migrations/tests remain restricted to the verified dedicated `voicedesk_test` database.

### Windows execution-environment diagnostic (2026-11-05)
- This check ran using the workspace execution tool's `powershell.exe` process: Windows PowerShell 5.1.26100.9711 (`Desktop` edition), `ConsoleHost`, on Windows (`Microsoft Windows 10.0.26300`). The reported Windows username is `PRAJWAL K O`; computer name is `LAPTOP-BTE9DFGE`.
- This is a Windows PowerShell process in the reported account and computer context, but it is not verified to be the VS Code integrated terminal. VS Code terminal markers were absent, so its environment was not directly checked. Do not treat this result as proof that the VS Code terminal has the same process environment.
- `where.exe docker` found `C:\Program Files\Docker\Docker\resources\bin\docker` and `docker.exe`. `docker --version` reported 29.9.2; `docker compose version` reported v5.6.1. Docker Desktop 4.98.0 was listed by the Docker CLI.
- The Docker CLI path `C:\Program Files\Docker\Docker\resources\bin` is present in both this process PATH and the saved user PATH. Only this relevant path membership was compared; unrelated PATH values were not printed.
- `docker info` returned client information for context `desktop-linux`, but failed to connect to `npipe:////./pipe/dockerDesktopLinuxEngine` because the named pipe was not found (exit 1). The server section was therefore unavailable; this check does not verify a running Docker engine or server version.
- `wsl --version` succeeded and reported WSL 3.0.3.0. `wsl --list --verbose` listed Ubuntu and `docker-desktop`, both stopped and both version 2. WSL and its distributions are therefore installed; their current stopped state is not evidence that Docker is globally unavailable.
- No PATH changes, installations, Compose commands, database operations, migrations, or volume changes were performed. Docker/Compose must be verified successfully in the intended execution terminal before any infrastructure or database work.
- This check alone does not establish a stale VS Code environment. If the VS Code integrated terminal still cannot resolve Docker after the installation/path changes, fully exit and restart VS Code so it inherits the current environment; do not reinstall Docker or WSL.

### Earlier infrastructure and regression verification (2026-11-05, before the final operational drill)
- **Passed:** Current execution is Windows PowerShell 5.1 in the reported account/computer; it is not confirmed as VS Code's integrated terminal (`VSCODE_PID` and `TERM_PROGRAM` absent). `docker info` reported Engine 29.9.2/Linux (`docker-desktop`); Compose 5.6.1 and `docker compose config --quiet` passed.
- **Passed:** Inspected Compose services, all containers, named volumes, and networks before restart. The only project containers were PostgreSQL, Redis, and Mailpit; the PostgreSQL data volume was mounted at PGDATA. The project volume was preserved.
- **Passed:** WSL listed Ubuntu and `docker-desktop` as WSL 2 distributions. PostgreSQL, Redis, and Mailpit were healthy before the persistence test.
- **Passed:** Verified database identity/revision as `voicedesk_test` / `20261103_02`; created a temporary unique test table/row, verified before and after a normal restart of only `voicedesk-postgres`, waited until PostgreSQL was healthy, and verified `pg_isready`. Redis and Mailpit container IDs were unchanged. Removed only the test-created table; did not delete data, databases, or volumes.
- **Passed:** Redis-backed auth limiting now covers registration, login, reset request, and reset completion, defaulting to 10 requests/60 seconds per endpoint/client IP. Redis outage fails closed with 503; production config rejects disabling the limiter. Unit/API tests cover 429, Retry-After, Redis failure, config, and readiness. Readiness now checks both PostgreSQL and Redis.
- **Passed:** Logging review removed arbitrary exception messages and tracebacks from application error logs, uses key/value event/type fields, and logs route templates rather than request-supplied path/query data. Settings repr omits signing, database, SMTP, and Redis credentials/URLs. Tests assert sensitive exception text and reset tokens do not appear in logs.
- **Passed:** Effective local email settings are Mailpit (`localhost:1025`), STARTTLS off, SMTP auth unset. SMTP username/password must be paired; production requires STARTTLS. Password-reset tests mock both successful and failing SMTP delivery; no real email was sent.
- **Passed:** Standalone PostgreSQL integration test 1 passed; the full backend suite passed 32 tests, and `py -3.12 -m pip check` passed. The PostgreSQL test URL was exclusively `voicedesk_test`; `DATABASE_URL` was unset.
- **Passed:** Frontend 8 tests across 5 files, lint, and production build passed.
- **Failed, resolved:** An initial Docker mount display template had quoting errors; a read-only JSON inspection then confirmed the expected mount. An initial focused settings test loaded the repository `.env` and failed its isolated credential-pair setup; the test now disables `.env` loading. The focused auth/config/logging/readiness suite passed 22 tests and the final backend suite passed 32 tests. No unresolved test failures.
- **Skipped at that checkpoint:** No real SMTP delivery or backup/restore execution was attempted. The restore drill was subsequently completed and is recorded in the final operational verification above.
- **Unverified at that checkpoint:** Production SMTP provider/deliverability; backup retention/encryption and recovery objectives; centralized monitoring/alerting and deployment hardening; VS Code integrated terminal identity/access. No database or volume was deleted, reset, pruned, or recreated.

### Latest Phase 5 attempt (2026-11-04, 22:31)
- Inspected project root and configuration: `docker-compose.yml` defines PostgreSQL 16, Redis 7, and Mailpit; there are no frontend/backend containers in Compose. PostgreSQL uses a named `postgres_data` volume and loopback-bound port with a health check. Backend DB settings use root `.env`/component settings; `.env.example` contains documented variable names (values were not printed), and there is no `backend/.env.example`. Alembic reads the application database URL. The integration test refuses any URL except PostgreSQL database `voicedesk_test` and checks its Alembic head before making test records.
- `docker --version`: **failed**, `docker` is not recognized in this VS Code PowerShell session.
- `docker compose version`: **failed**, Docker CLI unavailable.
- `docker info`: **failed**, Docker CLI unavailable.
- The same command batch did not include `wsl --version`; the latest previous direct result remains WSL not installed. No claim is made that WSL/Docker installation is verified in the current terminal.
- Because Docker prerequisites failed, Docker containers/volumes/networks could not be inspected. Did not run `docker compose config`, `docker compose up`, database commands, migrations, or PostgreSQL integration tests. No database or volume was modified.
- Phase 5 remains incomplete. Reconcile Docker Desktop/WSL installation with the Windows account/session running VS Code; reopen VS Code and verify WSL/Docker CLI and engine access before continuing.

### Infrastructure prerequisite gate (2026-11-04, 19:28)
- `wsl --version`: **failed**, reports “The Windows Subsystem for Linux is not installed” (exit 1).
- `docker --version`: **failed**, `docker.exe` is not recognized in the VS Code PowerShell session.
- `docker compose version`: **failed**, Docker CLI is unavailable.
- `docker info`: **failed**, Docker CLI is unavailable; engine status cannot be queried.
- Per user instruction, stopped at the prerequisite gate. Did not run Compose configuration/startup, inspect or create databases, run migrations, or perform PostgreSQL tests. No databases or volumes were modified.
- Phase 5 remains incomplete. Resolve WSL/Docker availability in the same Windows account/session, reopen VS Code, and rerun these four checks before continuing.

### Infrastructure prerequisite retry (2026-11-04, 19:35)
- `wsl --version`: **failed**, reports “The Windows Subsystem for Linux is not installed” (exit 1).
- `docker --version`, `docker compose version`, and `docker info`: **failed**, `docker.exe` is not recognized.
- Stopped at the required gate. No Compose or database/migration commands were run; no databases or volumes were modified.
- Remaining requirement is unchanged: WSL and Docker Desktop/CLI must be installed and accessible to this VS Code terminal before infrastructure verification can proceed.

### Latest infrastructure recheck (2026-11-04, after reported manual install)
- Re-ran `wsl --version`: WSL reports it is not installed (exit 1).
- Re-ran `docker --version`, `docker compose version`, and `docker info`: Docker CLI is not recognized in the VS Code terminal, so none can reach/report the engine.
- `Get-Command docker,docker.exe` found no command. `Test-Path` returned false for `C:\Program Files\Docker\Docker\Docker Desktop.exe`, `C:\Program Files\Docker\Docker\resources\bin\docker.exe`, `%LOCALAPPDATA%\Programs\DockerDesktop\Docker Desktop.exe`, and the corresponding per-user `resources\bin\docker.exe`.
- Since prerequisite CLI/engine checks fail, did not run `docker compose config/up/ps`, `pg_isready`, database inspection/creation, Alembic live commands, integration tests against PostgreSQL, or a PostgreSQL restart. No databases were modified. Phase 5 remains incomplete.
- The terminal and workspace do not currently reflect the reported manual WSL/Docker installation. Resolve the discrepancy in the same Windows user/session used by VS Code (ensure installation completed and Docker Desktop engine is running; reopen VS Code), then repeat verification. Do not treat this as a PATH-only issue until a Docker executable is confirmed present.

### Re-verification on 2026-11-04
- Docker/WSL recheck at 18:10: `wsl --version` says WSL is not installed (exit 1); `wsl --status` says WSL is not installed (exit 50); `where.exe wsl` resolves `C:\Windows\System32\wsl.exe`; `where.exe docker` finds no file. The specified Docker Desktop and Docker CLI install paths and per-user candidates are absent. No Docker entries are present in active/user/machine PATH, and no Docker service/process was found. This is a missing installation, not merely a PATH issue.
- After explicit user authorization, `wsl.exe --install` was attempted once. It exited 1 and returned the same message that WSL is not installed, without starting installation or requesting a restart. `wsl.exe --status` exited 50. The current PowerShell is not elevated; WSL/Virtual Machine Platform optional-feature status requires elevation and remains unknown. OS detected: Windows 11 Home Single Language, build 26300.
- No Docker Desktop download/install, Windows optional-feature change, firmware change, process termination, PATH change, or database operation occurred. Docker's official installation guide documents a recommended per-user installer that does not require admin; user must install it manually. If WSL installation requires elevation, the user must run `wsl --install` in an Administrator PowerShell and perform any requested restart.
- Docker Desktop must be installed manually from the official Windows installation guide: https://docs.docker.com/desktop/setup/install/windows-install/. After installation and any user-approved WSL setup/restart, reopen VS Code and recheck all CLI/engine commands.
- Docker CLI/Compose/engine checks (`docker --version`, `docker compose version`, `docker info`) remain blocked because the Docker executable is absent. Consequently, Docker-dependent commands (`docker compose config/up/ps/logs/exec/restart`, live migrations, and PostgreSQL integration against a real server) were not run.
- Requested `backend/.env.example` does not exist; the project has a root `.env.example`. Its environment variable names were inspected with values redacted. Alembic's `migrations/env.py` replaces the INI URL with the URL built from application settings.
- Backend: `py -3.12 -m pytest -v` from `backend/` — 24 passed, 1 PostgreSQL-only test skipped. Neither `DATABASE_URL` nor `VOICEDESK_TEST_DATABASE_URL` was set in the terminal session.
- Frontend: The earlier `npm ci` EBUSY was resolved after confirming no Node process was running. Project `npm ci` passed (191 packages), `npm test` passed (8 tests across 5 files), lint/build passed, and `npm audit` reported zero vulnerabilities.
- Database availability check: TCP port 5432 on localhost was unreachable. The dedicated test database's existence could not be checked or created; no database or migration commands were run against a live database.
- Phase 5 remains incomplete. Manually install Docker Desktop from its official Windows instructions and complete the required WSL 2 setup; if Windows optional features must be enabled, use an Administrator session and reboot if Windows requests it. Reopen VS Code and verify the WSL and Docker CLI/engine commands before rerunning Compose, PostgreSQL migrations/integration and PostgreSQL-restart checks. No PATH or database was changed.

### Completed
- Added Vitest and React Testing Library flows for login/signup, customer create/edit/delete, appointment create/edit/delete, and FAQ create/edit/delete. Added frontend API tests for readable validation failures and session-refresh errors.
- Hardened frontend response parsing for FastAPI validation details and stopped hiding non-401 refresh-session failures; session restore failures now notify the user.
- Added a sanitized FastAPI unexpected-error response with server-side exception logging. Restricted production CORS to the configured frontend origin and limited allowed methods/headers.
- Added a database readiness endpoint separate from API liveness; database failures log server-side and return a sanitized 503.
- Enforced production cookie security, a 32-byte minimum JWT secret, a strong/non-default database password when using component DB settings, and HS256-only JWT configuration.
- Expanded tenant-isolation assertions to cover business and receptionist settings as well as customer, appointment, and FAQ resources.
- Upgraded pinned packages flagged by the Python advisory scan (FastAPI/Starlette, PyJWT, python-dotenv, python-multipart, pytest, and related test client packages). Updated test signing key and HTTPX2 client use to eliminate test warnings.
- Removed the unused, deprecated Recharts 2 dependency after clean-install reported its end-of-support warning.
- Removed the default database password from Docker Compose interpolation, removed the obsolete Compose `version` field, added PostgreSQL/Redis health checks, bound local development service ports to loopback, and replaced the example database URL containing credentials with component settings.
- Updated README with Windows setup, test/audit commands, feature status, and outstanding verification requirements.
- Added an opt-in PostgreSQL integration test (`backend/tests/test_postgres_integration.py`) that requires an explicitly named `voicedesk_test` database with the current Alembic head applied. It exercises registration/login, business/receptionist settings, customer/appointment/FAQ CRUD, tenant isolation, database readiness, API-client reopen persistence, and checks captured logs/API output for credentials. Its fixture cleans only records under its unique test email prefix. The test passed against the dedicated local PostgreSQL database on 2026-11-05.

### Validation summary
- Frontend clean install (`npm ci`): passed; `npm test`: 8 passed across 5 files.
- Frontend `npm run lint`: passed.
- Frontend `npm run build`: passed.
- `npm audit`: zero known vulnerabilities.
- Backend `py -3.12 -m pytest -q` from `backend/`: latest run 32 passed, including the PostgreSQL integration test against `voicedesk_test`.
- Backend `py -3.12 -m pip check`: passed.
- Pinned backend requirements `pip-audit` scan: no known vulnerabilities; the updated local Python environment scan is also clean.
- `py -3.12 -m alembic upgrade head --sql`: passed for both migrations.
- Compose YAML parsed and service/health-check structure inspected with PyYAML.

### Phase 5 follow-ups and historical verification
- The 2026-11-04 reports of missing Docker/WSL and the 2026-11-05 early Docker-engine connection failure are historical; the later 2026-11-05 Windows PowerShell execution verified engine access, Compose startup, service health, migration, and PostgreSQL integration.
- PostgreSQL-container restart persistence passed in the latest check; production SMTP delivery, backup/restore drills, centralized monitoring, and deployment controls remain unverified.
- Latest frontend validation on 2026-11-05: 8 tests across 5 files passed, lint passed, and the production build passed. Latest backend validation: 32 tests passed, including PostgreSQL integration against `voicedesk_test`; `pip check` passed.
- Redis-backed authentication rate limiting and safer exception logging are implemented and covered by tests. Production SMTP, backup/restore, centralized monitoring, and deployment controls remain before production launch.
- Phase 5 local sign-off was completed; current Phase 6 foundation implementation and verification are recorded above. Production controls remain unverified and are not prerequisites for describing this local mock, but are required before production deployment.

### Final error audit (2026-11-05)
- **Backend — passed:** `py -3.12 -m pytest -q`: 46 passed. Before and after the full suite, `current_database()` was `voicedesk_test` and Alembic revision was `20261105_03`. Both database URL variables were scoped to that test database; no other database was tested or changed.
- **Dependencies — passed:** `py -3.12 -m pip check`: no broken requirements.
- **Frontend — passed:** `npm test -- --reporter=dot`: 10 tests across 6 files; `npm run lint`: passed; `npm run build`: passed with a temporary HTTPS `VITE_API_BASE_URL`.
- **Configuration issue, clarified:** A build without `VITE_API_BASE_URL` correctly failed because production builds require HTTPS. The build passed with a temporary HTTPS URL; no application code or persistent environment setting was changed. README setup now documents this requirement and distinguishes a build-only placeholder from a serving HTTPS backend.
- **Infrastructure — passed:** `docker compose config -q` passed; PostgreSQL, Redis, and Mailpit were all healthy.
- **Connectivity — not available:** No backend API or frontend dev server was listening on localhost ports 8000/5173, so live API/frontend connectivity was not verified. These servers were not started.
- **Changes:** Documentation only (`README.md`, `PROJECT_PROGRESS.md`). No application code, `.env`, credentials, databases, or Docker volumes changed. No external API, LocalAI, email, payment, or phone call was used.

### Complete project-wide audit and repair (2026-11-05)
- **Scope inspected:** 44 backend Python files (application, tests, and migrations), 38 frontend TS/TSX/CSS files (including tests), and 18 named project/configuration/documentation files. Generated directories were excluded; the actual `.env` was not read. No Dockerfile was present. The workspace is not a Git repository, so GitHub publish state/untracked-file review remains blocked.
- **Genuine defects fixed (5):** explicit `null` values for non-nullable business/receptionist patch fields now return validation errors instead of reaching database writes; whitespace-only voice messages are rejected after trimming; calendar month navigation now selects day 1 of the newly displayed month; dialog keyboard focus trapping now handles Tab/Shift+Tab from the initial dialog focus; and the decorative landing-page orbit is constrained to avoid horizontal overflow.
- **Backend verification — passed:** Full `py -3.12 -m pytest -q`: **47 passed**. Pre- and post-run checks both reported `current_database() = voicedesk_test` and Alembic revision `20261105_03`; the test process received both database URL variables scoped only to that database. Python AST syntax check passed for 44 backend Python files. `py -3.12 -m pip check` found no broken requirements. `py -3.12 -m alembic heads` reported `20261105_03 (head)`.
- **Frontend verification — passed:** `npm test -- --reporter=dot`: **12 tests across 6 files**; `npm run lint`; and `npm run build` with a temporary HTTPS `VITE_API_BASE_URL` all passed.
- **Infrastructure and API — passed:** `docker compose config -q` passed. `docker compose ps` showed PostgreSQL, Redis, and Mailpit healthy. Container PostgreSQL `pg_isready` and Redis `PING` passed. Backend `/health` returned HTTP 200; `/health/ready` returned HTTP 200 with database and rate-limit store available. The first 10-second readiness probe timed out; the subsequent 20-second probe and follow-up succeeded. No migration was applied during this audit.
- **Browser — partially verified:** Landing-page layout was checked at desktop, tablet (822px), and mobile widths, with tablet/mobile screenshots inspected. Measured horizontal overflow was eliminated at each viewport. Browser console showed an expected unauthenticated refresh response (HTTP 401); there were no failed resource requests or page JavaScript errors after the backend was available. No authenticated CRUD/browser end-to-end flow was performed; frontend automated tests use mocked API responses.
- **Security review — no confirmed findings:** A read-only project security review reported no confirmed vulnerabilities. This is not penetration testing and does not certify production security.
- **Verification iteration notes:** The first targeted backend run caught a missing `field_validator` import introduced with the input validator; it was added and the targeted tests passed. The first calendar regression test used an unsupported Testing Library `pressed` option for role `gridcell`; the assertion was corrected to check `aria-pressed` directly. Both were fixed before the final full-suite runs.
- **Remaining unverified/blocked:** No real email, phone, SMS, payment, LocalAI, or other external provider actions were performed. No authenticated browser E2E transaction was run. Production readiness is not established. GitHub publishing should wait until the workspace is attached to a Git repository and tracked/untracked/secret-ignore state can be reviewed.
- **Files modified:** backend business and voice schemas/tests; frontend appointment page/test, dialog, and `index.css`; `README.md`; `PROJECT_PROGRESS.md`. `.env`, credentials, databases, and Docker volumes were preserved.

## Phases 8–13: Current implementation update (2026-11-24)

### Phase 8 — Complete appointment operations
Status: **Implemented and tested locally.**

- Added explicit-confirmation cancellation and rescheduling request schemas.
- Added customer ownership and normalized phone verification before either operation.
- Added future-time, configured-business-hours, and overlap checks before rescheduling.
- Added business-scoped idempotency keys so retries return the existing result and cannot reuse a key for another appointment.
- Added `appointment_audit_events`, actor identity, operation details, and a tenant-scoped audit endpoint.
- Updated the appointments UI/API client to send verified cancellation and rescheduling requests.
- Backend appointment/business tests: **11 passed**; frontend tests: **12 passed**.
- Existing generic appointment editing remains available for workspace staff; the dedicated cancellation/rescheduling endpoints are the guarded workflow used by the UI and receptionist operations.

### Phase 9 — Human handoff
Status: **Implemented and tested locally.**

- Added tenant-scoped staff recipients, handoff requests, statuses (`pending`, `assigned`, `in_progress`, `resolved`, `closed`), and priorities (`low`, `normal`, `high`, `urgent`).
- Added staff assignment validation, in-app notifications, handoff history, and optional SMTP notification on assignment.
- Added tenant isolation for requests, staff, notifications, customer references, and history.
- Voice receptionist handoff/follow-up turns now create persisted handoff requests and notifications instead of only setting a session flag.
- Handoff workflow test passes; full backend suite is **49 passed, 1 skipped**.

### Phase 10 — AI adapter integration
Status: **Provider-gated foundation implemented; live model verification remains pending.**

- Existing LocalAI-compatible adapters were preserved and reused for chat, STT, and TTS.
- Mock providers remain the default.
- Explicit model names and `VOICE_LOCALAI_ENABLED=true` are required before LocalAI selection.
- Existing timeout, bounded retry, response validation, safe configuration, and privacy restrictions remain active.
- No model was downloaded, no provider was contacted, and no paid API was used.
- Added tenant-scoped usage events for chat, transcription, and synthesis input/output units; plan limits, billing, live model quality, and hardware verification remain incomplete.

### Phase 11 — Browser voice
Status: **Provider-gated local path implemented; end-to-end live audio remains unverified.**

- Added bounded multipart audio upload with MIME and size validation.
- Added STT → receptionist engine → optional TTS response flow.
- Audio transcripts are persisted in the existing voice session messages.
- Added MediaRecorder capture, microphone permission handling, playback of returned audio, and typed fallback.
- Microphone denial, unsupported recording, provider unavailability, and network errors remain visible to the user.
- Mock mode does not claim voice functionality; it returns a clear provider-unavailable response.
- Browser audio test path passes with stubbed providers; no real provider or model was used.

### Phase 12 — End-to-end testing
Status: **Partially complete.**

- Existing frontend tests cover registration/login UI, customer/appointment/FAQ flows, voice session UI, and API error handling with mocks.
- Backend API tests cover tenant isolation, appointment operations, handoff workflow, voice transcripts, and provider guards.
- Full local backend suite: **49 passed, 1 skipped**.
- Full frontend suite: **12 passed across 6 files**; lint and production build passed.
- Dedicated PostgreSQL/browser E2E was not run because `VOICEDESK_TEST_DATABASE_URL` is not configured in the current shell. No development database was used.
- Playwright/browser testing against the actual running backend remains outstanding.

### Phase 13 — Production preparation
Status: **Documentation and local safeguards updated; production readiness remains incomplete.**

- README and API documentation now describe guarded appointment operations, handoff endpoints, and provider-gated browser audio.
- Existing security and tenant-isolation controls remain in place.
- Production SMTP, encrypted off-host backups, deployment configuration, centralized monitoring, usage limits/accounting, and recovery objectives remain outstanding.
- No deployment, GitHub push, service purchase, paid API call, real customer-data processing, or external provider action was performed.

### Files modified in this update

- Backend: appointment schemas/routes/tools/models, handoff schemas/routes/models/email service, voice audio route/receptionist integration, and migrations `20261124_04` and `20261124_05`.
- Frontend: appointment guarded-operation client/UI, browser audio capture/playback path, voice types, and updated voice test.
- Tests: appointment audit/reschedule/handoff coverage and browser-audio provider-stub coverage.
- Documentation: `README.md`, `docs/api-documentation.md`, and this progress file.
