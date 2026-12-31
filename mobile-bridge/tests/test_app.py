from fastapi.testclient import TestClient

from mobile_bridge.app import create_app
from mobile_bridge.settings import Settings


def test_health_is_minimal_and_generation_routes_require_auth():
    app = create_app(Settings(_env_file=None))
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "bridge_ready",
        "generation_api": "authenticated_routes_enabled",
    }
    protected = TestClient(app).get("/api/generations/not-owned")
    assert protected.status_code == 401
