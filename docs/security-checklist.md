# Security checklist

- Rotate `SECRET_KEY` through secret-manager versioning.
- Keep refresh cookies HttpOnly and require Secure in production.
- Restrict CORS to the exact HTTPS frontend origin.
- Keep authentication rate limiting enabled.
- Use PostgreSQL TLS verification and least-privilege credentials.
- Validate and tenant-scope every customer, appointment, session, handoff and notification.
- Keep LocalAI mock providers as the default until providers are configured.
- Require explicit provider credentials and HTTPS outside local development.
- Bound multipart audio size and validate MIME types.
- Keep usage accounting enforced inside the database transaction.
- Do not log passwords, tokens, cookies, database URLs or customer audio/text.
- Run secret scanning before every release.
- Rotate SMTP and provider credentials on compromise.
- Reassess dependencies and audit access quarterly.
