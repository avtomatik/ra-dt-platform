#!/usr/bin/env bash
# Build only the RADP application; never build or pull the infrastructure stack.
set -euo pipefail
umask 077
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)"
PORT="${1:-9000}"
[[ $# -le 1 && "$PORT" =~ ^[1-9][0-9]{0,4}$ ]] && (( PORT <= 65535 )) || {
    echo 'Usage: prepare.sh [container-port (default 9000)]' >&2; exit 1;
}
OUTPUT="$ROOT/release/radp-upgrade-$(date -u +%Y%m%d-%H%M%S)-$PORT"
CONTEXT="$(mktemp -d /tmp/radp-upgrade-build.XXXXXX)"
trap 'rm -rf -- "$CONTEXT"' EXIT
mkdir -p "$ROOT/release" "$CONTEXT/data"
mkdir "$OUTPUT"
# Explicit allowlist of inputs consumed by the Dockerfile, no deployment env.
cp -a "$ROOT"/{pyproject.toml,uv.lock,README.md,.dockerignore,docker,radp,html} "$CONTEXT/"
cp -a "$ROOT/data/seed" "$CONTEXT/data/"
docker build --pull --platform linux/amd64 \
    --build-arg "RADP_RUNTIME_PORT=$PORT" -t radp:offline \
    -f "$CONTEXT/docker/Dockerfile" "$CONTEXT"
[[ "$(docker image inspect --format '{{.Os}}/{{.Architecture}}' radp:offline)" == linux/amd64 ]]
docker image save --output "$OUTPUT/radp-offline.tar" radp:offline
docker image inspect --format '{{.Id}}' radp:offline > "$OUTPUT/image-id.txt"
printf '%s\n' "$PORT" > "$OUTPUT/container-port.txt"
cp "$ROOT/offline/upgrade/install.sh" "$OUTPUT/install.sh"
cp "$ROOT/ops/scripts/audit-gid.py" "$OUTPUT/audit-gid.py"
# Seed is delivered for reviewed, separate bootstrap/reset; never auto-applied.
cp "$ROOT/data/seed/oid_registry.json" "$OUTPUT/oid_registry.json"
(cd "$OUTPUT" && sha256sum radp-offline.tar image-id.txt container-port.txt install.sh oid_registry.json audit-gid.py > SHA256SUMS && sha256sum -c SHA256SUMS)
printf 'Prepared application-only upgrade: %s\n' "$OUTPUT"
