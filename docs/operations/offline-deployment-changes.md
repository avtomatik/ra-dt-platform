# Offline RADP delivery — cumulative changes

## Files at source checkout root

1. `.env` — RADP runtime settings (RA URL, transport, database credentials).
2. `.env.compose` — Compose images, container identity and `DEPLOY_ENVIRONMENT`.
   Production additionally needs `DEPLOY_RA_HOST_IP`.
3. `config/certificate-folders.toml` — **the only certificate-folder list**.
4. `docker-compose.yml` and a production-only
   `docker-compose.production.yml` overlay; the hostname alias comes directly
   from the RA URL in `.env`.

The source ZIP has only `.env.example`, `.env.compose.example`, and
`.env.compose.production.example`; local secret-bearing files are excluded.
The included TOML (if present) is a source snapshot and may need editing to
match every production certificate folder; the current sample is `Ra`.

## Prepare a bundle on the connected Astra builder

```bash
cp .env.example .env
cp .env.compose.production.example .env.compose  # for the customer
# set DEPLOY_RA_HOST_IP to the real RA IPv4 address
# set RADP_REMOTE_RA__BASE_URL in .env to the matching host
# update config/certificate-folders.toml with all required folders
./ops/scripts/compose.sh config -q
sudo ./offline/full/prepare.sh
sudo ./offline/full/package.sh
```

`prepare.sh` checks Compose **before** downloading the frozen APT package set.
`DEPLOY_RADP_IMAGE=radp:offline` is supplied in both Compose examples.
The full builder exports and verifies `images.tar`; the verifier and its tests
use Python **3.7-compatible** type syntax for Astra Linux SE 1.7.8.

The exported bundle includes both Compose files, the RA folder TOML, and both
`.env` and `.env.compose` encrypted separately (the plaintext files are not
bundled). An internal SHA-256 manifest covers the bundle. `install.sh`
verifies the package, restores both configuration files with mode 0600, loads
images (rather than building), configures Compose for the intended environment,
and initializes PostgreSQL. The partial bundle uses the same runtime rules but
requires Docker/Compose to be provisioned on the host beforehand.

The default host PostgreSQL port is loopback-only `127.0.0.1:15432`. The
application health port is 9000. The installed `/app/config` is mounted read-
only, so folder changes are independent of PostgreSQL restoration.

**Database dumps are NOT automatically imported.** To restore prior inventory,
perform a separately documented, compatible PostgreSQL restore with scheduled
sync paused. A fresh database can be re-synchronized from all TOML folders,
but duplicate certificate IDs across folders are currently deduplicated.

## Target acceptance checks

```bash
sudo ./install.sh
sudo docker ps -a
sudo docker inspect radp-platform --format '{{if .State.Health}}{{.State.Health.Status}}{{else}}no healthcheck{{end}}'
sudo docker exec radp-platform cat /app/config/certificate-folders.toml
sudo docker exec radp-platform curl -fsS http://127.0.0.1:9000/health/live
sudo docker exec radp-platform curl -fsS http://127.0.0.1:9000/health/ready
sudo docker logs --tail 80 radp-scheduler
```

The installer caps Compose startup at 300 seconds and reports health and
container logs if the dependency wait does not complete. Actual Astra 1.7.8
and air-gap tests remain mandatory before customer sign-off. The existing
bundle is not automatically suitable for Astra 1.8+ or Kubernetes.
