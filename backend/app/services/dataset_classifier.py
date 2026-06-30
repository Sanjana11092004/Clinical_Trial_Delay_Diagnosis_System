"""
Dataset Classifier
==================
Classifies an uploaded DataFrame to a known clinical trial DatasetSchema
using a weighted confidence scoring model:

    score = sig_overlap * 0.70 + req_overlap * 0.20 + type_score * 0.10

A file is classified only when score >= CONFIDENCE_THRESHOLD (default 0.75).

Extensibility
-------------
To support a new dataset type, add a new DatasetSchema entry to DATASET_REGISTRY.
No other code changes are required.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set

import pandas as pd

from app.core.logger import get_logger

logger = get_logger(__name__)

# ── Configuration ─────────────────────────────────────────────────────────────
CONFIDENCE_THRESHOLD: float = 0.75


# ── Schema Definition ─────────────────────────────────────────────────────────

@dataclass
class DatasetSchema:
    """Defines a recognisable clinical trial dataset type."""
    dataset_type: str                          # canonical pipeline key, e.g. "patient_data"
    display_name: str                          # human-readable label
    signature_columns: List[str]               # columns used for fingerprinting (ordered for display)
    required_columns: List[str]                # must be present after classification
    primary_key: Optional[str] = None          # primary key column for PK checks
    numeric_columns: List[str] = field(default_factory=list)
    date_columns: List[str] = field(default_factory=list)
    categorical_columns: Dict[str, List[str]] = field(default_factory=dict)


# ── Dataset Registry ──────────────────────────────────────────────────────────
# Add new dataset types by appending a DatasetSchema here — nothing else changes.

DATASET_REGISTRY: List[DatasetSchema] = [
    DatasetSchema(
        dataset_type="patient_data",
        display_name="Patient Dataset",
        signature_columns=[
            "Patient_ID", "Site_ID", "Country", "Age", "Gender",
            "Screening_Status", "Enrollment_Status", "Failure_Reason",
            "Enrollment_Month", "Withdrawal_Status", "Withdrawal_Reason",
            "Enrollment_Date", "Screening_Date",
        ],
        required_columns=[
            "Patient_ID", "Site_ID", "Screening_Status", "Enrollment_Status",
        ],
        primary_key="Patient_ID",
        numeric_columns=["Age"],
        date_columns=["Screening_Date", "Enrollment_Date"],
        categorical_columns={
            "Screening_Status": ["Eligible", "Screen Failure"],
            "Enrollment_Status": ["Enrolled", "Not Enrolled"],
        },
    ),
    DatasetSchema(
        dataset_type="site_performance",
        display_name="Site Performance Dataset",
        signature_columns=[
            "Site_ID", "Site_Name", "Country", "Region",
            "Activation_Delay_Days", "Recruitment_Target", "Actual_Enrollment",
            "Screened_Patients", "Eligible_Patients", "Screen_Failures",
            "Screening_Failure_Rate", "Dropout_Rate", "Site_Status",
            "Staff_Availability", "Investigator_Experience",
        ],
        required_columns=[
            "Site_ID", "Activation_Delay_Days", "Recruitment_Target", "Actual_Enrollment",
        ],
        primary_key="Site_ID",
        numeric_columns=[
            "Activation_Delay_Days", "Recruitment_Target", "Actual_Enrollment",
            "Screened_Patients", "Eligible_Patients", "Dropout_Rate", "Screening_Failure_Rate",
        ],
        date_columns=["Planned_Activation_Date", "Actual_Activation_Date"],
        categorical_columns={
            "Site_Status": ["Active", "Pending Activation", "Closed"],
            "Staff_Availability": ["High", "Medium", "Low"],
        },
    ),
    DatasetSchema(
        dataset_type="trial_summary",
        display_name="Trial Summary Dataset",
        signature_columns=[
            "Trial_ID", "Trial_Name", "Phase", "Therapeutic_Area", "Sponsor",
            "Planned_Enrollment", "Current_Enrollment", "Planned_Sites",
            "Active_Sites", "Current_Status",
        ],
        required_columns=[
            "Trial_ID", "Planned_Enrollment", "Current_Enrollment",
        ],
        primary_key="Trial_ID",
        numeric_columns=["Planned_Enrollment", "Current_Enrollment", "Planned_Sites", "Active_Sites"],
        date_columns=["Planned_Start_Date", "Planned_End_Date", "Current_Date"],
        categorical_columns={},
    ),
]


# ── Classification Result ─────────────────────────────────────────────────────

@dataclass
class ClassificationResult:
    """Per-file classification outcome returned by DatasetClassifier.classify()."""
    original_filename: str
    dataset_type: Optional[str]          # None if unclassified or missing required cols
    display_name: str                    # always set (even for unknown datasets)
    classification_confidence: float     # 0.0 – 1.0
    matched_columns: List[str]           # signature columns found in the file
    missing_required_columns: List[str]  # required columns absent from the file
    validation_status: str               # "classified" | "warning" | "error" | "unclassified"
    validation_warnings: List[str]       # non-fatal issues
    records: int                         # row count
    dataframe: Optional[pd.DataFrame] = field(default=None, repr=False, compare=False)


# ── Classifier ────────────────────────────────────────────────────────────────

class DatasetClassifier:
    """
    Classifies a Pandas DataFrame into a known DatasetSchema using a
    weighted confidence score composed of:

    - Column name overlap with signature_columns (70 %)
    - Presence of all required_columns            (20 %)
    - Data-type / categorical pattern matching    (10 %)

    Confidence must exceed ``threshold`` (default 0.75) for classification.
    """

    def __init__(self, threshold: float = CONFIDENCE_THRESHOLD) -> None:
        self.threshold = threshold

    # ── Public API ────────────────────────────────────────────────────────────

    def classify(self, df: pd.DataFrame, filename: str) -> ClassificationResult:
        """Return a ClassificationResult for the given DataFrame."""
        cols: Set[str] = set(df.columns.str.strip())

        best_schema: Optional[DatasetSchema] = None
        best_score: float = 0.0

        for schema in DATASET_REGISTRY:
            score = self._compute_score(df, cols, schema)
            if score > best_score:
                best_score = score
                best_schema = schema

        # ── Below threshold → unclassified ───────────────────────────────────
        if best_schema is None or best_score < self.threshold:
            top_cols = sorted(cols)[:10]
            ellipsis = "…" if len(cols) > 10 else ""
            warnings = [
                f"No matching dataset schema found (best confidence: {best_score:.0%}). "
                f"Columns detected: {', '.join(top_cols)}{ellipsis}."
            ]
            return ClassificationResult(
                original_filename=filename,
                dataset_type=None,
                display_name="Unknown Dataset",
                classification_confidence=round(best_score, 4),
                matched_columns=[],
                missing_required_columns=[],
                validation_status="unclassified",
                validation_warnings=warnings,
                records=len(df),
                dataframe=None,
            )

        # ── Classified — check required columns and data quality ──────────────
        matched = [c for c in best_schema.signature_columns if c in cols]
        missing_required = [c for c in best_schema.required_columns if c not in cols]
        warnings: List[str] = []

        if missing_required:
            warnings.append(
                f"Missing required columns: {', '.join(missing_required)}."
            )

        # Non-blocking numeric type warnings
        for col in best_schema.numeric_columns:
            if col in cols and not pd.api.types.is_numeric_dtype(df[col]):
                warnings.append(f"Column '{col}' is expected to be numeric.")

        has_errors = bool(missing_required)
        validation_status = (
            "error" if has_errors else ("warning" if warnings else "classified")
        )
        classified_df = df if not has_errors else None

        logger.info(
            f"Classified '{filename}' → '{best_schema.display_name}' "
            f"(confidence: {best_score:.0%}, matched {len(matched)}/{len(best_schema.signature_columns)} cols)"
        )

        return ClassificationResult(
            original_filename=filename,
            dataset_type=best_schema.dataset_type if not has_errors else None,
            display_name=best_schema.display_name,
            classification_confidence=round(best_score, 4),
            matched_columns=matched,
            missing_required_columns=missing_required,
            validation_status=validation_status,
            validation_warnings=warnings,
            records=len(df),
            dataframe=classified_df,
        )

    # ── Scoring helpers ───────────────────────────────────────────────────────

    def _compute_score(
        self,
        df: pd.DataFrame,
        cols: Set[str],
        schema: DatasetSchema,
    ) -> float:
        sig_set = set(schema.signature_columns)
        req_set = set(schema.required_columns)

        sig_score = len(cols & sig_set) / len(sig_set) if sig_set else 0.0
        req_score = len(cols & req_set) / len(req_set) if req_set else 0.0
        type_score = self._score_types(df, cols, schema)

        return sig_score * 0.70 + req_score * 0.20 + type_score * 0.10

    def _score_types(
        self,
        df: pd.DataFrame,
        cols: Set[str],
        schema: DatasetSchema,
    ) -> float:
        """
        Score data-type and categorical pattern matches.
        Returns 0.5 (neutral) when no columns are available for type checks.
        """
        checks = 0
        passed = 0

        # Numeric dtype checks
        for col in schema.numeric_columns:
            if col in cols:
                checks += 1
                if pd.api.types.is_numeric_dtype(df[col]):
                    passed += 1

        # Date parsability checks (fast — only first 5 non-null values)
        for col in schema.date_columns:
            if col in cols:
                checks += 1
                try:
                    pd.to_datetime(df[col].dropna().head(5), errors="raise")
                    passed += 1
                except Exception:
                    pass

        # Categorical value overlap checks
        for col, expected_vals in schema.categorical_columns.items():
            if col in cols:
                checks += 1
                unique_vals = set(df[col].dropna().astype(str).unique())
                if unique_vals & set(expected_vals):
                    passed += 1

        return passed / checks if checks > 0 else 0.5
