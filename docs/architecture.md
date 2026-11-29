# VoiceDesk AI Architecture

## Current implementation

VoiceDesk AI is a React/TypeScript web application backed by a FastAPI REST API. PostgreSQL stores application records. Redis is used by authentication rate limiting and readiness checks. Mailpit captures password-reset email during local development. Compose starts only PostgreSQL, Redis, and Mailpit; the API and frontend run separately.

The current voice feature is a persisted, authenticated receptionist with a typed mock path and a provider-gated browser-audio path. It uses business FAQ content, guarded appointment operations, and persisted human handoff requests; it does not initiate phone calls. Provider protocols and optional LocalAI-compatible adapters exist, but mocks remain the default and no model is connected by default.

## Component responsibilities

| Component | Responsibility |
|---|---|
| React + TypeScript frontend | Public pages, authentication flows, business dashboard, typed REST client, and text mock interface |
| FastAPI API | Request validation, authentication, business-scoped APIs, health endpoints, and exception handling |
| Authentication | Argon2 password hashes, JWT access tokens, server-tracked rotating refresh sessions in an HttpOnly cookie, and single-use password-reset tokens |
| Tenant context | Resolve the business from the authenticated user; business resources are scoped by that context |
| SQLAlchemy + PostgreSQL | Users, businesses, settings, customers, appointments and audit events, FAQs, voice sessions/messages/usage, handoff requests/history/notifications, monthly usage periods, refresh sessions, and password-reset tokens |
| Redis | Atomic per-client-IP and per-auth-endpoint request limits; readiness is unavailable if an enabled rate-limit store cannot be reached |
| Mailpit | Local-only SMTP capture; production SMTP provider and delivery domain are not configured |
| Voice provider interfaces | Mock-default STT/LLM/TTS contracts; optional, disabled-by-default LocalAI-compatible adapters with bounded browser-audio upload/playback |

## Request and trust boundaries

The browser sends REST requests to FastAPI. Protected routes derive the caller's business from the authenticated user rather than trusting a client-supplied tenant ID. Database constraints reinforce selected cross-tenant relationships, including appointment/customer and voice-message/session ownership; service and route queries also enforce tenant scope.

Production configuration requires an explicitly configured environment, strong signing secret, secure cookies, HTTPS frontend origin, SMTP TLS, and verified PostgreSQL TLS (`verify-ca` or `verify-full`). Compose binds development ports to loopback. It is not a production deployment manifest.

## Health and operations

- `GET /health` and `GET /api/v1/health` are liveness endpoints.
- `GET /health/ready` checks PostgreSQL and, when authentication rate limiting is enabled, Redis.
- SMTP is deliberately not a readiness dependency. Password-reset delivery failures are logged in sanitized form.
- Docker Compose defines health checks for PostgreSQL and Redis. Mailpit is local development tooling.
- Production hosting, TLS termination, secrets management, scheduled/off-host backup retention, centralized monitoring, and alerting remain operator work.

## Voice workflow status

The receptionist accepts typed messages and provider-gated browser audio, can match saved FAQs for the authenticated business, can ask for appointment details/confirmation, persists messages and session state, and can set a follow-up flag. A booking is only reported after the backend operation succeeds. Tenant-scoped analytics, monthly usage accounting, and human handoff workflows are implemented.

Not implemented or production-verified: streaming, live model quality/hardware validation, telephony, live staff transfer, and production call recording. Browser audio and SMTP handoff notification are provider/configuration dependent. LocalAI adapters are not evidence that a provider or model has been tested.

## Diagrams

The system, user, mock receptionist, database ER, and deployment diagrams are maintained in [`assets/diagrams.md`](assets/diagrams.md) and embedded in the repository [README](../README.md).
