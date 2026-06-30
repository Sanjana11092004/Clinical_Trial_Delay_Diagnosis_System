from fastapi.testclient import TestClient
from unittest.mock import patch
from fastapi import HTTPException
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

@patch("app.api.v1.endpoints.dashboard._load_json_report")
def test_dashboard_overview_success(mock_load_report):
    # Setup mock returns
    def side_effect(filename):
        if filename == "initial_analytics_summary.json":
            return {"kpis": {"total_planned_enrollment": 100}}
        elif filename == "rca_results.json":
            return [{
                "Category": "Recruitment Issues", 
                "Root Cause": "Chronic Under-enrollment", 
                "Severity": "High", 
                "Confidence Score": 0.9, 
                "Supporting Metrics": {}, 
                "Supporting Evidence": "evidence", 
                "Affected Sites/Countries": {"sites": [], "countries": []}
            }]
        elif filename == "ai_insights.json":
            return {
                "Executive Summary": "Summary text",
                "AI-generated Insights": ["Insight 1"],
                "Explanations": [{"Root Cause": "Chronic Under-enrollment", "Business-friendly Explanation": "Explanation"}],
                "Recommendations": [{"Action": "Action 1", "Rationale": "Rationale 1", "Expected Business Impact": "Impact 1"}]
            }
        elif filename == "recommendations.json":
            return [{
                "Mapped Root Cause": "Chronic Under-enrollment", 
                "Action": "Action", 
                "Priority": "High", 
                "Timeline": "Immediate", 
                "Expected Business Impact": "Impact", 
                "Rationale": "Rationale"
            }]
        raise HTTPException(status_code=404, detail="File not found")
        
    mock_load_report.side_effect = side_effect
    
    response = client.get("/api/v1/dashboard/overview")
    assert response.status_code == 200
    data = response.json()
    assert "kpis" in data
    assert data["kpis"]["total_planned_enrollment"] == 100
    assert len(data["root_causes"]) == 1
    assert data["root_causes"][0]["Root Cause"] == "Chronic Under-enrollment"
    assert data["ai_insights"]["Executive Summary"] == "Summary text"
    assert data["recommendations"][0]["Mapped Root Cause"] == "Chronic Under-enrollment"

@patch("app.api.v1.endpoints.dashboard._load_json_report")
def test_dashboard_overview_not_found(mock_load_report):
    # Setup mock to raise HTTP 404
    mock_load_report.side_effect = HTTPException(status_code=404, detail="Report not found")
    
    response = client.get("/api/v1/dashboard/overview")
    assert response.status_code == 404
    assert "Report not found" in response.json()["detail"]

