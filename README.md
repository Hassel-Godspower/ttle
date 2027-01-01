# TTLE — Traceability, Tracking & Logistics Engineering

TTLE is an enterprise platform for traceability, tracking, custody, warehouse operations, transportation, delivery, and logistics governance.

## Foundational decisions
- QR codes are the only physical identity technology in the initial product.
- Only authorized management roles may issue, reprint, replace, or revoke QR identities.
- QR payloads contain opaque identifiers, never personal data or credentials.
- GPS describes an authorized employee device during an active work context; it does not prove an item's location.
- Item movement is established by authenticated scans, assignments, custody handovers, and evidence.
- Each customer receives an independently configured, customer-owned deployment on-premises or in a private cloud.
- Individual accounts, role/attribute-based authorization, append-only events, audit, and offline synchronization are mandatory.

## Workspaces
Management console; warehouse portal; employee portal; driver/logistics app; customer portal; customer provisioning and app distribution service.

## Architecture documents
- [Master architecture](docs/MASTER_ARCHITECTURE.md)
- [Source acquisition policy](docs/SOURCE_ACQUISITION_POLICY.md)
- [Engine registry](architecture/ENGINE_REGISTRY.yaml)
- [Repository audit register](research/REPOSITORY_AUDIT_REGISTER.csv)
- [Foundation v0.4 employee portal](docs/FOUNDATION_V0_4_EMPLOYEE_PORTAL.md)
- [Foundation v0.5 management console](docs/FOUNDATION_V0_5_MANAGEMENT_CONSOLE.md)

## Run the employee portal locally
1. Start the FastAPI backend using the root development instructions.
2. Copy `web/.env.example` to `web/.env.local` and set `TTLE_API_URL` to the backend origin.
3. Run:
   ```bash
   cd web
   npm install
   npm run dev
   ```
4. Open `http://localhost:3000`. Enter the employee portal slug configured for the tenant. Employees activate using the one-time invitation token supplied by an authorized administrator.

## Initial acceptance journey
An administrator configures a company, departments, facilities, and users. Management registers an item and issues its QR identity. Warehouse staff receive and scan it. Dispatch assigns a driver. The driver accepts, scans loading, shares location only during the authorized assignment, and completes delivery with recipient confirmation. TTLE reconstructs item history, custody, authorized GPS observations, and evidence. Management sends an instruction, employees acknowledge it, and an auditable report is exported. The flow must tolerate intermittent connectivity and duplicate submissions.

## Repository status
The repository contains a modular FastAPI foundation, tenant-scoped organization and identity APIs, session governance, a Next.js employee portal, and an installation-level management console. The operational traceability, warehouse, dispatch, communications, driver GPS, and mobile application modules remain planned work. No upstream source is considered integrated until its exact revision, file-level licensing, dependencies, notices, and security posture have been audited.
