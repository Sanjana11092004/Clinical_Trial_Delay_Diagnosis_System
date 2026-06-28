import pytest
import pandas as pd
from app.analytics.rca_engine import RCAEngine

@pytest.fixture
def sample_datasets():
    site_data = pd.DataFrame({
        "Site_ID": ["S1", "S2", "S3"],
        "Country": ["USA", "Germany", "Japan"],
        "Activation_Delay_Days": [5, 40, 10], # S2 has severe delay
        "Target_Achievement_Pct": [0.9, 0.4, 0.6], # S2 underperforming
        "Screening_Failure_Rate": [0.1, 0.5, 0.2], # S2 high screening fail
        "Dropout_Rate": [0.05, 0.02, 0.15], # S3 high dropout
        "Staff_Availability": ["High", "High", "Low"], # S3 low staff
        "Investigator_Experience": ["Senior", "Senior", "Senior"]
    })
    return {"site_performance": site_data}

def test_rca_engine_activation(sample_datasets):
    engine = RCAEngine()
    causes = engine._analyze_activation(sample_datasets["site_performance"])
    assert len(causes) == 1
    assert causes[0]["Category"] == "Site Activation Issues"
    assert "S2" in causes[0]["Affected Sites/Countries"]["sites"]

def test_rca_engine_recruitment(sample_datasets):
    engine = RCAEngine()
    causes = engine._analyze_recruitment(sample_datasets["site_performance"])
    assert len(causes) == 1
    assert causes[0]["Category"] == "Recruitment Issues"
    assert "S2" in causes[0]["Affected Sites/Countries"]["sites"]

def test_rca_engine_screening(sample_datasets):
    engine = RCAEngine()
    causes = engine._analyze_screening(sample_datasets["site_performance"])
    assert len(causes) == 1
    assert causes[0]["Category"] == "Screening Issues"
    assert "S2" in causes[0]["Affected Sites/Countries"]["sites"]

def test_rca_engine_retention(sample_datasets):
    engine = RCAEngine()
    causes = engine._analyze_retention(sample_datasets["site_performance"])
    assert len(causes) == 1
    assert causes[0]["Category"] == "Patient Retention Issues"
    assert "S3" in causes[0]["Affected Sites/Countries"]["sites"]

def test_rca_engine_operational(sample_datasets):
    engine = RCAEngine()
    causes = engine._analyze_operational(sample_datasets["site_performance"])
    assert len(causes) == 1
    assert causes[0]["Category"] == "Operational Capacity"
    assert "S3" in causes[0]["Affected Sites/Countries"]["sites"]

def test_rca_engine_full_analysis(sample_datasets):
    engine = RCAEngine()
    results = engine.analyze(sample_datasets)
    assert len(results) == 5
    
    # Check sorting by severity (High before Medium/Low)
    severities = [r["Severity"] for r in results]
    assert severities[0] == "High"
    assert "Medium" in severities
