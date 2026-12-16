#!/usr/bin/env bash
# Application-only upgrade on an installed Astra/Compose v1 RADP deployment.
set -euo pipefail
umask 077
[[ $# -eq 1 ]] || { echo 'Usage: install.sh EXISTING_DEPLOYMENT_DIRECTORY' >&2; exit 1; }
ARCHIVE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
ROOT="$(cd -- "$1" && pwd -P)"
fail() { printf '[radp-upgrade] ERROR: %s\n' "$*" >&2; exit 1; }
(cd "$ARCHIVE" && sha256sum -c SHA256SUMS)
EXPECTED_IMAGE="$(cat "$ARCHIVE/image-id.txt")"
PORT="$(cat "$ARCHIVE/container-port.txt")"
[[ "$EXPECTED_IMAGE" =~ ^sha256:[0-9a-f]{64}$ ]] || fail 'Invalid image identity'
[[ "$PORT" =~ ^[1-9][0-9]{0,4}$ ]] && (( PORT <= 65535 )) || fail 'Invalid container port'
cd "$ROOT"
# Same trusted helper used by the existing installation. No dotenv shell source.
source ./deployment-env.sh
radp_config_activate "$ROOT"
[[ "$COMPOSE_PROJECT_NAME" == radp && "$DEPLOY_ENVIRONMENT" == production ]] || fail 'Not the radp production deployment'
[[ "${DEPLOY_RADP_IMAGE:-}" == radp:offline ]] || fail 'Unexpected configured application image'
compose() { docker-compose "${RADP_COMPOSE_FILES[@]}" "$@"; }
compose config -q
[[ "$(docker inspect --format '{{index .Config.Labels "com.docker.compose.project"}}' radp-platform)" == radp ]] || fail 'Wrong application project'
[[ "$(docker inspect --format '{{index .Config.Labels "com.docker.compose.service"}}' radp-platform)" == platform ]] || fail 'Wrong application service'
[[ "$(docker inspect --format '{{index .Config.Labels "com.docker.compose.project.working_dir"}}' radp-platform)" == "$ROOT" ]] || fail 'Wrong deployment directory'
[[ "$(docker inspect --format '{{.State.Running}}' radp-scheduler)" == false ]] || fail 'Stop scheduler and confirm synchronization has ended before upgrading'
[[ "$(docker inspect --format '{{.State.Health.Status}}' radp-postgres)" == healthy ]] || fail 'PostgreSQL not healthy'
docker port radp-platform "${PORT}/tcp" >/dev/null || fail 'Candidate container port does not match existing published port'
OLD_IMAGE="$(docker inspect --format '{{.Image}}' radp-platform)"
[[ "$(docker image inspect --format '{{.Id}}' radp:offline)" == "$OLD_IMAGE" ]] || fail 'Current tag differs from running image; reconcile before upgrade'
OLD_HASH="$(docker inspect --format '{{index .Config.Labels "com.docker.compose.config-hash"}}' radp-platform)"
NEW_HASH="$(compose config --hash=platform | awk '$1 == "platform" {print $2}')"
[[ -n "$NEW_HASH" && "$NEW_HASH" == "$OLD_HASH" ]] || fail 'Compose configuration hash mismatch; no image loaded'
if [[ "$OLD_IMAGE" == "$EXPECTED_IMAGE" ]]; then
    [[ "$(docker inspect --format '{{.State.Health.Status}}' radp-platform)" == healthy ]] || fail 'Candidate is already installed but not healthy'
    echo 'Candidate already running and healthy; no replacement necessary.'
    exit 0
fi
ROLLBACK_TAG="radp:rollback-$(date -u +%Y%m%d-%H%M%S)-${OLD_IMAGE:7:12}"
docker image tag "$OLD_IMAGE" "$ROLLBACK_TAG"
[[ "$(docker image inspect --format '{{.Id}}' "$ROLLBACK_TAG")" == "$OLD_IMAGE" ]] || fail 'Rollback tag verification failed'
printf 'Rollback tag: %s\nPrevious image: %s\n' "$ROLLBACK_TAG" "$OLD_IMAGE"
# Persist a minimal non-secret record even when image loading/recreation fails.
RECORD="$ARCHIVE/upgrade-$(date -u +%Y%m%d-%H%M%S).txt"
printf 'previous_image=%s\nrollback_tag=%s\ncandidate_image=%s\ncontainer_port=%s\n' "$OLD_IMAGE" "$ROLLBACK_TAG" "$EXPECTED_IMAGE" "$PORT" > "$RECORD"
trap 'printf "Upgrade interrupted. Preserve scheduler stopped. Rollback tag: %s\n" "$ROLLBACK_TAG" >&2' ERR
docker load --input "$ARCHIVE/radp-offline.tar"
[[ "$(docker image inspect --format '{{.Id}}' radp:offline)" == "$EXPECTED_IMAGE" ]] || fail "Loaded image mismatch; rollback tag: $ROLLBACK_TAG"
[[ "$(docker image inspect --format '{{.Os}}/{{.Architecture}}' radp:offline)" == linux/amd64 ]] || fail "Loaded image platform mismatch; rollback tag: $ROLLBACK_TAG"
# Assert the candidate's declared runtime port, not merely the sidecar value.
docker image inspect --format '{{range .Config.Env}}{{println .}}{{end}}' radp:offline | grep -Fx "RADP_RUNTIME_PORT=$PORT" >/dev/null || fail "Loaded image port mismatch; rollback tag: $ROLLBACK_TAG"
compose up -d --no-deps --no-build --force-recreate platform
[[ "$(docker inspect --format '{{.Image}}' radp-platform)" == "$EXPECTED_IMAGE" ]] || fail "Running image mismatch; rollback tag: $ROLLBACK_TAG"
for ((attempt=0; attempt<60; attempt++)); do
    status="$(docker inspect --format '{{.State.Status}}/{{.State.Health.Status}}' radp-platform)"
    case "$status" in
        running/healthy)
            printf 'result=healthy\n' >> "$RECORD"
            printf 'Application healthy. Scheduler remains stopped. Record: %s\n' "$RECORD"
            exit 0 ;;
        exited/*|dead/*|running/unhealthy)
            fail "Candidate status $status; rollback tag: $ROLLBACK_TAG" ;;
    esac
    sleep 5
done
fail "Candidate did not become healthy; rollback tag: $ROLLBACK_TAG"
