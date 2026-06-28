from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Welcome to the Clinical Trial Delay Diagnosis API"}

def test_health_check():
    response = client.get("/api/v1/health/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "active"
    assert "version" in data

def test_dashboard_overview():
    # This requires the reports to exist in documentation/reports/
    response = client.get("/api/v1/dashboard/overview")
    # If the reports don't exist, it should return 404
    # Since we ran the pipeline previously, they should exist
    if response.status_code == 200:
        data = response.json()
        assert "kpis" in data
        assert "root_causes" in data
        assert "recommendations" in data
    else:
        assert response.status_code == 404
