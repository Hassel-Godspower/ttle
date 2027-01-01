# TTLE Foundation v0.3 — AUTH Governance & Employee Portal

## Delivered
- Persistent server-side account sessions tied to JWT ID (jti).
- Access tokens are rejected if their session is expired, revoked, mismatched, or the account is disabled.
- Employee logout revokes the active session immediately.
- Management can deactivate an employee; the employee account is disabled and all active sessions are revoked.
- Company-branded employee portal bootstrap endpoint.
- Authenticated employee home endpoint with company branding, employee profile, department/org unit, manager and current roles.
- Scoped people-management endpoint returns only the manager's direct reports and requires a tenant-wide or matching department/team/facility assignment for people_manager or tenant_admin.
- Management account inventory endpoint.
- Alembic migration 20270101_0002 adds revocable account sessions.

## New endpoints
- GET /api/v1/portal/{portal_slug}/branding — public branding only.
- GET /api/v1/portal/me — authenticated employee home.
- GET /api/v1/portal/team — scoped manager view of direct reports.
- POST /api/v1/auth/logout — revoke current session.
- GET /api/v1/tenants/{tenant_id}/accounts — management account inventory.
- POST /api/v1/tenants/{tenant_id}/employees/{employee_id}/deactivate — disable account and revoke sessions.

## Security notes
- Session revocation is enforced on every authenticated request; JWTs are not accepted merely because their signature remains valid.
- Role assignment scope is checked against the employee's current organizational unit for the team endpoint. Other operational endpoints must use the same authorization policy before being exposed.
- Bootstrap management-key protection remains transitional and must be replaced with individually authenticated administrator identities, MFA, managed secrets and audited authorization.
- This is an API foundation. It does not yet include a full web frontend, task/communications modules, OIDC federation, refresh-token rotation, recovery flows, or production rate-limiting infrastructure.
