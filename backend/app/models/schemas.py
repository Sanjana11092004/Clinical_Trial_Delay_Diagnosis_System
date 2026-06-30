from pydantic import BaseModel, Field, ConfigDict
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
    model_config = ConfigDict(populate_by_name=True)

    Category: str
    Root_Cause: str = Field(..., alias="Root Cause")
    Severity: str
    Confidence_Score: float = Field(..., alias="Confidence Score")
    Supporting_Metrics: Dict[str, Any] = Field(..., alias="Supporting Metrics")
    Supporting_Evidence: str = Field(..., alias="Supporting Evidence")
    Affected_Sites_Countries: Dict[str, List[str]] = Field(..., alias="Affected Sites/Countries")

# Recommendation Model
class RecommendationItem(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    Mapped_Root_Cause: str = Field(..., alias="Mapped Root Cause")
    Action: str
    Priority: str
    Timeline: str
    Expected_Business_Impact: str = Field(..., alias="Expected Business Impact")
    Rationale: str

# AI Insights Detailed Models
class ExplanationItem(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    Root_Cause: str = Field(..., alias="Root Cause")
    Business_friendly_Explanation: str = Field(..., alias="Business-friendly Explanation")

class AIRecommendationItem(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    Action: str
    Rationale: str
    Expected_Business_Impact: str = Field(..., alias="Expected Business Impact")

class AIInsights(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    Executive_Summary: str = Field(..., alias="Executive Summary")
    AI_generated_Insights: List[str] = Field(..., alias="AI-generated Insights")
    Explanations: List[ExplanationItem]
    Recommendations: List[AIRecommendationItem]

# Dashboard Output Model
class DashboardOverview(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    kpis: Dict[str, Any]
    site_performance: Dict[str, Any]
    country_comparison: Dict[str, Any]
    enrollment_trend: Dict[str, Any]
    screening_failure: Dict[str, Any]
    root_causes: List[RCAItem]
    ai_insights: AIInsights
    recommendations: List[RecommendationItem]


# ── Generic Upload Response Models ────────────────────────────────────────────
# These models are used exclusively by the new POST /data/upload-generic endpoint.
# All models above are unchanged.

class ClassificationResult(BaseModel):
    """Classification outcome for a single uploaded file."""
    original_filename: str
    dataset_type: Optional[str]            # None if unclassified or missing required cols
    display_name: str                      # human-readable type name (always set)
    classification_confidence: float       # 0.0 – 1.0
    matched_columns: List[str]             # signature columns found in the file
    missing_required_columns: List[str]    # required columns absent from the file
    validation_status: str                 # "classified" | "warning" | "error" | "unclassified"
    validation_warnings: List[str]         # non-fatal issues
    records: int                           # row count


class CapabilityReport(BaseModel):
    """Describes which analytics modules can run given the uploaded datasets."""
    available_analyses: List[str]
    unavailable_analyses: List[str]
    missing_datasets: List[str]            # human-readable names of missing dataset types
    full_pipeline_available: bool


class GenericUploadResponse(BaseModel):
    """Top-level response from POST /data/upload-generic."""
    pipeline_status: str                   # "success" | "partial" | "failed"
    message: str
    classification_results: List[ClassificationResult]
    capability: CapabilityReport
