# RADP application-only upgrades

For an existing, approved production RADP deployment on Astra Linux SE 1.7.8
with Docker 25 and standalone Compose 1.29.2. Not a fresh install. This procedure
never invokes APT, initializes PostgreSQL, changes Compose files, or deletes a
volume. The administrator must verify trusted bundle provenance before execution.

## Builder

From repository root, for the existing 8000-port production installation:

```bash
sudo ./offline/upgrade/prepare.sh 8000
```

Omit the argument for the repository's intentional 9000 default. The script
builds linux/amd64 with a restricted build context and exports only `radp:offline`.
It includes image identity, port, SHA-256 manifest, installer, OID seed and
read-only GID diagnostic. Transfer the printed release directory via the approved
airgap procedure. Base-image tags may move because the existing `--pull` policy
is retained. The application image itself is identified by immutable image ID.

## Production

Before replacing an image, retain a verified appropriate DB backup, suspend
Ofelia (`docker stop radp-scheduler` if running), ensure any previously launched
sync and manually initiated sync have completed, and restrict concurrent admin
operations. The installer checks scheduler stopped but cannot independently
prove all writers quiescent. Do not run concurrent upgrades.

From the transferred release directory:

```bash
sha256sum -c SHA256SUMS
sudo ./install.sh /opt/radp-0.6.0/radp-offline-full
```

Use the actual existing deployment path. No manual exports or new `.env` files.
The installer uses the target's trusted `deployment-env.sh` helper, validates
Compose, verifies the running service/project/directory/port, checks the
existing tag and service configuration hash, records a rollback tag, loads and
verifies the new image, then recreates **platform only**, with no dependencies
or build. It waits up to five minutes for container health. Ofelia remains
stopped regardless of success or failure. Archive checksum verification is not
an authenticity signature; use the approved transfer/trust procedure.

If the installer fails before loading, production is unchanged except a possible
rollback tag/record. If it fails after loading, the tag may point to the candidate
and the platform may have been recreated. Use the recorded rollback tag; never
rerun blindly. No automatic rollback is performed because health does not prove
functional compatibility and failures may occur midway through recreation.

## Manual rollback (application only)

Use the exact rollback tag printed by the installer/record. With Ofelia stopped:

```bash
(
    set -euo pipefail
    cd /opt/radp-0.6.0/radp-offline-full
    source ./deployment-env.sh
    radp_config_activate "$PWD"
    test "$COMPOSE_PROJECT_NAME" = radp
    read -r -p 'Exact rollback image tag: ' ROLLBACK_TAG
    [[ "$ROLLBACK_TAG" == radp:rollback-* ]]
    docker image tag "$ROLLBACK_TAG" radp:offline
    docker-compose "${RADP_COMPOSE_FILES[@]}" up -d --no-deps --no-build --force-recreate platform
    docker inspect --format '{{.Image}}' radp-platform
)
```

Inspect container health and compare the image ID to the record. Application
rollback does not restore DB changes made after the backup or a later reset.

## GID investigation before a database reset

Use the existing (even pre-upgrade) image and the transferred diagnostic. It
reads records only and prints decimal/presence/equality flags, never attribute
values. Substitute the actual suspect certificate UUIDs after confirming they
are the production IDs. Run in a shell with Docker access:

```bash
docker exec -i radp-platform sh -ec 'exec gosu "$DEPLOY_CONTAINER_USER" /app/.venv/bin/python - "$@"' sh \
    9e84de81-717b-4d6c-9b15-b36b0093b750 \
    a0029a30-053a-4e16-97f5-b3a30070d26e < audit-gid.py
```

- DER decimal and equal to RA, persisted subject differs: investigate historical
  extraction/persistence; reconstruction should eliminate historical payloads
  if fresh ingestion extracts correctly.
- DER differs from RA and equals persisted subject: investigate the upstream
  signed certificate/RA representation; rebuilding alone does not fix that.
- Missing records/undecodable DER: evidence is incomplete.

## Acceptance and inventory reconstruction

Use the existing inventory first to verify GID preview, complete XLSX export,
exact GID filtering, and template OID output. Review discrepancy warnings. For
RA connectivity, use `radp doctor` under the actual runtime identity, not root:

```bash
docker exec radp-platform sh -ec '
    HOME="$(getent passwd "$DEPLOY_CONTAINER_USER" | cut -d: -f6)"
    export HOME
    exec gosu "$DEPLOY_CONTAINER_USER" /app/.venv/bin/python -m radp doctor
'
```

The image includes a revised OID seed, but `/app/data` is bind-mounted on this
production deployment. The payload includes a separate `oid_registry.json`.
Review the target's existing `data/seed/oid_registry.json` and any DB-curated OID
entries; preserve/export them and merge only approved changes. Do not blindly
replace curated labels. Install the reviewed seed before any fresh bootstrap.
`radp oid sync` is missing-only and will not replace existing incorrect labels.

Reconstruction is a separate, explicitly approved operation. Preserve the
verified DB dump, the existing volume until a replacement is accepted, and any
irreplaceable registry or operational records. Establish the exact reset and
bootstrap procedure based on the live inventory and storage. Do not run
`docker-compose down -v`, `docker volume rm`, or `bootstrap --reset` as part of
an application upgrade. A full RA sync must succeed, and inventory counts,
GID/report/template behavior must be accepted before retiring the old volume
or starting Ofelia again. A fresh volume is not necessary for testing the new
projection against the current inventory.

After acceptance (and only then): `docker start radp-scheduler`.
