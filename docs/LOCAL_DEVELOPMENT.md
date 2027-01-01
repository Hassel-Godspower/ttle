# Local Development — Foundation v0.1

## Prerequisites
- Python 3.11+
- Docker Engine and Docker Compose
- Git

## Run with local SQLite
1. Copy .env.example to .env.
2. Set TTLE_MANAGEMENT_API_KEY to a long random secret.
3. Create a virtual environment and install: `python -m venv .venv`, `source .venv/bin/activate`, `pip install -e '.[test]'`.
4. Start the API: `uvicorn backend.app.main:app --reload`.
5. Open http://localhost:8000/docs and run tests with `pytest`.

## Run with PostgreSQL
Set POSTGRES_PASSWORD and TTLE_MANAGEMENT_API_KEY in the shell, then run `docker compose up --build`. The API listens on port 8000 and PostgreSQL data is stored in the ttle_pgdata volume.

## Bootstrap API
All write operations in this foundation release require the X-TTLE-Management-Key header. This is a temporary bootstrap control, not the final employee authentication architecture.

Create a tenant with POST /api/v1/tenants and JSON body containing name and slug. Use the returned tenant ID to issue a QR identity through POST /api/v1/tenants/{tenant_id}/qr-identities. QR issuance requires subject_type, subject_id, and issued_by. Submit operational events to POST /api/v1/tenants/{tenant_id}/events with a unique idempotency_key. Repeating the same request returns the existing event rather than inserting a duplicate.

## Current limitations
- This release uses SQLAlchemy metadata creation for development bootstrap; production migrations must be introduced before customer deployment.
- The management API key is temporary. Replace it with OIDC/OAuth2-compatible individual identity, short-lived tokens, MFA for privileged users, RBAC/ABAC, and device/session controls before production.
- Event ingestion is management-key protected in this release. Employee and driver token scopes are not yet implemented.
- QR resolution does not authenticate a user. Production mobile workflows must authenticate and authorize before returning protected subject information.
- QR image rendering, label printing, revocation/replacement workflows, offline mobile queue, custody state machine, and GPS ingestion are subsequent milestones.
- Do not expose this foundation to the public internet without the production security controls above.
