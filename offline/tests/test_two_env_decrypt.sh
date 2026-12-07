#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
OFFLINE_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
TEST_ROOT="$(mktemp -d /tmp/radp-two-env.XXXXXX)"
trap 'rm -rf -- "$TEST_ROOT"' EXIT
cp "$OFFLINE_DIR/lib/install-common.sh" "$TEST_ROOT/install-common.sh"
cp "$OFFLINE_DIR/../ops/lib/deployment-env.sh" "$TEST_ROOT/deployment-env.sh"
printf 'RADP_REMOTE_RA__BASE_URL=http://ra-server-name/api/ra/\n' > "$TEST_ROOT/.env"
printf 'DEPLOY_ENVIRONMENT=production\nDEPLOY_RA_HOST_IP=64.64.64.64\nDEPLOY_RADP_IMAGE=radp:offline\nDEPLOY_POSTGRES_IMAGE=postgres:17\nDEPLOY_OFELIA_IMAGE=mcuadros/ofelia:latest\n' > "$TEST_ROOT/.env.compose"
printf 'version: "2.4"\nservices: {}\n' > "$TEST_ROOT/docker-compose.yml"
printf 'version: "2.4"\nservices: {}\n' > "$TEST_ROOT/docker-compose.production.yml"
for file in .env .env.compose; do
    printf '%s' test-passphrase | openssl enc -aes-256-cbc -salt -pbkdf2 -iter 250000 -pass stdin \
        -in "$TEST_ROOT/$file" -out "$TEST_ROOT/$file.enc"
    sha256sum "$TEST_ROOT/$file" | awk '{print $1}' > "$TEST_ROOT/$file.sha256"
done
rm "$TEST_ROOT/.env" "$TEST_ROOT/.env.compose"
printf 'test-passphrase\n' | bash -c '
  set -Eeuo pipefail
  source "$1/install-common.sh"
  radp_install_decrypt_env
  [[ "$DEPLOY_RA_HOSTNAME" == ra-server-name ]]
  [[ ${#RADP_COMPOSE_FILES[@]} -eq 4 ]]
  [[ "$(stat -c %a "$ROOT/.env")" == 600 ]]
  [[ "$(stat -c %a "$ROOT/.env.compose")" == 600 ]]
' _ "$TEST_ROOT"
printf 'PASS: both environment files decrypted and validated with 0600 permissions\n'
