<div align="center">

# VoiceDesk AI

### A calmer front desk for every customer.

**A multi-tenant business workspace with guarded appointment operations, human handoff workflow, and an opt-in voice adapter.**

[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/UI-React-149ECA?logo=react&logoColor=white)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-7-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![PostgreSQL](https://img.shields.io/badge/Database-PostgreSQL-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Redis](https://img.shields.io/badge/Rate%20limits-Redis-DC382D?logo=redis&logoColor=white)](https://redis.io/)

[Features](#features) · [Architecture](#architecture) · [Screenshots](#screenshots) · [Setup](#local-development) · [API](#api-overview) · [Roadmap](#implementation-status-and-roadmap)

</div>

> **Current product status:** VoiceDesk AI provides account/workspace management, tenant-scoped customer and appointment records, guarded cancellation/rescheduling, FAQs, persisted receptionist sessions, analytics, monthly usage accounting, and a staff-facing tenant-scoped human handoff workflow. Browser recording and LocalAI-compatible STT/LLM/TTS adapters are implemented behind explicit configuration; mock mode remains the default. PostgreSQL integration and Playwright Chromium workflows passed against an isolated test database. Telephony, live model quality, SMTP delivery, encrypted off-host backups, real provider certification, monitoring, and deployment remain external configuration/verification tasks.

## Overview

VoiceDesk AI is a foundation for a business front-desk workspace. A business owner can create a workspace, maintain business details and operating hours, manage customers and appointments, and save reusable FAQ answers. The mock receptionist demonstrates selected FAQ and appointment workflows using typed messages and persisted session history.

This repository is suitable for local development and evaluation. It is **not a production call-handling system**. Optional LocalAI-compatible adapters are disabled by default and have not been connected to a model.

## Features

| Area | Status | What works today |
|---|---|---|
| Account and workspace | Implemented | Registration, login, short-lived access JWTs, rotating refresh sessions, logout, and one owner/business workspace |
| Password recovery | Implemented locally | Single-use hashed reset tokens; local reset email is captured by Mailpit |
| Business settings | Implemented | Profile, timezone, operating hours, and receptionist configuration |
| Customers | Implemented | Tenant-scoped CRUD, search, contact filters, and pagination |
| Appointments | Implemented | Tenant-scoped CRUD, customer association, overlap checks, identity-verified cancellation/rescheduling with explicit confirmation, idempotency, audit history, and timezone-aware filtering |
| FAQ knowledge base | Implemented | Tenant-scoped FAQ CRUD and search; the mock receptionist can use only the current business's saved answers |
| Receptionist sessions | Text mock plus optional audio path | Persisted transcripts, session history, summary, optional customer association, typed fallback, and provider-gated browser audio |
| Booking workflow | Text mock only | Availability check, explicit confirmation, and a second availability check before a booking is saved |
| STT / LLM / TTS | Interfaces and optional adapters | Deterministic mocks are the default; optional LocalAI-compatible adapters require explicit configuration and selected models |
| Browser audio | Provider-gated local integration | MediaRecorder capture, bounded upload, STT/receptionist/TTS path, playback when configured; mock mode reports provider unavailability |
| Human handoff | Implemented locally | Tenant-scoped requests, staff assignment, status/priority, in-app notifications, history, and optional SMTP notification |
| Telephony / live staff transfer | Not implemented | No phone provider, public webhook, number purchase, or live transfer |
| Analytics / subscriptions / billing | Not implemented | No fabricated usage metrics or payment processing |

Unknown requests may be met with a clarification or follow-up flag. A booking is reported complete only after the backend saves it successfully.

## Architecture

The full diagrams are available in [`docs/assets/diagrams.md`](docs/assets/diagrams.md) as Mermaid source and as SVG images below.

### System architecture

![VoiceDesk AI system architecture](docs/assets/system-architecture.svg)

### Application workflow

![VoiceDesk AI application workflow](docs/assets/application-workflow.svg)

### Text mock receptionist workflow

![VoiceDesk AI text mock receptionist workflow](docs/assets/receptionist-workflow.svg)

### Database ER diagram

The SQLAlchemy ER diagram is split into two responsive views so every table and column stays readable. Business and Customer appear in both views for context. Appointment/customer and voice-message/session references have database-level composite constraints; voice-session/customer association uses a customer foreign key, with business ownership checked in application logic.

**Identity and business data**

![VoiceDesk AI identity and business database ER diagram](docs/assets/database-er-identity.svg)

**Appointments and mock sessions**

![VoiceDesk AI appointments and mock-session database ER diagram](docs/assets/database-er-operations.svg)

### Local deployment topology

Compose starts PostgreSQL, Redis, and Mailpit only; the frontend and API run separately during local development. Deployment options and operator-managed production requirements are described in [`docs/deployment-guide.md`](docs/deployment-guide.md).

![VoiceDesk AI local deployment architecture](docs/assets/deployment-architecture.svg)

## Screenshots

These are real browser captures of the locally running UI. The current captures use an isolated temporary SQLite database and synthetic preview account/workspace. No real customer records or production data were used.

| Landing page | Sign in |
|---|---|
| ![VoiceDesk AI landing page](docs/assets/screenshots/landing-current.png) | ![VoiceDesk AI login page](docs/assets/screenshots/login-current.png) |

| Workspace registration | Authenticated dashboard |
|---|---|
| ![VoiceDesk AI registration page](docs/assets/screenshots/registration-current.png) | ![VoiceDesk AI dashboard](docs/assets/screenshots/dashboard-current.png) |

Additional captures of the business settings, customers, appointments, FAQs, mock receptionist, and session history are in [`docs/assets/screenshots/`](docs/assets/screenshots/).

## Technology stack

| Layer | Technologies |
|---|---|
| Frontend | React 19, TypeScript, Vite, React Router, React Hook Form, Zod, Lucide |
| Backend | Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic |
| Persistence | PostgreSQL 16; SQLite for isolated automated tests and preview screenshots |
| Infrastructure | Redis 7 for authentication rate limiting; Mailpit for local SMTP capture; Docker Compose |
| Security | Argon2 password hashing, PyJWT, HttpOnly rotating refresh cookie, Redis-backed auth rate limiting |
| Voice foundation | Mock-first provider interfaces; optional LocalAI-compatible STT/LLM/TTS adapters |
| Validation | Pytest, Vitest, Testing Library, Oxlint, TypeScript compiler |

## Repository structure

```text
.
├── backend/
│   ├── app/
│   │   ├── api/v1/          # Auth, business, customer, appointment, FAQ, and voice routes
│   │   ├── core/            # Settings, JWT/password helpers, and rate limiting
│   │   ├── database/        # SQLAlchemy engine and session
│   │   ├── models/          # SQLAlchemy entities
│   │   ├── schemas/         # Pydantic request/response models
│   │   └── services/        # Email, appointment, and mock/provider workflows
│   ├── migrations/versions/ # Alembic migrations
│   ├── tests/               # API, security, and service tests
│   └── requirements.txt
├── docs/
│   ├── api-documentation.md
│   ├── architecture.md
│   ├── database-schema.md
│   ├── setup-guide.md
│   └── assets/              # Mermaid sources, SVG diagrams, and genuine UI screenshots
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── contexts/
│   │   ├── pages/
│   │   ├── services/
│   │   └── test/
│   ├── package.json
│   └── vite.config.ts
├── .env.example
├── docker-compose.yml
└── README.md
```

Generated directories such as `node_modules`, build output, caches, virtual environments, and local `.env` files are not source deliverables. Dockerfiles are provided for the backend and frontend; Compose starts only the local supporting PostgreSQL, Redis and Mailpit services.

## Local development

### Prerequisites

- Windows 10/11 with Docker Desktop and Docker Compose
- Python 3.12
- Node.js compatible with the frontend toolchain (Node 24 was used for local validation)

### 1. Configure environment safely

From the repository root, copy the example only when `.env` does not already exist. **Do not overwrite existing configuration.** Set a strong local `SECRET_KEY` and `POSTGRES_PASSWORD`; keep all real values out of Git.

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

### 2. Start supporting services

From the repository root:

```powershell
docker compose config -q
docker compose up -d --wait postgres redis mailpit
docker compose ps
```

Compose binds service ports to loopback. Mailpit's inbox is at `http://localhost:8025` and its SMTP endpoint is `localhost:1025`. No application container is defined.

### 3. Install, migrate, and run the backend

In a new PowerShell terminal:

```powershell
Set-Location backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m alembic upgrade head
python -m uvicorn app.main:app --reload
```

The backend loads the root `.env`. The default local API is `http://localhost:8000`; OpenAPI is available at `/docs`.

### 4. Install and run the frontend

In another PowerShell terminal:

```powershell
Set-Location frontend
npm ci
npm run dev
```

Open `http://localhost:5173`. The development API defaults to `http://localhost:8000`. The production build requires an HTTPS API origin; use a placeholder only to validate a build:

```powershell
$env:VITE_API_BASE_URL = "https://api.example.test"
npm run build
Remove-Item Env:\VITE_API_BASE_URL
```

The example origin is not a real service endpoint. Do not use it as a production configuration.

## Testing and quality checks

Run backend commands from `backend` and frontend commands from `frontend`:

```powershell
# Backend
Set-Location backend
python -m pytest -q
python -m pip check
python -m alembic upgrade head --sql

# Frontend
Set-Location ..\frontend
npm test -- --run
npm run lint
$env:VITE_API_BASE_URL = "https://api.example.test"
npm run build
Remove-Item Env:\VITE_API_BASE_URL
```

The PostgreSQL integration test requires `VOICEDESK_TEST_DATABASE_URL` and is restricted to the dedicated `voicedesk_test` database. Without that variable, that test is skipped. Do not point tests or migrations at production or a general development database.

## API overview

The API is versioned under `/api/v1`. Protected business routes derive tenant context from the authenticated user; a client-supplied business ID is not treated as authorization.

| Area | Endpoints |
|---|---|
| Health | `GET /health`, `GET /health/ready`, `GET /api/v1/health` |
| Authentication | `POST /auth/register`, `/login`, `/refresh`, `/logout`, `/forgot-password`, `/reset-password`; `GET /auth/me` |
| Business | `GET` / `PUT /business`; `GET` / `PUT /receptionist` |
| Customers | `GET` / `POST /customers`; `GET` / `PUT` / `DELETE /customers/{customer_id}` |
| Appointments | `GET` / `POST /appointments`; `GET` / `PUT` / `DELETE` / `appointments/{appointment_id}`; `POST /appointments/{appointment_id}/cancel` and `/reschedule`; `GET /appointments/{appointment_id}/audit` |
| FAQs | `GET` / `POST /knowledge/faqs`; `GET` / `PUT` / `DELETE /knowledge/faqs/{faq_id}` |
| Text mock sessions | `POST /voice/sessions`; `GET /voice/sessions` and `/voice/sessions/{session_id}`; `POST /voice/sessions/{session_id}/start`, `/messages`, and `/end` |
| Analytics and usage | `GET /analytics/summary`; `GET /usage/current` and `/usage/history` |
| Human handoff | `GET` / `POST /handoffs`; `GET` / `PATCH /handoffs/{handoff_id}`; staff, notifications, and request-history routes |

All routes above are prefixed with `/api/v1` except the root health/readiness endpoints. See [`docs/api-documentation.md`](docs/api-documentation.md) or the live `/docs` UI for request schemas and query parameters.

## Security and configuration notes

- Passwords use Argon2; reset tokens are stored as hashes and consumed once.
- Access and refresh JWT types are separated. Refresh sessions are tracked server-side and rotated; the refresh token is an HttpOnly cookie.
- Protected resources are scoped to the authenticated business, with additional database constraints for selected cross-tenant references.
- Authentication rate limiting is Redis-backed and fails closed when enabled but unavailable.
- Production settings require a strong signing secret, secure cookies, HTTPS frontend origin, SMTP TLS, and verified PostgreSQL TLS.
- `.env` contains local secrets and must never be committed or pasted into logs/issues. `.env.example` contains placeholders.
- Local compose, provider adapters, and these checks do not constitute production deployment certification.

## Implementation status and roadmap

### Implemented foundation

- Authenticated, single-owner business workspaces and password recovery
- Business profile, operating hours, receptionist preferences, customers, appointments, and FAQs
- Tenant-scoped REST APIs and persisted text mock sessions
- FAQ responses and guarded appointment workflow in the deterministic mock
- Frontend tests, backend tests, lint, migration chain, and local Compose support

### Planned work

1. Define a production deployment model, secret-management policy, and operational monitoring.
2. Select and validate real-time speech and language providers, with explicit privacy, consent, and retention controls.
3. Implement browser or telephony audio transport and test latency, errors, and recovery end-to-end.
4. Add a real staff notification/transfer integration and reliable escalation workflow.
5. Add analytics and billing only after the underlying events, consent, and product requirements are defined.

Until those integrations are implemented and tested, the receptionist must be described as a **text mock**, not a live voice agent.

## Additional documentation

- [Local setup guide](docs/setup-guide.md)
- [API documentation](docs/api-documentation.md)
- [Architecture notes](docs/architecture.md)
- [Database schema](docs/database-schema.md)
- [Project progress and verification history](PROJECT_PROGRESS.md)
