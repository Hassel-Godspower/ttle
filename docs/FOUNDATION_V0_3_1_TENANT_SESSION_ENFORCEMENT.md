# TTLE Foundation v0.3.1 — Tenant Session Enforcement

## Security correction
Every authenticated request now verifies that the account's customer tenant still exists and is active. Deactivating a tenant therefore invalidates access for already-issued bearer tokens without waiting for token expiry.

## Verification
A regression test creates and activates an employee, signs in, deactivates the tenant at the database layer, and verifies that the previously valid token receives HTTP 401.

This is a focused authorization correction. It does not replace the remaining production requirements documented in v0.3, including OIDC federation, MFA, administrator identity, rate limiting, recovery, and full authorization-policy coverage.
