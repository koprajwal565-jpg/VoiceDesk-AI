# Testing guide

## Unit and integration tests
Run backend tests from `backend`:

`py -3.12 -m pytest -q`

Run frontend tests and lint from `frontend`:

`npm test -- --reporter=dot`
`npm run lint`
`npm run build -- --mode development`

For a production build, set `VITE_API_BASE_URL` to the real HTTPS API origin before
running `npm run build`. Never substitute a placeholder origin when certifying production.

## Dedicated PostgreSQL tests
Set `VOICEDESK_TEST_DATABASE_URL` to a PostgreSQL connection whose database name is exactly
`voicedesk_test`. Apply migrations before running integration tests:

`alembic upgrade head`
`py -3.12 -m pytest tests/test_postgres_integration.py -q`

Never use the development or production URL for this variable. Integration cleanup removes
only test-created records and never drops the database or Docker volume.

## Playwright
Playwright requires the actual dedicated PostgreSQL database URL. It starts the API and
frontend locally, then runs real authenticated browser workflows:

`$env:VOICEDESK_TEST_DATABASE_URL="postgresql+psycopg://.../voicedesk_test"`
`npm run test:e2e`

The test runner fails immediately if the URL is missing. It does not use mocked frontend
APIs or substitute a fake database.
