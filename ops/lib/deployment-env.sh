#!/usr/bin/env bash
# This file is sourced from ops scripts and copied into the offline installer.
# Bash 4+ required. Do not `source` .env files: treat them as untrusted data.
radp_config_error() { printf '[radp-config][ERROR] %s\n' "$*" >&2; return 1; }
radp_config_read_file() {
    local path="$1" line key value
    [[ -s "$path" && ! -L "$path" ]] || { radp_config_error "Missing, empty or symlinked configuration: $path"; return 1; }
    while IFS= read -r line || [[ -n "$line" ]]; do
        line="${line%$'\r'}"
        [[ "$line" =~ ^[[:space:]]*(#|$) ]] && continue
        [[ "$line" =~ ^([A-Za-z_][A-Za-z0-9_]*)=(.*)$ ]] || { radp_config_error "Invalid assignment in $path"; return 1; }
        key="${BASH_REMATCH[1]}"
        value="${BASH_REMATCH[2]}"
        # Strip matching outer quotes; intentionally do not evaluate shell syntax.
        if [[ "$value" == \"*\" || "$value" == \'*\' ]]; then
            value="${value:1:${#value}-2}"
        fi
        export "$key=$value"
    done < "$path"
}
radp_config_activate() {
    local root="$1" authority octet host
    local -a octets
    radp_config_read_file "$root/.env" || return 1
    radp_config_read_file "$root/.env.compose" || return 1
    [[ -n "${DEPLOY_RADP_IMAGE:-}" ]] || { radp_config_error 'Set DEPLOY_RADP_IMAGE=radp:offline in .env.compose'; return 1; }
    [[ -n "${DEPLOY_POSTGRES_IMAGE:-}" && -n "${DEPLOY_OFELIA_IMAGE:-}" ]] || { radp_config_error 'Set DEPLOY_POSTGRES_IMAGE and DEPLOY_OFELIA_IMAGE in .env.compose'; return 1; }
    COMPOSE_PROJECT_NAME="${COMPOSE_PROJECT_NAME:-radp}"
    export COMPOSE_PROJECT_NAME
    RADP_COMPOSE_FILES=(-f "$root/docker-compose.yml")
    case "${DEPLOY_ENVIRONMENT:-test}" in
      test|local|development) ;;
      production)
        [[ -f "$root/docker-compose.production.yml" ]] || { radp_config_error 'Missing production Compose overlay'; return 1; }
        [[ "${DEPLOY_RA_HOST_IP:-}" =~ ^[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}$ ]] || { radp_config_error 'DEPLOY_RA_HOST_IP must be a literal IPv4 address'; return 1; }
        IFS=. read -r -a octets <<< "$DEPLOY_RA_HOST_IP"
        for octet in "${octets[@]}"; do
            (( 10#$octet <= 255 )) || { radp_config_error 'IPv4 octet out of range'; return 1; }
        done
        [[ "${RADP_REMOTE_RA__BASE_URL:-}" =~ ^https?://([^/]+)(/|$) ]] || { radp_config_error 'Invalid RADP_REMOTE_RA__BASE_URL'; return 1; }
        authority="${BASH_REMATCH[1]}"
        host="${authority%%:*}"
        [[ "$host" =~ ^[A-Za-z0-9][A-Za-z0-9.-]*$ ]] || { radp_config_error 'Invalid remote RA hostname'; return 1; }
        DEPLOY_RA_HOSTNAME="$host"
        export DEPLOY_RA_HOSTNAME
        RADP_COMPOSE_FILES+=(-f "$root/docker-compose.production.yml")
        ;;
      *) radp_config_error 'DEPLOY_ENVIRONMENT must be test, local, development or production'; return 1 ;;
    esac
}
