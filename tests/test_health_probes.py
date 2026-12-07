"""Probe semantics must remain independent of deployment orchestrator."""

import logging
from pathlib import Path
from types import SimpleNamespace

from fastapi.testclient import TestClient

from radp.bootstrap.runtime import get_container
from radp.config.logging import QuietSuccessfulHealthAccess


def _app(monkeypatch, tmp_path):
    config = tmp_path / "folders.toml"
    config.write_text('certificate_folders = ["default"]\n')
    for key, value in {
        "RADP_TRANSPORT__MODE": "http",
        "RADP_TRANSPORT__CURL_PATH": "/usr/bin/curl",
        "RADP_TRANSPORT__CERT_THUMBPRINT": "a" * 40,
        "RADP_REMOTE_RA__BASE_URL": "http://ra.example.test/",
        "RADP_REMOTE_RA__CERTIFICATE_FOLDERS_FILE": str(config),
        "RADP_DATABASE__HOST": "localhost",
        "RADP_DATABASE__DATABASE": "radp",
        "RADP_DATABASE__USERNAME": "radp",
        "RADP_DATABASE__PASSWORD": "secret",
    }.items():
        monkeypatch.setenv(key, value)
    from radp.interfaces.api.main import create_app

    return create_app()


def test_liveness_is_independent_of_database(monkeypatch, tmp_path):
    app = _app(monkeypatch, tmp_path)
    app.dependency_overrides[get_container] = lambda: (_ for _ in ()).throw(
        RuntimeError("must not be called")
    )
    with TestClient(app) as client:
        result = client.get("/health/live")
    assert result.status_code == 200 and result.json() == {"status": "alive"}


def test_readiness_uses_database_but_not_remote_ra(monkeypatch, tmp_path):
    app = _app(monkeypatch, tmp_path)

    class FakeDatabase:
        def __init__(self):
            self.called = 0

        def ping(self):
            self.called += 1

    db = FakeDatabase()
    app.dependency_overrides[get_container] = lambda: SimpleNamespace(
        database=db
    )
    with TestClient(app) as client:
        result = client.get("/health/ready")
    assert result.status_code == 200 and result.json() == {"status": "ready"}
    assert db.called == 1


def test_readiness_reports_database_failure_as_503(monkeypatch, tmp_path):
    app = _app(monkeypatch, tmp_path)

    class BrokenDB:
        def ping(self):
            raise ConnectionError("DB unavailable")

    app.dependency_overrides[get_container] = lambda: SimpleNamespace(
        database=BrokenDB()
    )
    with TestClient(app) as client:
        result = client.get("/health/ready")
    assert result.status_code == 503
    assert result.json() == {"detail": "database unavailable"}


def _record(method, path, status):
    return logging.LogRecord(
        "uvicorn.access",
        logging.INFO,
        __file__,
        1,
        '%s - "%s %s HTTP/%s" %d',
        ("127.0.0.1", method, path, "1.1", status),
        None,
    )


def test_access_log_filter_suppresses_successful_probes_only():
    quiet = QuietSuccessfulHealthAccess()
    assert not quiet.filter(_record("GET", "/health/live", 200))
    assert not quiet.filter(_record("GET", "/health/ready?source=probe", 200))
    assert not quiet.filter(_record("GET", "/health", 200))
    assert quiet.filter(_record("GET", "/health/ready", 503))
    assert quiet.filter(_record("POST", "/admin/certificates/sync", 200))
    assert quiet.filter(_record("GET", "/export/preview", 200))
    assert quiet.filter(_record("GET", "/health/ready", 302))


def test_healthcheck_preserves_quiet_interval_and_fast_startup():
    dockerfile = (
        Path(__file__).resolve().parents[1] / "docker/Dockerfile"
    ).read_text()
    assert "--interval=30m" in dockerfile
    assert "--start-interval=10s" in dockerfile
    assert "/health/ready" in dockerfile
