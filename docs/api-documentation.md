# VoiceDesk AI API Documentation

The FastAPI application exposes versioned REST endpoints under `/api/v1`. OpenAPI and Swagger UI are available at `/docs`; ReDoc is available at `/redoc`.

All business-management routes require a valid access token. The API resolves the caller's owned business from the authenticated user; clients cannot select another tenant by passing a business ID.

## Authentication
- `POST /api/v1/auth/register` — create an account and initial business workspace.
- `POST /api/v1/auth/login` — authenticate and issue access/refresh tokens.
- `POST /api/v1/auth/refresh` — rotate the refresh session.
- `POST /api/v1/auth/logout` — revoke the refresh session.
- `GET /api/v1/auth/me` — return the authenticated user and business.
- `POST /api/v1/auth/forgot-password` and `POST /api/v1/auth/reset-password` — email and consume a single-use password reset token.

## Business settings and receptionist
- `GET /api/v1/business` — read business name, industry, description, contact details, address, timezone, and working hours.
- `PUT /api/v1/business` — update business profile fields.
- `GET /api/v1/receptionist` — read receptionist settings (creates defaults on first read).
- `PUT /api/v1/receptionist` — update name, greeting, language, tone, instructions, and availability.

## Customers
- `GET /api/v1/customers?q=...&limit=...&offset=...` — search and page through customers.
- `POST /api/v1/customers` — create a customer.
- `GET /api/v1/customers/{customer_id}` — read a customer.
- `PUT /api/v1/customers/{customer_id}` — update a customer.
- `DELETE /api/v1/customers/{customer_id}` — delete a customer with no appointments; otherwise returns `409` to preserve appointment history.

## Appointments
- `GET /api/v1/appointments?q=...&status=...&starts_after=...&starts_before=...&limit=...&offset=...` — search and filter appointments.
- `POST /api/v1/appointments` — create an appointment with timezone-aware start/end values.
- `GET /api/v1/appointments/{appointment_id}` — read an appointment.
- `PUT /api/v1/appointments/{appointment_id}` — update an appointment.
- `POST /api/v1/appointments/{appointment_id}/cancel` — cancel an appointment.
- `DELETE /api/v1/appointments/{appointment_id}` — permanently delete an appointment.

Active appointment intervals are checked for overlap within the business. Appointment customer references are constrained to the same business.

## Knowledge base
- `GET /api/v1/knowledge/faqs?q=...` — list/search FAQs.
- `POST /api/v1/knowledge/faqs` — create an FAQ.
- `GET /api/v1/knowledge/faqs/{faq_id}` — read an FAQ.
- `PUT /api/v1/knowledge/faqs/{faq_id}` — update an FAQ.
- `DELETE /api/v1/knowledge/faqs/{faq_id}` — delete an FAQ.

## Not implemented
Calls, call transcripts, document uploads, AI-agent session/test endpoints, analytics, billing, and external voice integrations are not available yet.
