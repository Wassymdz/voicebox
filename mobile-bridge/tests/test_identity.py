from datetime import datetime, timedelta, timezone
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from pydantic import ValidationError
from mobile_bridge.identity import IdentityVerificationError, verify_identity_token
from mobile_bridge.settings import Settings


@pytest.fixture
def identity_settings():
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_pem = private_key.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode()
    return private_key, Settings(
        bridge_identity_issuer="https://login.example.test/",
        bridge_identity_audience="voicebox-mobile-bridge",
        bridge_identity_public_key_pem=public_pem,
        bridge_allowed_subjects="user-123",
        _env_file=None,
    )


def make_token(private_key, **overrides):
    now = datetime.now(timezone.utc)
    claims = {"iss": "https://login.example.test/",
              "aud": "voicebox-mobile-bridge", "sub": "user-123",
              "iat": now, "exp": now + timedelta(minutes=3)}
    claims.update(overrides)
    return jwt.encode(claims, private_key, algorithm="RS256")


def test_accepts_valid_signed_identity(identity_settings):
    private_key, settings = identity_settings
    assert verify_identity_token(make_token(private_key), settings).subject == "user-123"


@pytest.mark.parametrize("claims", [
    {"aud": "another-service"},
    {"iss": "https://attacker.example/"},
])
def test_rejects_wrong_audience_or_issuer(identity_settings, claims):
    private_key, settings = identity_settings
    with pytest.raises(IdentityVerificationError):
        verify_identity_token(make_token(private_key, **claims), settings)


def test_rejects_expired_token(identity_settings):
    private_key, settings = identity_settings
    now = datetime.now(timezone.utc)
    token = make_token(private_key, iat=now - timedelta(minutes=10),
                       exp=now - timedelta(seconds=1))
    with pytest.raises(IdentityVerificationError):
        verify_identity_token(token, settings)


def test_rejects_unconfigured_identity():
    with pytest.raises(IdentityVerificationError):
        verify_identity_token("anything", Settings(_env_file=None))


def test_production_requires_identity_configuration():
    with pytest.raises(ValidationError):
        Settings(bridge_env="production", _env_file=None)

def test_rejects_subject_outside_allowlist(identity_settings):
    private_key, settings = identity_settings
    token = make_token(private_key, sub="someone-else")
    with pytest.raises(IdentityVerificationError):
        verify_identity_token(token, settings)
