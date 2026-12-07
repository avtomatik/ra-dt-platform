#!/usr/bin/env bash
set -Eeuo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
# shellcheck source=../lib/common.sh
source "$SCRIPT_DIR/../lib/common.sh"
[[ "$#" -ge 1 ]] || die 'Usage: ./ops/scripts/compose.sh COMPOSE_COMMAND [ARGS...]'
[[ -f "$PROJECT_DIR/docker-compose.yml" ]] || die 'Cannot find Compose project root'
cd "$PROJECT_DIR"
radp_config_activate "$PROJECT_DIR" || die 'Invalid deployment configuration.'
resolve_compose
compose "$@"
