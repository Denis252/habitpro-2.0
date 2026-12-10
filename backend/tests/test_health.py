from fastapi.testclient import TestClient
from app.main import app

def test_health_endpoint():
    # Lifespan DB startup is intentionally skipped in this lightweight route test.
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"
