# TTLE Foundation v0.5 — Management Console

## Delivered
- A Next.js management console at `/management`.
- Installation-level management-key sign-in, verified by the FastAPI management-session endpoint.
- Management key held in a 30-minute HttpOnly, Secure-in-production, SameSite=Strict cookie; it is not stored in browser JavaScript.
- Explicit server-side proxy allowlist for management endpoints.
- Customer tenant creation and tenant listing.
- Customer company settings: legal/display name, logo URL, brand colors, timezone, employee portal slug.
- Organizational-unit creation and listing for departments, facilities and teams.
- Employee registration, reporting-manager and unit assignment, and one-time invitation link generation.
- Role creation, account inventory and role assignment with tenant or organizational-unit scope.
- Management-authorized QR identity issuance.
- Management overview with customer, employee, organization-unit and account counts.
- Mobile-responsive administration layout.
- Added management API inventory endpoints and regression tests.
- Employee activation links now use `TTLE_PORTAL_BASE_URL`, not the API resolver origin.

## Routes
- `/management` — installation management console.
- `/portal/{portal_slug}` — company-branded employee portal.
- `/portal/{portal_slug}/activate?token=...` — employee account activation.

## Configuration
- Backend `TTLE_MANAGEMENT_API_KEY`: bootstrap management credential. Replace with a unique secret and do not commit it.
- Backend `TTLE_PORTAL_BASE_URL`: public Next.js portal origin used in employee activation links.
- Next.js server `TTLE_API_URL`: reachable FastAPI origin.
- Next.js must run over HTTPS in production so the management cookie is Secure.

## Security boundary and limitations
The management console currently authenticates with a shared installation bootstrap key. This is transitional administrative access, not the final enterprise identity model. It is not tenant-specific, not attributable to an individual administrator, and does not provide MFA, administrator lifecycle, granular administrator RBAC, approval workflows or comprehensive admin audit trails. Keep the console behind customer-approved network controls and replace the bootstrap key with individually authenticated administrator accounts, MFA, scoped authorization, audit and rate limiting before production.

QR issuance creates an opaque resolver identity. This release does not yet include label rendering/printing, QR replacement workflow, or a full QR inventory screen. Role assignment supports tenant, department, facility and team scopes; the management UI is a foundation and does not yet implement a full permission catalogue or approval process.

The console does not yet deliver operational workflows: inventory, warehouse receiving/picking, custody, dispatch, route planning, GPS, driver mobile app, notifications, internal communications, customer self-service provisioning or reporting. Those are subsequent modules.
