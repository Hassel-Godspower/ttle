# TTLE Foundation v0.4 — Employee Portal Application

## Delivered
- A Next.js 15 / React 19 / TypeScript employee portal in `web/`.
- Company-portal sign-in with tenant slug, employee email and password.
- Invitation-token account activation.
- Employee overview populated from the authenticated `/api/v1/portal/me` API.
- Team workspace backed by the scoped `/api/v1/portal/team` API.
- Company branding bootstrap through `/api/v1/portal/{portal_slug}/branding`.
- Sign-out routed through the API so the server-side session is revoked.
- Responsive desktop and mobile layout.
- Same-origin server-side API proxy with a short-lived HttpOnly session cookie. The bearer token is not exposed to browser JavaScript.
- Explicit API route allowlist; the proxy is not an unrestricted URL forwarder.

## Configuration
Set `TTLE_API_URL` in the Next.js server environment to the reachable FastAPI origin, e.g. `http://127.0.0.1:8000`. See `web/.env.example`.

Run locally:
```bash
cd web
npm install
npm run dev
```

## Scope boundaries
The current screen is a working employee identity/profile portal and a role-protected direct-report view. Assignments, internal messaging, notifications, employee directory, QR workflows, warehouse, dispatch, GPS and driver workflows are not implemented by this release; the interface labels future areas rather than pretending they are live.

The current API still has transitional management-key endpoints. This web portal does not make those endpoints production-safe. Deploy only behind the organization's approved network and security controls until administrator identity, MFA, full authorization-policy coverage, rate limiting, recovery and security review are complete.

## Portal routing and activation links
The frontend serves company portal routes at `/portal/{portal_slug}` and activation routes at `/portal/{portal_slug}/activate?token=...`. Configure backend `TTLE_PORTAL_BASE_URL` to the deployed Next.js origin. Keep `TTLE_PUBLIC_BASE_URL` pointed at the API/public resolver origin; the two origins serve different purposes.
