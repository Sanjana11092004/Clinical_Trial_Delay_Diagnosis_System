import os
import json
from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List
from app.core.config import settings
from app.models.schemas import DashboardOverview, RCAItem, RecommendationItem, AIInsights

router = APIRouter()

def _load_json_report(filename: str) -> Dict[str, Any]:
    filepath = os.path.join(settings.REPORTS_DIR, filename)
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail=f"Report {filename} not found. Please upload data first.")
    with open(filepath, "r") as f:
        return json.load(f)

@router.get("/analytics", response_model=Dict[str, Any])
def get_analytics():
    return _load_json_report("initial_analytics_summary.json")

@router.get("/rca", response_model=List[RCAItem])
def get_rca():
    return _load_json_report("rca_results.json")

@router.get("/ai-insights", response_model=AIInsights)
def get_ai_insights():
    return _load_json_report("ai_insights.json")

@router.get("/recommendations", response_model=List[RecommendationItem])
def get_recommendations():
    return _load_json_report("recommendations.json")

@router.get("/overview", response_model=DashboardOverview)
def get_dashboard_overview():
    try:
        analytics = _load_json_report("initial_analytics_summary.json")
        rca = _load_json_report("rca_results.json")
        ai_insights = _load_json_report("ai_insights.json")
        recs = _load_json_report("recommendations.json")
        
        return {
            "kpis": analytics.get("kpis", {}),
            "site_performance": analytics.get("site_performance", {}),
            "country_comparison": analytics.get("country_comparison", {}),
            "enrollment_trend": analytics.get("enrollment_trend", {}),
            "screening_failure": analytics.get("screening_failure", {}),
            "root_causes": rca,
            "ai_insights": ai_insights,
            "recommendations": recs
        }
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

