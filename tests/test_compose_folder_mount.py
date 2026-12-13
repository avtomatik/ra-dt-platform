from pathlib import Path

import yaml


def test_app_settings_containers_inherit_readonly_folder_mount():
    root = Path(__file__).resolve().parents[1]
    services = yaml.safe_load((root / "docker-compose.yml").read_text())[
        "services"
    ]
    for service in ("db-init", "platform"):
        assert "./config:/app/config:ro" in services[service]["volumes"]


def test_cryptopro_state_is_mounted_at_native_path():
    root = Path(__file__).resolve().parents[1]
    services = yaml.safe_load((root / "docker-compose.yml").read_text())[
        "services"
    ]
    for service in ("db-init", "platform"):
        volumes = services[service]["volumes"]
        assert "/var/opt/cprocsp:/var/opt/cprocsp" in volumes
        assert "/var/opt/cprocsp:/etc/var/cprocsp" not in volumes
