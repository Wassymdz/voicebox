import pytest
from pydantic import ValidationError

from mobile_bridge.settings import Settings


def test_default_upstream_is_loopback():
    settings = Settings(_env_file=None)
    assert settings.voicebox_base_url == "http://127.0.0.1:17493"


@pytest.mark.parametrize(
    "url",
    [
        "https://127.0.0.1:17493",
        "http://example.com:17493",
        "http://192.168.1.20:17493",
        "http://127.0.0.1:8000",
        "http://user:pass@127.0.0.1:17493",
        "http://127.0.0.1:17493/api",
    ],
)
def test_rejects_unsafe_upstream_urls(url):
    with pytest.raises(ValidationError):
        Settings(voicebox_base_url=url, _env_file=None)


@pytest.mark.parametrize("host", ["0.0.0.0", "192.168.1.10", "example.com"])
def test_rejects_non_loopback_bind_hosts(host):
    with pytest.raises(ValidationError):
        Settings(bridge_bind_host=host, _env_file=None)


def test_accepts_localhost():
    settings = Settings(bridge_bind_host="localhost", _env_file=None)
    assert settings.bridge_bind_host == "localhost"
