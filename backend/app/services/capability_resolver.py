"""
Capability Resolver
===================
Determines which analytics capabilities can be executed given a set of
successfully classified and validated dataset types.

Extensibility
-------------
To add a new analytics capability, append an entry to CAPABILITY_MAP.
To support a new dataset type, add it to ALL_KNOWN_DATASETS.
"""

from __future__ import annotations

from typing import Any, Dict, List, Set

from app.core.logger import get_logger

logger = get_logger(__name__)

# ── Registry: capability → required dataset types ─────────────────────────────
CAPABILITY_MAP: Dict[str, Set[str]] = {
    "Enrollment Trend":       {"patient_data"},
    "Screening Failure":      {"patient_data"},
    "Patient Demographics":   {"patient_data"},
    "Site Performance":       {"site_performance"},
    "Activation Delay":       {"site_performance"},
    "Country Comparison":     {"site_performance"},
    "RCA Engine":             {"site_performance"},
    "Overall Trial KPIs":     {"site_performance", "trial_summary"},
    "AI Insight Engine":      {"site_performance", "patient_data"},
    "Recommendation Engine":  {"site_performance"},
    "Full Trial Diagnosis":   {"patient_data", "site_performance", "trial_summary"},
}

# All dataset types the system currently knows about
ALL_KNOWN_DATASETS: Dict[str, str] = {
    "patient_data":     "Patient Dataset",
    "site_performance": "Site Performance Dataset",
    "trial_summary":    "Trial Summary Dataset",
}

FULL_PIPELINE_TYPES: Set[str] = {"patient_data", "site_performance", "trial_summary"}


class CapabilityResolver:
    """
    Given a set of available dataset type keys, returns a dict describing
    which analytics capabilities are available and which are not.
    """

    def resolve(self, available_types: Set[str]) -> Dict[str, Any]:
        """
        Args:
            available_types: Set of canonical dataset keys that were
                             successfully classified and validated, e.g.
                             {"patient_data", "site_performance"}.

        Returns:
            {
                "available_analyses": [...],
                "unavailable_analyses": [...],
                "missing_datasets": [...],
                "full_pipeline_available": bool,
            }
        """
        available: List[str] = []
        unavailable: List[str] = []

        for cap, required in CAPABILITY_MAP.items():
            if required.issubset(available_types):
                available.append(cap)
            else:
                unavailable.append(cap)

        missing_types = set(ALL_KNOWN_DATASETS.keys()) - available_types
        missing_display = sorted(ALL_KNOWN_DATASETS[t] for t in missing_types)
        full_pipeline = FULL_PIPELINE_TYPES.issubset(available_types)

        logger.info(
            f"Capabilities resolved — available: {len(available)}, "
            f"unavailable: {len(unavailable)}, full pipeline: {full_pipeline}"
        )

        return {
            "available_analyses":   sorted(available),
            "unavailable_analyses": sorted(unavailable),
            "missing_datasets":     missing_display,
            "full_pipeline_available": full_pipeline,
        }
