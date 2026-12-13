"""Both deployment modes use identical RA URLs but differing host mappings."""

import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
LOADER = ROOT / "ops/lib/deployment-env.sh"


def invoke(tmp_path, mode, ip=None, url="http://ra-server-name/api/ra/"):
    (tmp_path / "docker-compose.yml").write_text(
        'version: "2.4"\nservices: {}\n'
    )
    (tmp_path / "docker-compose.production.yml").write_text(
        'version: "2.4"\nservices: {}\n'
    )
    (tmp_path / ".env").write_text("RADP_REMOTE_RA__BASE_URL=" + url + "\n")
    (tmp_path / ".env.compose").write_text(
        f"DEPLOY_ENVIRONMENT={mode}\nDEPLOY_RADP_IMAGE=radp:offline\n"
        "DEPLOY_POSTGRES_IMAGE=postgres:17\nDEPLOY_OFELIA_IMAGE=mcuadros/ofelia:latest\n"
        + (f"DEPLOY_RA_HOST_IP={ip}\n" if ip is not None else "")
    )
    return subprocess.run(
        [
            "bash",
            "-c",
            'source "$1"; radp_config_activate "$2" || exit 4; printf "%s\n%s\n" "${DEPLOY_RA_HOSTNAME:-unset}" "${RADP_COMPOSE_FILES[*]}"',  # NOQA: E501
            "_",
            str(LOADER),
            str(tmp_path),
        ],
        capture_output=True,
        text=True,
        env={**os.environ, "DEPLOY_RA_HOSTNAME": ""},
    )


def test_test_mode_never_applies_prod_mapping(tmp_path):
    result = invoke(tmp_path, "test")
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines()[0] == "unset"
    assert "docker-compose.production.yml" not in result.stdout


def test_production_hostname_matches_ra_url(tmp_path):
    result = invoke(tmp_path, "production", ip="64.64.64.64")
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines()[0] == "ra-server-name"
    assert "docker-compose.production.yml" in result.stdout
    prod = (ROOT / "docker-compose.production.yml").read_text()
    assert "${DEPLOY_RA_HOSTNAME:" in prod
    assert "${DEPLOY_RA_HOST_IP:" in prod
    assert "extra_hosts:" not in (ROOT / "docker-compose.yml").read_text()


@pytest.mark.parametrize(
    "mode,ip,url",
    [
        ("production", None, "http://ra-server-name/api/ra/"),
        ("production", "bad-ip", "http://ra-server-name/api/ra/"),
        ("production", "256.1.1.1", "http://ra-server-name/api/ra/"),
        ("production", "64.64.64.64", "broken-url"),
        ("unsupported", "64.64.64.64", "http://ra-server-name/api/ra/"),
    ],
)
def test_invalid_deployment_fails_early(tmp_path, mode, ip, url):
    result = invoke(tmp_path, mode, ip, url)
    assert result.returncode != 0
    assert "[radp-config][ERROR]" in result.stderr


def test_environment_not_executed_as_script(tmp_path):
    sentinel = tmp_path / "unexpected"
    result = invoke(tmp_path, "test", url=f"$(touch {sentinel})")
    assert result.returncode == 0
    assert not sentinel.exists()
