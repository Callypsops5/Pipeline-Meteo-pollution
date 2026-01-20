import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))


from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_data_endpoint():
    response = client.get("/data")
    assert response.status_code == 200


def test_kpi_endpoint():
    response = client.get("/kpi")
    assert response.status_code == 200
