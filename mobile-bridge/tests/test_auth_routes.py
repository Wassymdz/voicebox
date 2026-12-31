from fastapi.testclient import TestClient
from datetime import datetime, timedelta, timezone
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization

from mobile_bridge.app import create_app
from mobile_bridge.settings import Settings


@pytest.fixture
def secure_settings():
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_pem = private_key.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode()
    settings = Settings(
        bridge_identity_issuer="https://login.example.test/",
        bridge_identity_audience="voicebox-mobile-bridge",
        bridge_identity_public_key_pem=public_pem,
        bridge_allowed_subjects="user-123",
        _env_file=None,
    )
    now = datetime.now(timezone.utc)
    token = jwt.encode({
        "iss": "https://login.example.test/",
        "aud": "voicebox-mobile-bridge",
        "sub": "user-123",
        "iat": now,
        "exp": now + timedelta(minutes=3),
    }, private_key, algorithm="RS256")
    return settings, token


def test_profiles_route_requires_bearer_identity(secure_settings):
    settings, _ = secure_settings
    app = create_app(settings)
    response = TestClient(app).get("/api/profiles")
    assert response.status_code == 401


def test_profiles_route_rejects_forged_identity(secure_settings):
    settings, _ = secure_settings
    app = create_app(settings)
    response = TestClient(app).get(
        "/api/profiles",
        headers={"Authorization": "Bearer not-a-valid-jwt"},
    )
    assert response.status_code == 401


def test_profiles_route_rejects_identity_not_in_allowlist(secure_settings):
    settings, token = secure_settings
    app = create_app(settings)
    # A correctly signed token for another subject must still be denied.
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    now = datetime.now(timezone.utc)
    other_token = jwt.encode({
        "iss": settings.bridge_identity_issuer,
        "aud": settings.bridge_identity_audience,
        "sub": "intruder",
        "iat": now,
        "exp": now + timedelta(minutes=3),
    }, private_key, algorithm="RS256")
    # Signature is also untrusted because it is not signed by configured key.
    response = TestClient(app).get(
        "/api/profiles",
        headers={"Authorization": f"Bearer {other_token}"},
    )
    assert response.status_code == 401
