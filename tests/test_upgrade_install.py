"""
Offline upgrade command sequencing with disposable Docker/Compose doubles.
"""

import hashlib
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures" / "offline_upgrade"
OLD = "sha256:" + "a" * 64
NEW = "sha256:" + "b" * 64


@pytest.fixture
def setup(tmp_path):
    deployment = tmp_path / "production"
    deployment.mkdir()
    for name in ("docker-compose.yml", "docker-compose.production.yml"):
        (deployment / name).write_text("services: {}\n")
    shutil.copy(ROOT / "ops/lib/deployment-env.sh", deployment)
    (deployment / ".env").write_text(
        "RADP_REMOTE_RA__BASE_URL=http://ra.example.test\n"
    )
    (deployment / ".env.compose").write_text(
        "COMPOSE_PROJECT_NAME=radp\nDEPLOY_ENVIRONMENT=production\n"
        "DEPLOY_RA_HOST_IP=192.0.2.1\nDEPLOY_RADP_IMAGE=radp:offline\n"
        "DEPLOY_POSTGRES_IMAGE=postgres:17\n"
        "DEPLOY_OFELIA_IMAGE=mcuadros/ofelia:latest\n"
    )
    bundle = tmp_path / "bundle"
    bundle.mkdir()
    shutil.copy(ROOT / "offline/upgrade/install.sh", bundle)
    (bundle / "radp-offline.tar").write_text("mock image")
    (bundle / "image-id.txt").write_text(NEW + "\n")
    (bundle / "container-port.txt").write_text("8000\n")
    files = sorted(bundle.iterdir())
    (bundle / "SHA256SUMS").write_text(
        "".join(
            f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.name}\n"
            for f in files
        )
    )
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name in ("docker", "docker-compose"):
        target = bin_dir / name
        shutil.copyfile(FIXTURES_DIR / name, target)
        target.chmod(0o755)
    state = tmp_path / "state"
    state.mkdir()
    calls = tmp_path / "calls"
    env = dict(
        os.environ,
        PATH=f"{bin_dir}:{os.environ['PATH']}",
        STATE=str(state),
        CALLS=str(calls),
        OLD=OLD,
        NEW=NEW,
        DEPLOYMENT=str(deployment),
    )
    return bundle, deployment, env, state, calls


def run(setup, **overrides):
    bundle, deployment, env, _, _ = setup
    return subprocess.run(
        ["bash", str(bundle / "install.sh"), str(deployment)],
        env=dict(env, **overrides),
        capture_output=True,
        text=True,
        timeout=15,
    )


def test_upgrade_replaces_only_platform_and_records_rollback(setup):
    result = run(setup)
    assert result.returncode == 0, (result.stdout, result.stderr)
    bundle, _, _, state, calls = setup
    assert (state / "loaded").exists() and (state / "recreated").exists()
    text = calls.read_text()
    assert text.index("docker image tag") < text.index("docker load")
    assert "up -d --no-deps --no-build --force-recreate platform" in text
    assert "docker stop" not in text and "docker volume" not in text
    assert "result=healthy" in next(bundle.glob("upgrade-*.txt")).read_text()


@pytest.mark.parametrize(
    "overrides",
    [{"SCHEDULER": "true"}, {"PORT": "9000/tcp"}, {"HASH": "mismatch"}],
)
def test_failed_preflight_does_not_load_or_recreate(setup, overrides):
    result = run(setup, **overrides)
    assert result.returncode != 0
    _, _, _, state, calls = setup
    assert (
        not (state / "loaded").exists() and not (state / "recreated").exists()
    )
    assert "docker image tag" not in calls.read_text()
