# RADP: health probes and prospective Kubernetes deployment

**Status (2026-12-03):** Compose is the supported target, Kubernetes is an
architecture/operability design target. `kubernetes-probes.example.yaml` is a
**non-deployable illustrative Deployment fragment**. There is no Kubernetes
installer, PostgreSQL Helm chart, or Astra cluster installation in this release.

## Why three different probes?

- **Liveness** (`GET /health/live`) checks the running Python HTTP server. It
  avoids database or remote RA calls. This prevents DB outages from causing
  repeated application restarts.
- **Readiness** (`GET /health/ready`) checks the local PostgreSQL connection via
  `Database.ping()` (`SELECT 1`) and returns **503** when unavailable. It never
  calls the remote RA: an offline RA is expected for a cached inventory.
- **Startup** in Kubernetes uses `/health/live` until the application process
  becomes responsive, then readiness can independently wait for PostgreSQL.
  This is a startupProbe configuration, not a third API endpoint.

Docker Compose cannot express Kubernetes's independent startup/liveness/
readiness semantics. Its **single** `HEALTHCHECK` uses `/health/ready`: every
10 seconds during startup (`--start-interval`, Docker Engine 25+), then every
30 minutes (`--interval=30m`) in steady state. The scheduler waits on
`service_healthy`. Successful `GET /health*` access records are filtered,
while failures and ordinary API accesses remain visible. In Kubernetes, probe
frequency is configured by the orchestrator independently of Dockerfile
`HEALTHCHECK`, and can be more frequent because log noise is suppressed.

## Portability to Astra Linux SE 1.7.8 and 1.8+

The **application endpoints** work in Linux containers independent of Astra
release, so they are a portable first step. They do not prove that the *cluster*
is compatible. Kubernetes nodes require a correctly configured compatible
CRI runtime (typically containerd), kubelet/kubeadm/kubectl packages, CNI,
networking, storage and security policies. Validate pinned versions against
Astra's repository/security modes for the exact release and its patches.

Astra documentation identifies 1.7 and 1.8 as viable node OS families for
selected Kubernetes-based deployments. This is not a guarantee of official
support for every Kubernetes version or for RADP on every Astra update level.
See https://am-docs.astra.ru/latest/about/requirements.html and
https://kubernetes.io/docs/setup/production-environment/container-runtimes/ .

**Important:** RADP's current full airgap bundle specifically installs
Docker/legacy Compose packages from Astra SE **1.7.8** frozen repositories.
Its installer actively checks the OS version. It must not be reused to install
Kubernetes or directly deployed to Astra 1.8; these require their own tested
artifact/profile.

## Migration plan (do not implement as part of the customer release)

1. Container/pod health API and filtered access logs (**implemented**).
2. Pin internal image digests, formalize secrets and configuration contracts,
   use explicit readiness and startup acceptance tests (**partly implemented**).
3. Replace Docker bind mounts with appropriate PVCs, ConfigMaps for
   certificate-folder TOML, and Kubernetes Secrets for application credentials.
4. Review CryptoPro installation/licensing, host integration and security
   constraints before selecting a Kubernetes node placement strategy.
5. Migrate PostgreSQL to a managed, backed-up database or a properly operated
   StatefulSet with persistent storage; include recovery drills.
6. Replace Ofelia's Docker-socket scheduling with a Kubernetes CronJob running
   `python -m radp sync run`, with concurrencyPolicy `Forbid`, appropriate
   retry rules, and a named service account. Prevent duplicate daily syncs.
7. Introduce ClusterIP networking, network policies and an air-gapped internal
   registry; establish internal RA DNS/host alias using the cluster's DNS or
   a documented Pod `hostAliases` exception.
8. Create a separate Astra 1.7.8 and 1.8+ cluster compatibility matrix and
   offline Kubernetes deployment acceptance suite. Run it in an isolated VM
   environment before claiming production support.

## Should RADP be ported to Java?

Not for this deployment problem. Offline container images, Postgres, CryptoPro,
network configuration, health checks and schedulers would still need to be
configured and supported. A Java rewrite would introduce substantial domain
and transport reimplementation risk without resolving those concerns. Focus
on deployment packaging and operational contracts first.
