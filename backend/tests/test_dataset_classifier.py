"""
Tests for DatasetClassifier
============================
Unit-tests for the column-signature fingerprinting classifier.
No file I/O, no HTTP — tests operate purely on in-memory DataFrames.
"""

import pandas as pd
import pytest

from app.services.dataset_classifier import (
    CONFIDENCE_THRESHOLD,
    DatasetClassifier,
)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_df(columns: list, rows: int = 2) -> pd.DataFrame:
    """Build a minimal DataFrame with the given column names."""
    data: dict = {}
    numeric_cols = {
        "Age", "Activation_Delay_Days", "Recruitment_Target", "Actual_Enrollment",
        "Screened_Patients", "Eligible_Patients", "Dropout_Rate",
        "Screening_Failure_Rate", "Planned_Enrollment", "Current_Enrollment",
        "Planned_Sites", "Active_Sites", "Screen_Failures",
    }
    for col in columns:
        data[col] = [10, 20][:rows] if col in numeric_cols else [f"{col}_{i}" for i in range(rows)]
    return pd.DataFrame(data)


@pytest.fixture
def classifier():
    return DatasetClassifier()


# ── Patient Dataset ───────────────────────────────────────────────────────────

def test_classify_patient_data(classifier):
    df = _make_df([
        "Patient_ID", "Site_ID", "Country", "Age", "Gender",
        "Screening_Status", "Enrollment_Status", "Failure_Reason",
        "Enrollment_Month", "Withdrawal_Status", "Withdrawal_Reason",
        "Enrollment_Date", "Screening_Date",
    ])
    df["Screening_Status"] = ["Eligible", "Screen Failure"]
    df["Enrollment_Status"] = ["Enrolled", "Not Enrolled"]

    result = classifier.classify(df, "patient_data.csv")

    assert result.dataset_type == "patient_data"
    assert result.display_name == "Patient Dataset"
    assert result.classification_confidence >= CONFIDENCE_THRESHOLD
    assert result.validation_status == "classified"
    assert result.dataframe is not None
    assert result.records == 2


# ── Site Performance Dataset ──────────────────────────────────────────────────

def test_classify_site_performance(classifier):
    df = _make_df([
        "Site_ID", "Site_Name", "Country", "Region",
        "Activation_Delay_Days", "Recruitment_Target", "Actual_Enrollment",
        "Screened_Patients", "Eligible_Patients", "Screen_Failures",
        "Screening_Failure_Rate", "Dropout_Rate", "Site_Status",
        "Staff_Availability", "Investigator_Experience",
    ])
    df["Site_Status"] = ["Active", "Active"]
    df["Staff_Availability"] = ["High", "Low"]

    result = classifier.classify(df, "site.csv")

    assert result.dataset_type == "site_performance"
    assert result.display_name == "Site Performance Dataset"
    assert result.classification_confidence >= CONFIDENCE_THRESHOLD
    assert result.validation_status in ("classified", "warning")
    assert result.dataframe is not None


# ── Trial Summary Dataset ─────────────────────────────────────────────────────

def test_classify_trial_summary(classifier):
    df = _make_df([
        "Trial_ID", "Trial_Name", "Phase", "Therapeutic_Area", "Sponsor",
        "Planned_Enrollment", "Current_Enrollment", "Planned_Sites",
        "Active_Sites", "Current_Status",
    ])

    result = classifier.classify(df, "trial_summary.csv")

    assert result.dataset_type == "trial_summary"
    assert result.display_name == "Trial Summary Dataset"
    assert result.classification_confidence >= CONFIDENCE_THRESHOLD


# ── Unknown / Unclassified Dataset ────────────────────────────────────────────

def test_classify_unknown_dataset(classifier):
    df = _make_df(["LabID", "SampleDate", "Result", "TestType", "Unit"])

    result = classifier.classify(df, "lab_results.csv")

    assert result.dataset_type is None
    assert result.validation_status == "unclassified"
    assert result.classification_confidence < CONFIDENCE_THRESHOLD
    assert len(result.validation_warnings) > 0
    assert result.dataframe is None


# ── Below confidence threshold ────────────────────────────────────────────────

def test_classify_below_threshold_returns_unclassified(classifier):
    """Only the 4 required patient columns — not enough signature overlap for 0.75."""
    df = pd.DataFrame({
        "Patient_ID":        ["PAT-001"],
        "Site_ID":           ["SITE-001"],
        "Screening_Status":  ["Eligible"],
        "Enrollment_Status": ["Enrolled"],
    })

    result = classifier.classify(df, "minimal.csv")

    # Score ≈ 0.52 — below threshold
    assert result.dataset_type is None
    assert result.classification_confidence < CONFIDENCE_THRESHOLD


# ── Matched columns list ──────────────────────────────────────────────────────

def test_matched_columns_are_populated(classifier):
    df = _make_df([
        "Patient_ID", "Site_ID", "Country", "Age", "Gender",
        "Screening_Status", "Enrollment_Status", "Failure_Reason",
        "Enrollment_Month", "Withdrawal_Status", "Withdrawal_Reason",
        "Enrollment_Date", "Screening_Date",
    ])
    df["Screening_Status"] = ["Eligible", "Screen Failure"]
    df["Enrollment_Status"] = ["Enrolled", "Not Enrolled"]

    result = classifier.classify(df, "test.csv")

    assert len(result.matched_columns) > 0
    assert "Patient_ID" in result.matched_columns
    assert "Site_ID" in result.matched_columns


# ── Missing required columns ──────────────────────────────────────────────────

def test_missing_required_column_is_reported(classifier):
    """Site performance without Activation_Delay_Days (a required column)."""
    df = _make_df([
        "Site_ID", "Site_Name", "Country", "Region",
        # "Activation_Delay_Days" intentionally omitted
        "Recruitment_Target", "Actual_Enrollment",
        "Screened_Patients", "Eligible_Patients", "Screen_Failures",
        "Screening_Failure_Rate", "Dropout_Rate", "Site_Status",
        "Staff_Availability", "Investigator_Experience",
    ])
    df["Site_Status"] = ["Active", "Active"]

    result = classifier.classify(df, "incomplete_site.csv")

    assert "Activation_Delay_Days" in result.missing_required_columns
    assert result.dataset_type is None          # unusable without required column
    assert result.validation_status == "error"
    assert result.dataframe is None


# ── Confidence score range ────────────────────────────────────────────────────

def test_confidence_score_is_between_zero_and_one(classifier):
    for df, name in [
        (_make_df(["LabID", "Result"]), "unknown.csv"),
        (pd.DataFrame({
            "Patient_ID": ["P1"], "Site_ID": ["S1"],
            "Screening_Status": ["Eligible"], "Enrollment_Status": ["Enrolled"],
        }), "minimal.csv"),
    ]:
        result = classifier.classify(df, name)
        assert 0.0 <= result.classification_confidence <= 1.0


# ── Row count ─────────────────────────────────────────────────────────────────

def test_records_count_matches_dataframe_length(classifier):
    df = _make_df(["LabID", "Result"], rows=42)
    result = classifier.classify(df, "lab.csv")
    assert result.records == 42


# ── Custom threshold ──────────────────────────────────────────────────────────

def test_custom_threshold_classifies_at_lower_confidence():
    """Using a lower threshold (0.50) should classify the minimal patient df."""
    df = pd.DataFrame({
        "Patient_ID":        ["PAT-001"],
        "Site_ID":           ["SITE-001"],
        "Screening_Status":  ["Eligible"],
        "Enrollment_Status": ["Enrolled"],
    })
    # Standard threshold → unclassified
    assert DatasetClassifier(threshold=0.75).classify(df, "x.csv").dataset_type is None
    # Lower threshold → classified
    result = DatasetClassifier(threshold=0.50).classify(df, "x.csv")
    assert result.dataset_type == "patient_data"
