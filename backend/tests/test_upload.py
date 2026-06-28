import pytest
import io
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_upload_missing_files():
    # Only sending one file instead of three
    files = {
        "trial_summary": ("trial.csv", io.BytesIO(b"dummy,data"), "text/csv")
    }
    response = client.post("/api/v1/data/upload", files=files)
    assert response.status_code == 422 # FastAPI validation error for missing required fields

def test_upload_invalid_mime_type():
    # Sending invalid MIME type
    files = {
        "trial_summary": ("trial.csv", io.BytesIO(b"dummy,data"), "text/plain"),
        "site_performance": ("site.csv", io.BytesIO(b"dummy,data"), "text/csv"),
        "patient_data": ("patient.csv", io.BytesIO(b"dummy,data"), "text/csv")
    }
    response = client.post("/api/v1/data/upload", files=files)
    assert response.status_code == 400
    assert "Invalid MIME type" in response.json()["detail"]

def test_upload_invalid_extension():
    # Sending wrong extension
    files = {
        "trial_summary": ("trial.txt", io.BytesIO(b"dummy,data"), "text/csv"),
        "site_performance": ("site.csv", io.BytesIO(b"dummy,data"), "text/csv"),
        "patient_data": ("patient.csv", io.BytesIO(b"dummy,data"), "text/csv")
    }
    response = client.post("/api/v1/data/upload", files=files)
    assert response.status_code == 400
    assert "must be a CSV" in response.json()["detail"]

def test_upload_file_too_large():
    # Sending file > 10MB
    large_content = b"a" * (11 * 1024 * 1024)
    files = {
        "trial_summary": ("trial.csv", io.BytesIO(large_content), "text/csv"),
        "site_performance": ("site.csv", io.BytesIO(b"dummy,data"), "text/csv"),
        "patient_data": ("patient.csv", io.BytesIO(b"dummy,data"), "text/csv")
    }
    response = client.post("/api/v1/data/upload", files=files)
    assert response.status_code == 413
    assert "exceeds the 10MB limit" in response.json()["detail"]
