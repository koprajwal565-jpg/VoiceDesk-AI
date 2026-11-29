# Environment variables

Secret names must remain in the deployment secret manager. See `.env.example` for
non-secret local defaults.

- `APP_ENV`: `development` or `production`
- `SECRET_KEY`: signing secret; at least 32 bytes in production
- `DATABASE_URL`: PostgreSQL connection with `sslmode=verify-full` or `verify-ca`
- `VOICEDESK_TEST_DATABASE_URL`: dedicated PostgreSQL database named `voicedesk_test`
- `REDIS_URL`: Redis for authentication and endpoint rate limiting
- `FRONTEND_ORIGIN`: exact frontend HTTPS origin
- `COOKIE_SECURE`: `true` in production
- `SMTP_*`: verified TLS SMTP configuration
- `VOICE_*`, `LOCALAI_*`: provider selection and configuration
- `VOICE_AUDIO_MAX_BYTES`: multipart audio upload limit
- `USAGE_PLAN_LIMITS_JSON`: Free, Starter, Professional and Business monthly limits
- `VITE_API_BASE_URL`: exact public HTTPS API origin
