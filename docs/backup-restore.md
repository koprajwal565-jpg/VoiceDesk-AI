# Backup and restore procedures

## Requirements
- Automated managed PostgreSQL backups.
- A separate encrypted off-host copy.
- Separate key custody for backup encryption.
- Retention based on legal, customer and recovery requirements.
- Monitoring and alerts for every backup job.

This repository contains no backup credentials. Never place secrets in `.env.example`,
documentation, Git, logs or screenshots.

## Restore drill
1. Restore only from an approved immutable backup into an isolated database.
2. Verify schema revision with `alembic current`.
3. Run read-only and tenant-isolation checks.
4. Test application readiness against the restored database.
5. Record RPO, RTO and validation results.
6. Destroy the isolated restore database only through the approved infrastructure process.

Do not restore into production as a test. Do not drop or recreate development volumes.
