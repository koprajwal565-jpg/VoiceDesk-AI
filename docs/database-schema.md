# VoiceDesk AI Database Schema

PostgreSQL is the application database, managed with SQLAlchemy and Alembic. Automated tests may use isolated SQLite databases; the PostgreSQL integration test is restricted to the explicitly configured `voicedesk_test` database.

## Implemented tables

| Table | Purpose and important constraints |
|---|---|
| `users` | Account email (unique), full name, Argon2 password hash, active flag, and creation timestamp |
| `businesses` | One initial workspace per owner (`owner_user_id` unique), unique slug, profile, timezone, and JSON operating hours |
| `refresh_sessions` | Server-tracked refresh-token ID, user, expiry, revocation, and creation timestamps |
| `password_reset_tokens` | User, unique SHA-256 token digest, expiry, use timestamp; raw reset token is not stored |
| `receptionist_settings` | One-to-one business configuration: name, greeting, language, tone, instructions, availability |
| `customers` | Business-owned name and optional contact/notes fields |
| `appointments` | Business, customer, service, timezone-aware interval, status, and optional notes |
| `appointment_audit_events` | Identity-verified cancellation/rescheduling action, actor, idempotency key, operation details, and timestamp |
| `faqs` | Business-owned question and answer |
| `voice_sessions` | Business, optional customer association, status, summary, workflow state, and start/end timestamps |
| `voice_messages` | Session/business, role, content, and creation timestamp; mock conversation transcript |
| `handoff_staff` | Business-scoped staff recipients for human follow-up |
| `handoff_requests` | Tenant-scoped human handoff subject, reason, priority, status, session/customer association, and assignment |
| `handoff_history` | Append-only handoff status, assignment, and priority events |
| `in_app_notifications` | Tenant-scoped handoff notifications and read state |
| `voice_usage_events` | Tenant/session-scoped provider operation units for chat, transcription, and synthesis |

## Relationships and ownership

- `users` owns at most one `businesses` row; a business owns its settings, customers, appointments, FAQs, and voice sessions.
- A customer may have appointments and may be associated with voice sessions.
- A voice session owns its messages. Messages are constrained to the same business as their session using a composite `(session_id, business_id)` foreign key.
- Appointments reference customers with a composite `(customer_id, business_id)` foreign key, preventing a cross-business customer association. Appointment end must be after start and status is constrained to the supported set.
- Appointment operation audit events belong to the same business and appointment and use a business-scoped unique idempotency key.
- Handoff requests, staff, histories, and notifications are all business-scoped; API checks also validate customer, voice-session, and staff ownership before linking records.
- Refresh sessions and password-reset tokens belong to users.
- Business ownership is determined by the authenticated account in API/service logic. Do not treat opaque IDs as authorization.

The optional voice-session-to-customer FK uses `ON DELETE SET NULL`; the database FK alone does not encode customer/business equality. Application code must validate that association against the authenticated business.

## Operational behavior

Appointments are checked for overlapping active intervals by business; writes serialize using a PostgreSQL row lock on the business record. This application-level strategy is not a database exclusion constraint.

Deleting a business cascades to its dependent workspace data. Customer deletion is restricted while appointment history exists; a voice-session customer reference is nullable on customer deletion. Do not use database resets or destructive migrations on user data.

## ER diagram

See the Mermaid ER diagram in [`assets/diagrams.md`](assets/diagrams.md), which includes all current model entities and ownership relationships.

For readable browser rendering, the ER diagram is split into two responsive views. Business and Customer are repeated in the operations view for context:

![Identity and business data ER diagram](assets/database-er-identity.svg)

![Appointments and mock sessions ER diagram](assets/database-er-operations.svg)

## Not present in the schema

There are no business-member/invitation roles, service catalog, uploaded documents, external integration records, or telephony calls. `voice_sessions` and `voice_messages` are persisted transcripts; they are not evidence of real phone calls. Usage plan limits and billing are not yet enforced.
