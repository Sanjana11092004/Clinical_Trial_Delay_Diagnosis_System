"""
Tests for CapabilityResolver
==============================
Unit-tests for the analytics capability resolver.
No file I/O, no HTTP — tests operate on in-memory set inputs.
"""

import pytest

from app.services.capability_resolver import CapabilityResolver


@pytest.fixture
def resolver():
    return CapabilityResolver()


# ── Full pipeline (all 3 datasets) ───────────────────────────────────────────

def test_full_pipeline_available_with_all_three(resolver):
    result = resolver.resolve({"patient_data", "site_performance", "trial_summary"})

    assert result["full_pipeline_available"] is True
    assert "Full Trial Diagnosis" in result["available_analyses"]
    assert len(result["unavailable_analyses"]) == 0
    assert len(result["missing_datasets"]) == 0


def test_all_capabilities_available_with_full_datasets(resolver):
    result = resolver.resolve({"patient_data", "site_performance", "trial_summary"})

    for cap in [
        "Enrollment Trend", "Screening Failure", "Patient Demographics",
        "Site Performance", "Activation Delay", "Country Comparison",
        "RCA Engine", "Overall Trial KPIs", "AI Insight Engine",
        "Recommendation Engine", "Full Trial Diagnosis",
    ]:
        assert cap in result["available_analyses"], f"Expected '{cap}' to be available"


# ── Patient data only ─────────────────────────────────────────────────────────

def test_patient_only_returns_partial_capabilities(resolver):
    result = resolver.resolve({"patient_data"})

    assert result["full_pipeline_available"] is False
    assert "Enrollment Trend" in result["available_analyses"]
    assert "Screening Failure" in result["available_analyses"]
    assert "Patient Demographics" in result["available_analyses"]
    assert "Site Performance" in result["unavailable_analyses"]
    assert "RCA Engine" in result["unavailable_analyses"]
    assert "Full Trial Diagnosis" in result["unavailable_analyses"]


def test_patient_only_missing_datasets(resolver):
    result = resolver.resolve({"patient_data"})

    assert "Site Performance Dataset" in result["missing_datasets"]
    assert "Trial Summary Dataset" in result["missing_datasets"]
    assert "Patient Dataset" not in result["missing_datasets"]


# ── Site performance only ─────────────────────────────────────────────────────

def test_site_only_capabilities(resolver):
    result = resolver.resolve({"site_performance"})

    assert "Site Performance" in result["available_analyses"]
    assert "Activation Delay" in result["available_analyses"]
    assert "RCA Engine" in result["available_analyses"]
    assert "Enrollment Trend" in result["unavailable_analyses"]
    assert "Overall Trial KPIs" in result["unavailable_analyses"]


# ── Patient + Site (no trial summary) ────────────────────────────────────────

def test_patient_and_site_unlock_ai_engine(resolver):
    result = resolver.resolve({"patient_data", "site_performance"})

    assert result["full_pipeline_available"] is False
    assert "AI Insight Engine" in result["available_analyses"]
    assert "RCA Engine" in result["available_analyses"]
    assert "Overall Trial KPIs" in result["unavailable_analyses"]
    assert "Full Trial Diagnosis" in result["unavailable_analyses"]
    assert "Trial Summary Dataset" in result["missing_datasets"]
    assert "Patient Dataset" not in result["missing_datasets"]
    assert "Site Performance Dataset" not in result["missing_datasets"]


# ── Empty dataset set ─────────────────────────────────────────────────────────

def test_empty_datasets_no_capabilities(resolver):
    result = resolver.resolve(set())

    assert result["full_pipeline_available"] is False
    assert len(result["available_analyses"]) == 0
    assert len(result["unavailable_analyses"]) > 0
    assert "Patient Dataset" in result["missing_datasets"]
    assert "Site Performance Dataset" in result["missing_datasets"]
    assert "Trial Summary Dataset" in result["missing_datasets"]


# ── Unknown dataset type is ignored gracefully ────────────────────────────────

def test_unknown_dataset_type_ignored(resolver):
    """Passing an unrecognised key should not crash — it just won't unlock anything."""
    result = resolver.resolve({"unknown_dataset_type"})

    assert result["full_pipeline_available"] is False
    assert len(result["available_analyses"]) == 0


# ── Sorted outputs ────────────────────────────────────────────────────────────

def test_available_analyses_are_sorted(resolver):
    result = resolver.resolve({"patient_data", "site_performance", "trial_summary"})
    assert result["available_analyses"] == sorted(result["available_analyses"])


def test_unavailable_analyses_are_sorted(resolver):
    result = resolver.resolve({"patient_data"})
    assert result["unavailable_analyses"] == sorted(result["unavailable_analyses"])


def test_missing_datasets_are_sorted(resolver):
    result = resolver.resolve({"patient_data"})
    assert result["missing_datasets"] == sorted(result["missing_datasets"])
