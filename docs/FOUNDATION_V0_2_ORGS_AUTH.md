# TTLE Foundation v0.2 — ORGS + AUTH

## Delivered
- Tenant company settings: legal name, logo URL, brand colors, timezone and unique employee portal slug.
- Organizational units: departments, facilities and teams with parent links.
- Employee records with employee number, contact, org unit and reporting manager.
- Tenant-scoped role definitions and role assignments with tenant/department/facility/team scope.
- Individual employee account provisioning through one-time activation invitations.
- Activation tokens are high-entropy random values; only SHA-256 token digests are stored. Tokens expire after 24 hours and are single-use.
- Local credential activation uses Argon2id through Argon2's configured PasswordHasher.
- Login returns a 15-minute signed JWT with tenant and role claims. Eight failed attempts temporarily lock the account for 15 minutes.
- Alembic migration baseline for the initial and organizational identity tables.

## API sequence
1. Management creates a tenant.
2. Management configures tenant branding and portal slug.
3. Management creates departments, facilities and teams.
4. Management registers employees and optional manager relationships.
5. Management creates role definitions and grants scoped roles after account creation.
6. Management invites an employee. The activation URL is returned to the authorized caller; connect a verified mail delivery provider before production.
7. Employee activates using the one-time token and a password of at least 12 characters.
8. Employee signs in using tenant slug, email and password; /api/v1/me returns the authenticated account profile.

## Security boundary and limitations
- Existing X-TTLE-Management-Key remains a transitional bootstrap credential. It is not an employee identity system and must be replaced by OIDC/OAuth2 administrator authentication, MFA, scoped authorization and managed secrets before production.
- Local password/JWT authentication is an initial adapter, not a complete enterprise SSO deployment. OIDC provider integration, refresh-token rotation, device/session management, account recovery, MFA enrollment and audit events remain to be implemented.
- Management endpoints currently authorize by shared bootstrap key, not by role/department/facility. Role assignment data is stored, but a complete policy enforcement layer for every operational API is not yet wired.
- Invitation delivery is not automatic. The activation URL is returned to the authorized management caller and must be delivered through an approved email service.
- Employee deactivation and credential/session revocation endpoints are not yet implemented.
- Database create_all was removed from application startup. Run alembic upgrade head before starting a new or upgraded deployment.
- This increment is a development foundation, not production certification.

## Migration
Run: alembic upgrade head
