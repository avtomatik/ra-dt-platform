# Collector / Portal — stage 1 composition boundaries

Status: local code organization only, not a new deployment architecture.

The existing `radp.bootstrap.container.Container` is the combined runtime
composition root. It shares the current Database and OID repository between
`radp.collector.runtime.CollectorRuntime` and `radp.portal.runtime.PortalRuntime`.
Existing API routes, CLI entrypoints, Ofelia jobs and Compose services continue
to use the facade unchanged.

| Component | Responsibilities |
| --- | --- |
| Collector | RA transport/client, certificate decoding and ingestion, synchronization, write repository |
| Portal | Local certificate query repository, reporting projection, XLSX and OID registry export |
| Combined composition root | Shared settings/persistence, bootstrap, doctor, compatibility facade |

Portal composition does not instantiate RA transport. This is not yet security
isolation: the combined process still exposes the existing RA adapter/admin
routes and uses the same database credentials. The settings class still contains
RA configuration. Do not deploy this as a standalone Portal or claim it is
read-only at the database privilege level.

The previously agreed customer-approval gate remains: eventual separate
Collector (admin airgap) and Portal (transport airgap), independent local
persistence, one-way signed Snapshot Exchange via the approved shared location,
no Portal-to-Collector traffic, and authorization before broader user exposure.
Snapshot contracts, signing/trust policy, roles, settings and physical service
separation are later work. Existing project/package/Compose identity remains RADP;
RA Certificate Observatory remains a provisional product name only.
