from fastapi.testclient import TestClient

from mobile_bridge.app import create_app
from mobile_bridge.settings import Settings


def test_health_is_minimal_and_generation_is_disabled():
    app = create_app(Settings(_env_file=None))
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "bridge_ready",
        "generation_api": "authenticated_routes_enabled",
    }
    assert not any(route.path.startswith("/api/generations") for route in app.routes)
