from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def test_compose_uses_image_startup_health_not_an_overriding_slow_probe():
    services = yaml.safe_load((ROOT / "docker-compose.yml").read_text())[
        "services"
    ]
    assert (
        services["scheduler"]["depends_on"]["platform"]["condition"]
        == "service_healthy"
    )
    assert "healthcheck" not in services["platform"]


def test_offline_installer_bounds_compose_startup_and_exposes_health_diagnostics():  # NOQA: E501
    source = (ROOT / "offline/lib/install-common.sh").read_text()
    assert "timeout --signal=TERM --kill-after=10s 300s" in source
    assert "docker inspect radp-platform" in source
    assert "docker logs --tail=80 radp-scheduler" in source
