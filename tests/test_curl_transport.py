import asyncio
from types import SimpleNamespace

from pydantic import SecretStr

from radp.infrastructure.transport.curl import CurlTransport


def test_successful_curl_response_is_still_parsed(monkeypatch):
    settings = SimpleNamespace(
        remote_ra=SimpleNamespace(
            base_url="https://ra.example.test/", root="/api/ra"
        ),
        transport=SimpleNamespace(
            curl_path="curl", cert_thumbprint=SecretStr("test")
        ),
    )

    class Process:
        returncode = 0

        async def communicate(self):
            return (
                b'HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n\r\n{"items":[]}\nHTTP_STATUS:200',  # NOQA: E501
                b"",
            )

    async def spawn(*args, **kwargs):
        return Process()

    monkeypatch.setattr(asyncio, "create_subprocess_exec", spawn)
    response = asyncio.run(CurlTransport(settings).get("/certificates"))
    assert response.status_code == 200
    assert response.json_data == {"items": []}
