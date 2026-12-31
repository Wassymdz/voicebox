"""Fail-closed configuration for the isolated mobile bridge."""

from ipaddress import ip_address
from urllib.parse import urlsplit

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def _is_loopback_host(host: str) -> bool:
    if host.lower() == "localhost":
        return True
    try:
        return ip_address(host).is_loopback
    except ValueError:
        return False


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="",
        env_file=".env",
        extra="ignore",
        case_sensitive=False,
    )

    voicebox_base_url: str = "http://127.0.0.1:17493"
    bridge_env: str = "development"
    bridge_bind_host: str = "127.0.0.1"
    bridge_bind_port: int = Field(default=8765, ge=1024, le=65535)
    bridge_db_path: str = "data/bridge.sqlite3"

    # Static RS256 verification material supplied by the selected gateway.
    # No issuer/audience/key means identity verification is unavailable.
    bridge_identity_issuer: str | None = None
    bridge_identity_audience: str | None = None
    bridge_identity_public_key_pem: str | None = None
    bridge_allowed_subjects: str | None = None

    @field_validator("voicebox_base_url")
    @classmethod
    def validate_voicebox_base_url(cls, value: str) -> str:
        parsed = urlsplit(value)
        if parsed.scheme != "http":
            raise ValueError("Voicebox upstream must use http on loopback only")
        if not parsed.hostname or not _is_loopback_host(parsed.hostname):
            raise ValueError("Voicebox upstream host must be localhost or a loopback IP")
        if parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError("Voicebox upstream URL must not contain credentials, query or fragment")
        if parsed.path not in ("", "/"):
            raise ValueError("Voicebox upstream URL must not contain a path prefix")
        if parsed.port not in (None, 17493):
            raise ValueError("Voicebox upstream port must be 17493")
        return value.rstrip("/")

    @field_validator("bridge_bind_host")
    @classmethod
    def validate_bind_host(cls, value: str) -> str:
        if not _is_loopback_host(value):
            raise ValueError("Bridge must bind to localhost or a loopback IP")
        return value

    @model_validator(mode="after")
    def require_identity_configuration_in_production(self):
        if self.bridge_env.lower() == "production":
            if not all((
                self.bridge_identity_issuer,
                self.bridge_identity_audience,
                self.bridge_identity_public_key_pem,
                self.bridge_allowed_subjects,
            )):
                raise ValueError(
                    "Production requires identity issuer, audience, RS256 public key and allowed subjects"
                )
        return self
