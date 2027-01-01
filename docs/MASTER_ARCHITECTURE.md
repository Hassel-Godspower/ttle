# TTLE Master Architecture — Foundation v1.0

## Product definition
TTLE connects physical QR identity, custody, inventory, warehouse work, dispatch, driver execution, delivery evidence, organizational communication, and audit reporting. It is not a core ERP or dedicated hardware tracking network; it integrates with customer systems through governed adapters.

## Deployment
Use one governed codebase with repeatable customer-specific configuration. Each customer has an isolated installation, database boundary, object-storage namespace, secrets, identity configuration, branding, and app distribution settings. Customer-owned on-premises/private-cloud deployment is the baseline. Docker Compose supports development and initial installations; orchestration is introduced only when justified.

The company-specific employee download URL is an activation and distribution entry point, not an authentication bypass. Enrollment requires a valid invitation or administrator-issued activation credential and individual login.

## Application surfaces
- Management: organization setup, policies, QR governance, assignments, approvals, dashboards, communications, exceptions, analytics, reports, audit.
- Warehouse: receiving, put-away, movement, picking, packing, loading, counts, discrepancy reporting.
- Employee: tasks, instructions, messages, acknowledgements, reporting, escalation.
- Driver: assignment acceptance, route/task view, QR scans, work-context location, incidents, proof of delivery, offline queue.
- Customer: permitted consignment visibility, milestones, delivery confirmation, documents.
- Provisioning: customer configuration, branding, identity, release channel, app distribution metadata.

## Canonical domain engines
NUME Numerical Foundation; ORGS Organization Structure; IDEN Entity Identity; QRID QR Identity Registry; AUTH Access Governance; EVNT Event Processing; TRCE Traceability; CUST Custody; INVT Inventory; WHSE Warehouse; LOCT Location Intelligence; GEOF Geofencing; TRAN Transportation; ROUT Routing and Optimization; DELV Delivery; FLEET Fleet and Driver; COMM Communications; EXCP Exceptions; RPRT Reporting; AUDT Audit and Governance.

These are domain boundaries, not a requirement for twenty microservices. Start with a modular monolith and explicit contracts.

## Event envelope
Every event carries an immutable event ID, tenant ID, event type/schema version, actor and session/device reference, subject, event_time, recorded_at, source, idempotency key, correlation/causation IDs, facility/assignment context, validated payload, evidence references, and provenance. Preserve device event time separately from trusted server receipt time.

## QR lifecycle
QR payload is a high-entropy opaque identifier or signed resolver URL. Server-side registry owns lifecycle state: draft, issued, active, suspended, replaced, revoked. Reprints are audited. Scanning never grants access; authorization checks tenant, user, role, facility, assignment, and workflow state.

## Custody and inventory
Custody transitions validate current state, actor authority, intended recipient/destination, timestamps, and acceptance/evidence requirements. Disputes and pending handovers remain explicit. Inventory uses decimal quantities, explicit units, and auditable ledger events; conflicts are not resolved by last-write-wins.

## Location and privacy
Collect device location only during authorized work context and according to policy. Explain purpose, show tracking state, enforce retention and access control, and stop outside work context. Background location is not guaranteed continuously on every mobile platform. GPS is corroborating evidence, not proof of item location.

## Offline synchronization
Mobile events use durable local queues, client event IDs, idempotency keys, authenticated encrypted sync, retry, and domain-aware conflict resolution.

## Initial technology direction
Next.js/TypeScript web console; Flutter mobile; FastAPI service layer; PostgreSQL; S3-compatible evidence storage; transactional outbox and workers initially; evaluate Valhalla/GraphHopper for routing and OR-Tools for optimization behind TTLE-owned interfaces. Select QR scanner packages only after version/dependency/licence audit. Do not make PostGIS a proprietary-core dependency without legal review of GPL obligations.

## Release gate
Test tenant isolation, unauthorized QR lifecycle actions, duplicate events, offline replay, custody disputes, stock reconciliation, GPS policy enforcement, delivery evidence, audit export, and customer branding/configuration.