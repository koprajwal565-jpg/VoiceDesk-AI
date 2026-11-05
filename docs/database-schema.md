# VoiceDesk AI Database Schema

Production persistence uses PostgreSQL through SQLAlchemy. Alembic migrations are in `backend/migrations/versions`; tests use an isolated in-memory SQLite database.

## Implemented tables

### `users`
UUID primary key, unique email, full name, Argon2 password hash, active flag, and creation timestamp. Each user owns one initial business workspace.

### `businesses`
UUID primary key, unique owner FK to `users`, unique slug, name, industry, description, contact phone/email, address, IANA timezone, JSON working-hours map, and timestamps.

### `refresh_sessions`
Database-tracked refresh-token `jti`, user FK, expiration, revocation timestamp, and creation time. Refresh rotation revokes the previous session.

### `password_reset_tokens`
User FK, SHA-256 token digest, expiry, use timestamp, and creation time. Raw reset tokens are not stored.

### `receptionist_settings`
One-to-one business FK, receptionist name, greeting, language, tone, instructions, availability flag, and update timestamp. Settings are initialized with defaults on first read.

### `customers`
UUID primary key, business FK, name, optional phone/email/notes, and timestamps. Business ID is indexed.

### `appointments`
UUID primary key, business FK, customer FK, service label, timezone-aware start/end timestamps, status, optional notes, and timestamps. A composite `(customer_id, business_id)` foreign key prevents cross-tenant customer references. Check constraints enforce positive intervals and supported statuses.

### `faqs`
UUID primary key, business FK, question, answer, and timestamps. Business ID is indexed.

## Tenant isolation and relationships
- Every business-owned row includes `business_id`.
- Management endpoints obtain the business from the authenticated user and apply that business ID in reads and writes. IDs belonging to another tenant are returned as `404`.
- Deleting a business cascades to its dependent settings and records. Appointments restrict customer deletion while appointment history exists.
- Appointment overlap checks serialize writes using a PostgreSQL row lock on the business record, then check active appointments before commit.

## Planned, not yet implemented
Business-member invitations/roles, service catalog, calls/transcripts, leads, uploaded documents, integrations, and audit logs remain future schema work.
