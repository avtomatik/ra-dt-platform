from pathlib import Path

import yaml


def test_app_settings_containers_inherit_readonly_folder_mount():
    root = Path(__file__).resolve().parents[1]
    services = yaml.safe_load((root / "docker-compose.yml").read_text())[
        "services"
    ]
    for service in ("db-init", "platform"):
        assert "./config:/app/config:ro" in services[service]["volumes"]
