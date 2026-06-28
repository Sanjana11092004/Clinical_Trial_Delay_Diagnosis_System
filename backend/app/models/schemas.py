from pydantic import BaseModel
from typing import Dict, List, Any, Optional

# Basic Response Model
class BaseResponse(BaseModel):
    message: str
    status: str = "success"

# Health Check Model
class HealthCheck(BaseModel):
    status: str
    version: str
    environment: str

# RCA Model
class RCAItem(BaseModel):
    Category: str
    Root_Cause: str
    Severity: str
    Confidence_Score: float
    Supporting_Metrics: Dict[str, Any]
    Supporting_Evidence: str
    Affected_Sites_Countries: Dict[str, List[str]]

# Recommendation Model
class RecommendationItem(BaseModel):
    Mapped_Root_Cause: str
    Action: str
    Priority: str
    Timeline: str
    Expected_Business_Impact: str
    Rationale: str

# Dashboard Output Model
class DashboardOverview(BaseModel):
    kpis: Dict[str, Any]
    site_performance: Dict[str, Any]
    country_comparison: Dict[str, Any]
    enrollment_trend: Dict[str, Any]
    screening_failure: Dict[str, Any]
    root_causes: List[RCAItem]
    ai_insights: Dict[str, Any]
    recommendations: List[RecommendationItem]
