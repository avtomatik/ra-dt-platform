# Production stabilization candidate — 2026-12-12

Based on the supplied RADP 0.6.0 source snapshot. Package and deployment
identities, dependencies, lock file, database schema and the complete
`CertificateInventoryRow` model are unchanged. This is not a deployed release.

## Corrections

- Every `CertificateStatus` member owns its Russian display label. All 13
  machine-readable values and normalization remain unchanged. New labels are
  proposed translations for review by the report owner.
- `certificate_template` in preview and XLSX is the native inner Microsoft V2
  template OID (`template_id.dotted_string`), or null. V1-only names remain
  metadata; classification stays unchanged. The previous report-name lookup
  and cache are removed from this canonical field. Registry and V1 decoding
  remain available. Known old JSONB representations and stored DER fallback
  are supported without database mutation. New V2 `Extension.value` is the
  dotted identifier; original DER still retains the version information.
- Native cryptography OID constants replace duplicated standard literals;
  compatibility aliases and proprietary identifiers remain. No OID values change.
- Compose mounts CryptoPro state at `/var/opt/cprocsp` in the container.
  The customer reports this is already correct in production. Curl exit 58
  now identifies the effective runtime user/UID/GID on Linux and gives local
  certificate-store guidance. Raw subprocess streams and full argument logging
  are removed to avoid leaking certificate data or credential headers.
  Existing certificate selection, TLS flags and invocation are unchanged.

## CryptoPro acceptance (on the actual Astra host)

The local client certificate error is not proven fixed by a source edit.
Use the same effective identity as the long-running service, not a default
root exec shell. From the configured source deployment directory:

```sh
./ops/scripts/compose.sh exec -T platform sh -ec '
    home=$(getent passwd "$DEPLOY_CONTAINER_USER" | cut -d: -f6)
    exec gosu "$DEPLOY_CONTAINER_USER" env HOME="$home" \
        USER="$DEPLOY_CONTAINER_USER" LOGNAME="$DEPLOY_CONTAINER_USER" \
        /app/.venv/bin/python -m radp doctor
'
```

Compare manual curl under the same container user, HOME, configured certificate
selector and URL. Confirm the certificate is linked to an accessible private
key, the mounted CryptoPro configuration/state are correct, and the container
was recreated after any thumbprint configuration change. Do not share actual
thumbprints, certificate dumps, credentials or raw RA response bodies. Do not
change privileges or key-store ownership indiscriminately. Existing `-k`
behavior is unchanged; it is not a remedy for exit 58.

## Deployment

Review the candidate against live Git HEAD. Preserve the running image ID/tag,
current environment/Compose configuration, database backup and volume identity.
Validate `uv run --locked pytest` on the configured developer runtime. Rebuild
the application image on the authorized builder, using the existing offline
preparation workflow and an explicitly identified candidate image. If using a
partial bundle, Docker/Compose and required host tools must already be installed.
For an existing deployment, transfer/load the verified image through the approved
process and update the existing deployment in place, not a fresh unrelated
Compose project. With the existing deployment's wrapper and configuration,
validate Compose and recreate only platform using `up -d --no-deps --no-build
--force-recreate platform`. Do not delete volumes, reinstall PostgreSQL, or
resynchronize the inventory for these changes. Preserve and restore the previous
image reference/configuration to roll back, recreating the platform service.

Confirm health/readiness and run doctor as the runtime identity. Check `ALL`
and `VALID` XLSX exports plus representative V2/V1/historical certificates.
Confirm scheduler remains operational. Real RA/SSL and real data validation
are required before sign-off.

## Local verification

- Original source: 118 Python tests passed.
- Candidate: 147 Python tests passed, including actual FastAPI ALL export with
  KEY_EXPIRED, all status labels, synthetic DER, historical values, V1/V2
  semantics, mocked curl error/success and Compose mount checks.
- Offline fixture suite passed (syntax, archive manifest, full/partial fixture
  packages, encrypted environments and isolated APT resolution).
- All previous OID enum values verified equal; inventory models.py byte-for-byte
  unchanged from original ZIP.
- Local runtime Python 3.13.5, cryptography 46.0.4, FastAPI 0.128.2;
  not the project's locked Python 3.14 deployment stack. Docker, CryptoPro,
  live PostgreSQL, actual Astra and ShellCheck unavailable; no production
  deployment or real-certificate differential comparison performed.
