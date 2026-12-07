# RADP operational entrypoints

All commands below are run from the **repository root**; they also resolve
correctly when called by an absolute path from another working directory.

## Configure a new source checkout

```bash
cp .env.example .env
cp .env.compose.example .env.compose                # test / emulator
# OR instead: cp .env.compose.production.example .env.compose  # customer production
cp config/certificate-folders.toml.example config/certificate-folders.toml
```

Edit `.env` for `RADP_REMOTE_RA__BASE_URL`, database credentials and CryptoPro
transport; edit `.env.compose` for the *Compose-only* image tags, UID/GID and
deployment mode. Do not concatenate the two files. Keep certificate folders
exclusively in `config/certificate-folders.toml`.

For production, `DEPLOY_ENVIRONMENT=production` selects
`docker-compose.production.yml`. Configure only `DEPLOY_RA_HOST_IP` there: the
mapping's hostname is derived from the authority in
`RADP_REMOTE_RA__BASE_URL` in `.env`, preventing mismatches. Local/test mode
has no static RA hostname mapping. Always use the wrapper rather than plain
`docker-compose` so both configuration files and both Compose files are used.

## Operations

```bash
./ops/scripts/compose.sh config -q
./ops/scripts/compose.sh ps
./ops/scripts/status.sh --logs
./ops/scripts/showcase.sh --no-open
./ops/scripts/showcase.sh --sync --no-open
./ops/scripts/rebuild-service.sh platform
./ops/scripts/rebuild-stack.sh
./ops/scripts/deploy.sh           # image already provisioned; no online pull
```

Set `RADP_PROJECT_DIR` if deployment files are in a different directory.
`RADP_APP_URL` (default `http://127.0.0.1:9000`) controls showcase URLs, while
`RADP_HEALTH_URL` (default `$RADP_APP_URL/health/ready`) controls readiness
checks. The scripts parse `.env` and `.env.compose` as **data**, not shell code.

`update-cert-thumbprint.sh` updates the local `.env`, so back it up first and
run it only when a certificate rotation is actually required. The rebuild
commands change running containers but do not delete PostgreSQL volumes.

## Health behavior

- `/health/live` — process is responsive, **without** RA/PostgreSQL traffic
- `/health/ready` — PostgreSQL `SELECT 1`; RA availability is deliberately not
  part of readiness
- `/health` — retained diagnostic route for the existing API clients
- Docker Engine 25+ image check: 10 seconds during startup, then 30 minutes at
  rest. Successful health requests are omitted from access logs, errors remain.
- If Compose cannot start its dependency graph within 300 seconds, the offline
  installer terminates its wait and prints health/container logs.

See `docs/architecture/kubernetes-migration.md` for Kubernetes and Astra
portability decisions, and `offline/README.md` for offline bundle installation.
