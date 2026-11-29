# VoiceDesk AI API

The FastAPI application exposes REST routes under `/api/v1`. OpenAPI and Swagger UI are available at `/docs`; ReDoc is at `/redoc`.

Protected business routes require a bearer access token. The API resolves the caller's business from the authenticated user; clients cannot choose a tenant by submitting a business ID. Resource IDs from other businesses are not authorization.

## Health

| Method and path | Behavior |
|---|---|
| `GET /health` | Liveness |
| `GET /api/v1/health` | Versioned API liveness |
| `GET /health/ready` | Checks PostgreSQL and Redis when auth rate limiting is enabled; returns `503` when a required dependency is unavailable |

Readiness does not verify SMTP delivery or external model availability.

## Authentication

| Method and path | Behavior |
|---|---|
| `POST /api/v1/auth/register` | Creates an account and initial business workspace |
| `POST /api/v1/auth/login` | Verifies credentials and issues access token plus refresh cookie |
| `POST /api/v1/auth/refresh` | Rotates a server-tracked refresh session |
| `POST /api/v1/auth/logout` | Revokes the refresh session |
| `GET /api/v1/auth/me` | Returns authenticated account and business |
| `POST /api/v1/auth/forgot-password` | Requests password-reset email |
| `POST /api/v1/auth/reset-password` | Consumes a single-use reset token |

Registration, login, reset request, and reset completion are Redis-rate-limited per endpoint and client IP. When enabled rate limiting cannot reach Redis, the request fails closed. Reset responses avoid disclosing whether an account exists. Local SMTP is captured by Mailpit.

## Business and receptionist

| Method and path | Behavior |
|---|---|
| `GET /api/v1/business` | Read current business profile and operating hours |
| `PUT /api/v1/business` | Update profile and operating hours |
| `GET /api/v1/receptionist` | Read current receptionist settings (defaults are initialized if absent) |
| `PUT /api/v1/receptionist` | Update receptionist settings |

## Customers

| Method and path | Behavior |
|---|---|
| `GET /api/v1/customers` | List/search/page current business customers |
| `POST /api/v1/customers` | Create a customer |
| `GET /api/v1/customers/{customer_id}` | Read a customer |
| `PUT /api/v1/customers/{customer_id}` | Update a customer |
| `DELETE /api/v1/customers/{customer_id}` | Delete when permitted by appointment history |

## Appointments

| Method and path | Behavior |
|---|---|
| `GET /api/v1/appointments` | List and filter current business appointments |
| `POST /api/v1/appointments` | Create after request, customer-ownership, interval, and availability validation |
| `GET /api/v1/appointments/{appointment_id}` | Read an appointment |
| `PUT /api/v1/appointments/{appointment_id}` | Update an appointment |
| `POST /api/v1/appointments/{appointment_id}/cancel` | Cancel only with explicit confirmation, customer ID/phone verification, and an idempotency key |
| `POST /api/v1/appointments/{appointment_id}/reschedule` | Reschedule only after identity verification, explicit confirmation, future-time/business-hours/overlap checks, and an idempotency key |
| `GET /api/v1/appointments/{appointment_id}/audit` | Read tenant-scoped cancellation/rescheduling audit history |
| `DELETE /api/v1/appointments/{appointment_id}` | Delete an appointment |

Supported query parameters and request/response schemas are in the generated OpenAPI document. Appointment customer references must belong to the same business.

## FAQs

| Method and path | Behavior |
|---|---|
| `GET /api/v1/knowledge/faqs` | List/search FAQs for the current business |
| `POST /api/v1/knowledge/faqs` | Create an FAQ |
| `GET /api/v1/knowledge/faqs/{faq_id}` | Read an FAQ |
| `PUT /api/v1/knowledge/faqs/{faq_id}` | Update an FAQ |
| `DELETE /api/v1/knowledge/faqs/{faq_id}` | Delete an FAQ |

## Text mock voice sessions

| Method and path | Behavior |
|---|---|
| `POST /api/v1/voice/sessions` | Create a persisted session |
| `GET /api/v1/voice/sessions` | List session history for the current business |
| `GET /api/v1/voice/sessions/{session_id}` | Read a session and persisted messages |
| `POST /api/v1/voice/sessions/{session_id}/start` | Start the mock session |
| `POST /api/v1/voice/sessions/{session_id}/messages` | Submit a typed message to the mock workflow |
| `POST /api/v1/voice/sessions/{session_id}/end` | End the session and persist final state |
| `POST /api/v1/voice/sessions/{session_id}/audio` | Upload one bounded browser recording for configured STT; persists the transcript and returns optional configured TTS audio. Mock providers return a clear unavailable response. |

The audio route is provider-gated and is not a telephony or streaming API. Optional LocalAI-compatible provider adapters are disabled by default.

## Human handoff

| Method and path | Behavior |
|---|---|
| `POST /api/v1/handoffs/staff` | Add a business-scoped staff recipient |
| `GET /api/v1/handoffs/staff` | List active staff recipients |
| `POST /api/v1/handoffs` | Create a tenant-scoped handoff request and in-app notification |
| `GET /api/v1/handoffs` | List requests, optionally filtered by status |
| `GET /api/v1/handoffs/{handoff_id}` | Read a request |
| `PATCH /api/v1/handoffs/{handoff_id}` | Change status/priority or assign active staff; assignment attempts optional SMTP delivery |
| `GET /api/v1/handoffs/{handoff_id}/history` | Read request history |
| `GET /api/v1/handoffs/notifications` | List tenant-scoped in-app notifications |

## Interactive contract

Use `/docs` against a running local API for exact field validation, query parameters, and response schemas. Do not paste credentials or production customer data into the interactive docs. Tests and migrations must use the dedicated test database; see [`setup-guide.md`](setup-guide.md).
