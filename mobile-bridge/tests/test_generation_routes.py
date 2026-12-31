from datetime import datetime, timedelta, timezone
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from fastapi import FastAPI
from fastapi.testclient import TestClient

from mobile_bridge.routes.generations import build_generations_router
from mobile_bridge.settings import Settings
from mobile_bridge.storage.ownership import OwnershipStore


def make_test_auth():
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_pem = private_key.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode()
    settings = Settings(
        bridge_identity_issuer="https://login.example.test/",
        bridge_identity_audience="voicebox-mobile-bridge",
        bridge_identity_public_key_pem=public_pem,
        bridge_allowed_subjects="subject-a",
        _env_file=None,
    )
    now = datetime.now(timezone.utc)
    token = jwt.encode({
        "iss": settings.bridge_identity_issuer,
        "aud": settings.bridge_identity_audience,
        "sub": "subject-a",
        "iat": now,
        "exp": now + timedelta(minutes=3),
    }, private_key, algorithm="RS256")
    return settings, token


def test_generation_status_and_audio_hide_other_users_jobs(tmp_path):
    settings, token = make_test_auth()
    store = OwnershipStore(str(tmp_path / "bridge.sqlite3"))
    store.add_generation("generation-owned-by-b", "subject-b", "profile-1", "fr")
    app = FastAPI()
    app.include_router(build_generations_router(settings, store))
    client = TestClient(app)
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/generations/generation-owned-by-b", headers=headers).status_code == 404
    assert client.get("/api/generations/generation-owned-by-b/audio", headers=headers).status_code == 404


def test_generation_routes_require_identity(tmp_path):
    settings, _ = make_test_auth()
    app = FastAPI()
    app.include_router(build_generations_router(settings, OwnershipStore(str(tmp_path / "bridge.sqlite3"))))
    client = TestClient(app)
    assert client.get("/api/generations/id1").status_code == 401
    assert client.get("/api/generations/id1/audio").status_code == 401

def test_authenticated_generation_is_registered_to_subject(tmp_path, monkeypatch):
    settings, token = make_test_auth()
    store = OwnershipStore(str(tmp_path / "bridge.sqlite3"))

    class FakeVoiceboxClient:
        def __init__(self, settings):
            pass

        async def list_profiles(self):
            return [{"id": "profile-fr", "language": "fr"}]

        async def create_generation(self, **kwargs):
            assert kwargs["language"] == "fr"
            return {"id": "generation-new", "status": "generating"}

    monkeypatch.setattr(
        "mobile_bridge.routes.generations.VoiceboxClient", FakeVoiceboxClient
    )
    app = FastAPI()
    app.include_router(build_generations_router(settings, store))
    response = TestClient(app).post(
        "/api/generations",
        headers={"Authorization": f"Bearer {token}"},
        json={"profile_id": "profile-fr", "language": "fr", "text": "Bonjour"},
    )
    assert response.status_code == 202
    assert response.json()["id"] == "generation-new"
    assert store.owns_generation("generation-new", "subject-a")


def test_authenticated_generation_rejects_profile_language_mismatch(tmp_path, monkeypatch):
    settings, token = make_test_auth()
    store = OwnershipStore(str(tmp_path / "bridge.sqlite3"))

    class FakeVoiceboxClient:
        def __init__(self, settings):
            pass

        async def list_profiles(self):
            return [{"id": "profile-ar", "language": "ar"}]

    monkeypatch.setattr(
        "mobile_bridge.routes.generations.VoiceboxClient", FakeVoiceboxClient
    )
    app = FastAPI()
    app.include_router(build_generations_router(settings, store))
    response = TestClient(app).post(
        "/api/generations",
        headers={"Authorization": f"Bearer {token}"},
        json={"profile_id": "profile-ar", "language": "fr", "text": "Bonjour"},
    )
    assert response.status_code == 400
    assert not store.owns_generation("generation-new", "subject-a")
