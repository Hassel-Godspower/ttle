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

## Initial acceptance journey
An administrator configures a company, departments, facilities, and users. Management registers an item and issues its QR identity. Warehouse staff receive and scan it. Dispatch assigns a driver. The driver accepts, scans loading, shares location only during the authorized assignment, and completes delivery with recipient confirmation. TTLE reconstructs item history, custody, authorized GPS observations, and evidence. Management sends an instruction, employees acknowledge it, and an auditable report is exported. The flow must tolerate intermittent connectivity and duplicate submissions.

## Repository status
This repository was confirmed empty at initialization. These first commits establish the project foundation. No upstream source is considered integrated until its exact revision, file-level licensing, dependencies, notices, and security posture have been audited.