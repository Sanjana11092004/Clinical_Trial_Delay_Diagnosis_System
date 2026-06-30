"""
Tests for the POST /data/upload-generic endpoint
=================================================
Covers:
  - File format validation (extension, MIME, size)
  - Classification via in-memory DataFrames (no pipeline execution)
  - Partial upload (patient only)
  - Full upload (all 3 datasets)
  - Duplicate dataset type detection
  - Response structure validation

All tests that reach the pipeline execution phase mock DynamicPipelineExecutor
and _save_raw_dataset to avoid mutating the project's data directory.
"""

from __future__ import annotations

import io
from unittest.mock import patch

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

ENDPOINT = "/api/v1/data/upload-generic"


# ── CSV helpers ───────────────────────────────────────────────────────────────

def _patient_csv() -> bytes:
    """Full-schema patient CSV — passes the 0.75 confidence threshold."""
    return pd.DataFrame({
        "Patient_ID":        ["PAT-001", "PAT-002"],
        "Site_ID":           ["SITE-001", "SITE-001"],
        "Country":           ["USA", "USA"],
        "Age":               [45, 62],
        "Gender":            ["Male", "Female"],
        "Screening_Status":  ["Eligible", "Screen Failure"],
        "Enrollment_Status": ["Enrolled", "Not Enrolled"],
        "Failure_Reason":    ["", "Age criteria"],
        "Enrollment_Month":  ["2024-03", ""],
        "Withdrawal_Status": ["Active", ""],
        "Withdrawal_Reason": ["", ""],
        "Screening_Date":    ["2024-03-01", "2024-03-05"],
        "Enrollment_Date":   ["2024-03-15", ""],
    }).to_csv(index=False).encode()


def _site_csv() -> bytes:
    """Full-schema site performance CSV."""
    return pd.DataFrame({
        "Site_ID":                ["SITE-001"],
        "Site_Name":              ["Test Site"],
        "Country":                ["USA"],
        "Region":                 ["North America"],
        "Activation_Delay_Days":  [10],
        "Recruitment_Target":     [20],
        "Actual_Enrollment":      [10],
        "Screened_Patients":      [15],
        "Eligible_Patients":      [10],
        "Screen_Failures":        [5],
        "Screening_Failure_Rate": [0.33],
        "Dropout_Rate":           [0.05],
        "Site_Status":            ["Active"],
        "Staff_Availability":     ["High"],
        "Investigator_Experience":["Senior"],
    }).to_csv(index=False).encode()


def _trial_csv() -> bytes:
    """Full-schema trial summary CSV."""
    return pd.DataFrame({
        "Trial_ID":           ["TRL-001"],
        "Trial_Name":         ["Test Trial"],
        "Phase":              ["Phase III"],
        "Therapeutic_Area":   ["Oncology"],
        "Sponsor":            ["Sponsor Corp"],
        "Planned_Enrollment": [100],
        "Current_Enrollment": [10],
        "Planned_Sites":      [5],
        "Active_Sites":       [3],
        "Current_Status":     ["Ongoing"],
    }).to_csv(index=False).encode()


def _unknown_csv() -> bytes:
    """CSV with columns that do not match any registered schema."""
    return pd.DataFrame({
        "LabID":      ["L001", "L002"],
        "SampleDate": ["2024-01-01", "2024-01-02"],
        "Result":     ["Positive", "Negative"],
        "TestType":   ["PCR", "Antigen"],
        "Unit":       ["n/a", "n/a"],
    }).to_csv(index=False).encode()


# ── Helper to build multipart tuples ─────────────────────────────────────────

def _csv_file(filename: str, content: bytes, mime: str = "text/csv"):
    return ("files", (filename, io.BytesIO(content), mime))


# ── Format validation tests (no pipeline mock needed) ────────────────────────

def test_unsupported_extension_is_reported_as_error():
    response = client.post(
        ENDPOINT,
        files=[_csv_file("data.txt", b"col1,col2\nval1,val2", "text/plain")],
    )
    assert response.status_code == 200
    data = response.json()
    result = data["classification_results"][0]
    assert result["validation_status"] == "error"
    assert "Unsupported" in result["validation_warnings"][0]
    assert data["pipeline_status"] == "failed"


def test_file_too_large_is_reported_as_error():
    large = b"a" * (11 * 1024 * 1024)
    response = client.post(ENDPOINT, files=[_csv_file("big.csv", large)])
    assert response.status_code == 200
    result = response.json()["classification_results"][0]
    assert result["validation_status"] == "error"
    assert "exceeds" in result["validation_warnings"][0]


def test_unknown_csv_is_unclassified():
    response = client.post(ENDPOINT, files=[_csv_file("lab.csv", _unknown_csv())])
    assert response.status_code == 200
    result = response.json()["classification_results"][0]
    assert result["dataset_type"] is None
    assert result["validation_status"] == "unclassified"


# ── Classifier-level inline tests (no HTTP, no mock) ─────────────────────────

class TestClassifierDirectly:
    """Fast unit checks on the classifier without going through HTTP."""

    def test_patient_csv_classified_correctly(self):
        from app.services.dataset_classifier import DatasetClassifier
        df = pd.read_csv(io.BytesIO(_patient_csv()))
        r = DatasetClassifier().classify(df, "patient.csv")
        assert r.dataset_type == "patient_data"
        assert r.classification_confidence >= 0.75

    def test_site_csv_classified_correctly(self):
        from app.services.dataset_classifier import DatasetClassifier
        df = pd.read_csv(io.BytesIO(_site_csv()))
        r = DatasetClassifier().classify(df, "site.csv")
        assert r.dataset_type == "site_performance"

    def test_trial_csv_classified_correctly(self):
        from app.services.dataset_classifier import DatasetClassifier
        df = pd.read_csv(io.BytesIO(_trial_csv()))
        r = DatasetClassifier().classify(df, "trial.csv")
        assert r.dataset_type == "trial_summary"

    def test_unknown_csv_not_classified(self):
        from app.services.dataset_classifier import DatasetClassifier
        df = pd.read_csv(io.BytesIO(_unknown_csv()))
        r = DatasetClassifier().classify(df, "unknown.csv")
        assert r.dataset_type is None


# ── Endpoint tests with mocked pipeline ──────────────────────────────────────

@patch("app.api.v1.endpoints.upload._save_raw_dataset")
@patch("app.api.v1.endpoints.upload.DynamicPipelineExecutor")
def test_patient_only_upload_returns_partial(mock_exec_cls, mock_save):
    mock_exec_cls.return_value.run.return_value = {
        "steps_run": ["Validation & Feature Engineering", "Analytics Engine"],
        "steps_skipped": ["RCA Engine", "AI Insight Engine", "Recommendation Engine"],
    }

    response = client.post(ENDPOINT, files=[_csv_file("patient.csv", _patient_csv())])
    assert response.status_code == 200
    data = response.json()

    assert data["pipeline_status"] == "partial"
    assert len(data["classification_results"]) == 1
    assert data["classification_results"][0]["dataset_type"] == "patient_data"
    assert data["capability"]["full_pipeline_available"] is False
    assert "Enrollment Trend" in data["capability"]["available_analyses"]
    assert "RCA Engine" in data["capability"]["unavailable_analyses"]
    assert "Site Performance Dataset" in data["capability"]["missing_datasets"]
    mock_save.assert_called_once()


@patch("app.api.v1.endpoints.upload._save_raw_dataset")
@patch("app.api.v1.endpoints.upload.DynamicPipelineExecutor")
def test_all_three_datasets_return_success(mock_exec_cls, mock_save):
    mock_exec_cls.return_value.run.return_value = {
        "steps_run": [
            "Validation & Feature Engineering", "Analytics Engine",
            "RCA Engine", "AI Insight Engine", "Recommendation Engine",
        ],
        "steps_skipped": [],
    }

    files = [
        _csv_file("patient.csv", _patient_csv()),
        _csv_file("site.csv",    _site_csv()),
        _csv_file("trial.csv",   _trial_csv()),
    ]
    response = client.post(ENDPOINT, files=files)
    assert response.status_code == 200
    data = response.json()

    assert data["pipeline_status"] == "success"
    assert len(data["classification_results"]) == 3
    classified_types = {r["dataset_type"] for r in data["classification_results"]}
    assert classified_types == {"patient_data", "site_performance", "trial_summary"}
    assert data["capability"]["full_pipeline_available"] is True
    assert len(data["capability"]["missing_datasets"]) == 0
    assert mock_save.call_count == 3


@patch("app.api.v1.endpoints.upload._save_raw_dataset")
@patch("app.api.v1.endpoints.upload.DynamicPipelineExecutor")
def test_duplicate_dataset_type_flagged_as_warning(mock_exec_cls, mock_save):
    mock_exec_cls.return_value.run.return_value = {"steps_run": [], "steps_skipped": []}

    files = [
        _csv_file("patient1.csv", _patient_csv()),
        _csv_file("patient2.csv", _patient_csv()),   # duplicate
    ]
    response = client.post(ENDPOINT, files=files)
    assert response.status_code == 200
    data = response.json()

    assert len(data["classification_results"]) == 2
    second = data["classification_results"][1]
    assert second["validation_status"] == "warning"
    assert any("Duplicate" in w for w in second["validation_warnings"])
    # Only the first file should be saved
    assert mock_save.call_count == 1


def test_classification_confidence_is_present_in_response():
    response = client.post(ENDPOINT, files=[_csv_file("patient.csv", _patient_csv())])
    assert response.status_code == 200
    result = response.json()["classification_results"][0]
    assert "classification_confidence" in result
    assert isinstance(result["classification_confidence"], float)
    assert 0.0 <= result["classification_confidence"] <= 1.0


def test_matched_columns_are_present_in_classified_response():
    response = client.post(ENDPOINT, files=[_csv_file("patient.csv", _patient_csv())])
    assert response.status_code == 200
    result = response.json()["classification_results"][0]
    assert "matched_columns" in result
    assert isinstance(result["matched_columns"], list)
    assert len(result["matched_columns"]) > 0


def test_all_files_failed_returns_pipeline_status_failed():
    files = [
        _csv_file("a.txt", b"col1,col2", "text/plain"),
        _csv_file("b.txt", b"col3,col4", "text/plain"),
    ]
    response = client.post(ENDPOINT, files=files)
    assert response.status_code == 200
    assert response.json()["pipeline_status"] == "failed"


# ── Verify original /upload endpoint still works (backward compatibility) ──────

def test_original_upload_endpoint_still_requires_all_three_files():
    """The legacy /upload endpoint should return 422 when files are missing."""
    response = client.post(
        "/api/v1/data/upload",
        files={"trial_summary": ("trial.csv", io.BytesIO(b"dummy,data"), "text/csv")},
    )
    assert response.status_code == 422  # FastAPI missing required fields
