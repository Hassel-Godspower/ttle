# Source Acquisition, Reuse and Clean-Room Policy

TTLE may study mature projects and reuse components only where the exact licence permits it. Do not bypass, disguise, or ignore licence restrictions.

## Required audit for each candidate
1. Record canonical URL, owner, exact commit/tag, acquisition date, and method.
2. Acquire the complete revision, including submodules and Git LFS objects.
3. Inspect root, directory, and per-file licence notices, SPDX/REUSE metadata, documentation, and assets.
4. Resolve transitive dependencies and their licences.
5. Generate an SBOM and run vulnerability, secret, and malware scans.
6. Map reused modules/files to origin, licence, modifications, and required notices.
7. Obtain legal review for copyleft, network-copyleft, mixed licences, data obligations, or ambiguity.
8. Approve before merging; preserve notices and source-offer obligations.

## Clean-room implementation
Where code reuse is unsuitable, document public behavior, protocols, requirements, and mathematical algorithms, then independently implement. Do not copy protected source text, comments, tests, documentation, distinctive implementation structure, or assets. Clean-room practice reduces risk but is not a legal guarantee.

## Preliminary candidate decisions
- Traccar: Apache-2.0 candidate; evaluate exact revision and all dependencies/notices.
- Valhalla: MIT candidate; map data has separate licensing.
- GraphHopper: Apache-2.0 candidate; audit NOTICE and dependencies.
- Google OR-Tools: Apache-2.0 candidate; audit build and dependency notices.
- Flutter mobile_scanner: BSD-3-Clause candidate; audit package version and dependencies.
- OpenBoxes: EPL-1.0 identified in inspected source header; reference/legal-review path.
- Odoo: LGPL-3.0 root licence identified; individual addons/assets/dependencies may differ.
- PostGIS: GPL-2.0; no proprietary-core inclusion without legal review.
- Mosquitto: EPL-2.0 OR BSD-3-Clause dual licence; document chosen option.
- Apache Kafka: Apache-2.0; defer until scale warrants it.
- openTCS: mixed source/documentation/assets notices; outside initial scope.
- OpenStreetMap data: ODbL; attribution and database obligations are separate from routing-engine software licences.

This is preliminary engineering guidance, not final legal approval to ship.