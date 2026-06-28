import pytest
from app.analytics.recommendation_engine import RecommendationEngine

@pytest.fixture
def mock_inputs():
    analytics = {"kpis": {"total_planned": 100}}
    rca = [
        {"Root Cause": "Severe Site Activation Delays", "Severity": "High"},
        {"Root Cause": "High Dropout Rate", "Severity": "Medium"},
        {"Root Cause": "Unknown Issue", "Severity": "Low"}
    ]
    ai_insights = {
        "Explanations": [
            {"Root Cause": "Severe Site Activation Delays", "Business-friendly Explanation": "Contracts are stuck in legal."}
        ]
    }
    return analytics, rca, ai_insights

def test_recommendation_engine_prioritization(mock_inputs):
    engine = RecommendationEngine()
    analytics, rca, ai_insights = mock_inputs
    
    recommendations = engine.generate_recommendations(analytics, rca, ai_insights)
    
    assert len(recommendations) == 3
    # Check prioritization (High before Medium before Low)
    assert recommendations[0]["Priority"] == "High"
    assert recommendations[0]["Mapped Root Cause"] == "Severe Site Activation Delays"
    assert recommendations[1]["Priority"] == "Medium"
    assert recommendations[2]["Priority"] == "Low"

def test_recommendation_engine_ai_injection(mock_inputs):
    engine = RecommendationEngine()
    analytics, rca, ai_insights = mock_inputs
    
    recommendations = engine.generate_recommendations(analytics, rca, ai_insights)
    
    # Check that AI insight was appended to the rationale
    high_priority_rec = [r for r in recommendations if r["Mapped Root Cause"] == "Severe Site Activation Delays"][0]
    assert "Contracts are stuck in legal." in high_priority_rec["Rationale"]
    
    # Check that unknown issue gets a fallback action
    low_priority_rec = [r for r in recommendations if r["Mapped Root Cause"] == "Unknown Issue"][0]
    assert "Investigate further into Unknown Issue" in low_priority_rec["Action"]
