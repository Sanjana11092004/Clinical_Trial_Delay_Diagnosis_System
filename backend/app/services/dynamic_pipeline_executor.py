"""
Dynamic Pipeline Executor
==========================
Executes only the analytics pipeline modules whose required datasets
are present in the supplied datasets dict.

All existing engine classes (ValidationEngine, FeatureEngineering,
AnalyticsEngine, RCAEngine, AIInsightEngine, RecommendationEngine) are
reused without modification — this module only controls *whether* each
step is invoked.
"""

from __future__ import annotations

import os
import json
from typing import Any, Dict, List, Set

import pandas as pd

from app.core.config import settings
from app.core.logger import get_logger
from app.services.validation_engine import ValidationEngine
from app.services.feature_engineering import FeatureEngineering
from app.analytics.analytics_engine import AnalyticsEngine
from app.analytics.rca_engine import RCAEngine
from app.ai.llm_service import AIInsightEngine
from app.analytics.recommendation_engine import RecommendationEngine

logger = get_logger(__name__)


def _save_json(filename: str, data: Any) -> None:
    path = os.path.join(settings.REPORTS_DIR, filename)
    with open(path, "w") as f:
        json.dump(data, f, indent=4)


class DynamicPipelineExecutor:
    """
    Runs the analytics pipeline conditionally based on the available
    dataset types declared in the capability dict.

    Steps that require missing datasets are skipped gracefully; their
    output JSON files are written with safe empty defaults so that the
    existing dashboard endpoints continue to function without crashing.
    """

    def run(
        self,
        datasets: Dict[str, pd.DataFrame],
        capability: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Args:
            datasets:   Canonical dataset dict, e.g.
                        {"patient_data": df, "site_performance": df}
            capability: Output of CapabilityResolver.resolve()

        Returns:
            {"steps_run": [...], "steps_skipped": [...]}
        """
        available_analyses: Set[str] = set(capability.get("available_analyses", []))
        steps_run: List[str] = []
        steps_skipped: List[str] = []

        logger.info(f"Dynamic pipeline starting with datasets: {list(datasets.keys())}")

        # ── Step 1: Validation & Feature Engineering ─────────────────────────
        # Always runs — individual engine methods already guard for missing data.
        validation_engine = ValidationEngine()
        datasets = validation_engine.validate_schema_and_clean(datasets)
        validation_engine.validate_relationships(datasets)
        validation_engine.validate_business_rules(datasets)
        _save_json("validation_report.json", validation_engine.get_report())

        feature_engine = FeatureEngineering()
        datasets = feature_engine.generate_features(datasets)

        # Persist processed CSVs for downstream use
        for name, df in datasets.items():
            out = os.path.join(settings.DATA_PROCESSED_DIR, f"{name}_processed.csv")
            df.to_csv(out, index=False)

        steps_run.append("Validation & Feature Engineering")

        # ── Step 2: Analytics Engine ─────────────────────────────────────────
        # Always runs — each sub-method returns {} if its required data is absent.
        analytics_engine = AnalyticsEngine()
        analytics_results = analytics_engine.generate_full_analysis(datasets)
        _save_json("initial_analytics_summary.json", analytics_results)
        steps_run.append("Analytics Engine")

        # ── Step 3: RCA Engine ───────────────────────────────────────────────
        rca_results: List = []
        if "RCA Engine" in available_analyses:
            rca_engine = RCAEngine()
            rca_results = rca_engine.analyze(datasets)
            _save_json("rca_results.json", rca_results)
            steps_run.append("RCA Engine")
        else:
            _save_json("rca_results.json", [])
            steps_skipped.append("RCA Engine")
            logger.info("RCA Engine skipped — site_performance dataset not available.")

        # ── Step 4: AI Insight Engine ────────────────────────────────────────
        ai_insights: Dict = {}
        if "AI Insight Engine" in available_analyses and rca_results:
            ai_engine = AIInsightEngine()
            ai_insights = ai_engine.generate_insights(analytics_results, rca_results)
            _save_json("ai_insights.json", ai_insights)
            steps_run.append("AI Insight Engine")
        else:
            reason = (
                "Insufficient data for AI analysis. "
                "Upload Site Performance and Patient datasets to enable this module."
            )
            _save_json("ai_insights.json", {
                "Executive Summary": reason,
                "AI-generated Insights": [],
                "Explanations": [],
                "Recommendations": [],
            })
            steps_skipped.append("AI Insight Engine")
            logger.info("AI Insight Engine skipped — required datasets or RCA results not available.")

        # ── Step 5: Recommendation Engine ────────────────────────────────────
        if "Recommendation Engine" in available_analyses and rca_results:
            rec_engine = RecommendationEngine()
            recommendations = rec_engine.generate_recommendations(
                analytics_results, rca_results, ai_insights
            )
            _save_json("recommendations.json", recommendations)
            steps_run.append("Recommendation Engine")
        else:
            _save_json("recommendations.json", [])
            steps_skipped.append("Recommendation Engine")
            logger.info("Recommendation Engine skipped — RCA results not available.")

        logger.info(
            f"Dynamic pipeline complete. "
            f"Run: {steps_run} | Skipped: {steps_skipped}"
        )
        return {"steps_run": steps_run, "steps_skipped": steps_skipped}
