"""
Upload Endpoints
================
Two endpoints are exposed:

POST /data/upload          — Original endpoint (unchanged). Requires exactly
                             three named file fields. Maintains full backward
                             compatibility with the existing frontend and tests.

POST /data/upload-generic  — New generic endpoint. Accepts one or more CSV /
                             XLSX / XLS files with any filename. Automatically
                             classifies, validates, and routes each file to the
                             appropriate analytics pipeline step.
"""

from __future__ import annotations

import io
import json
import os
import shutil
from typing import Any, Dict, List

import pandas as pd
from fastapi import APIRouter, File, HTTPException, UploadFile

from app.core.config import settings
from app.core.logger import get_logger
from app.core.data_pipeline import DataPipeline
from app.analytics.rca_engine import RCAEngine
from app.ai.llm_service import AIInsightEngine
from app.analytics.recommendation_engine import RecommendationEngine
from app.models.schemas import GenericUploadResponse
from app.services.dataset_classifier import DatasetClassifier
from app.services.capability_resolver import CapabilityResolver
from app.services.dynamic_pipeline_executor import DynamicPipelineExecutor

logger = get_logger(__name__)
router = APIRouter()


# ── Shared helpers ────────────────────────────────────────────────────────────

def _save_json(filename: str, data: Any) -> None:
    path = os.path.join(settings.REPORTS_DIR, filename)
    with open(path, "w") as f:
        json.dump(data, f, indent=4)


def _save_raw_dataset(dataset_type: str, df: pd.DataFrame) -> None:
    """Persist a classified DataFrame as a canonical CSV in the raw data directory."""
    raw_path = os.path.join(settings.DATA_RAW_DIR, f"{dataset_type}.csv")
    df.to_csv(raw_path, index=False)
    logger.info(f"Saved raw dataset '{dataset_type}' → {raw_path}")


# ── File-format helpers for generic upload ────────────────────────────────────

_SUPPORTED_EXTENSIONS = {".csv", ".xlsx", ".xls"}

_VALID_MIME_TYPES: Dict[str, List[str]] = {
    ".csv":  ["text/csv", "application/vnd.ms-excel", "text/plain", "application/octet-stream"],
    ".xlsx": ["application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
              "application/octet-stream"],
    ".xls":  ["application/vnd.ms-excel", "application/octet-stream"],
}


def _get_extension(filename: str) -> str:
    return os.path.splitext(filename.lower())[1]


def _read_to_dataframe(content: bytes, filename: str) -> pd.DataFrame:
    """Parse raw file bytes into a Pandas DataFrame based on extension."""
    ext = _get_extension(filename)
    if ext == ".csv":
        return pd.read_csv(io.BytesIO(content))
    elif ext == ".xlsx":
        return pd.read_excel(io.BytesIO(content), engine="openpyxl")
    elif ext == ".xls":
        return pd.read_excel(io.BytesIO(content), engine="xlrd")
    raise ValueError(f"Unsupported file format: {ext}")


def _file_error_result(filename: str, display_name: str, warning: str) -> Dict[str, Any]:
    """Build a standardised error ClassificationResult dict for pre-validation failures."""
    return {
        "original_filename": filename,
        "dataset_type": None,
        "display_name": display_name,
        "classification_confidence": 0.0,
        "matched_columns": [],
        "missing_required_columns": [],
        "validation_status": "error",
        "validation_warnings": [warning],
        "records": 0,
    }


# ════════════════════════════════════════════════════════════════════════════════
# Endpoint 1 — Original Upload (UNCHANGED)
# ════════════════════════════════════════════════════════════════════════════════

@router.post("/upload")
async def upload_datasets(
    trial_summary: UploadFile = File(...),
    site_performance: UploadFile = File(...),
    patient_data: UploadFile = File(...),
):
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
    files = {
        "trial_summary.csv": trial_summary,
        "site_performance.csv": site_performance,
        "patient_data.csv": patient_data,
    }

    logger.info("Received the 3 required datasets for upload.")

    for expected_name, file in files.items():
        if not file.filename.endswith(".csv"):
            raise HTTPException(
                status_code=400,
                detail=f"The uploaded file for {expected_name} must be a CSV.",
            )

        if file.content_type not in ["text/csv", "application/vnd.ms-excel"]:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid MIME type for {expected_name}. Expected CSV.",
            )

        file.file.seek(0, 2)
        file_size = file.file.tell()
        file.file.seek(0)

        if file_size > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail=f"File {expected_name} exceeds the 10MB limit.",
            )

        file_path = os.path.join(settings.DATA_RAW_DIR, expected_name)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

    try:
        pipeline = DataPipeline()
        datasets = pipeline.load_data()
        datasets = pipeline.validation_engine.validate_schema_and_clean(datasets)
        pipeline.validation_engine.validate_relationships(datasets)
        pipeline.validation_engine.validate_business_rules(datasets)
        pipeline.save_validation_report()

        datasets = pipeline.feature_engine.generate_features(datasets)
        pipeline.save_processed_data(datasets)

        analytics_results = pipeline.analytics_engine.generate_full_analysis(datasets)
        _save_json("initial_analytics_summary.json", analytics_results)

        rca_engine = RCAEngine()
        rca_results = rca_engine.analyze(datasets)
        _save_json("rca_results.json", rca_results)

        ai_engine = AIInsightEngine()
        ai_insights = ai_engine.generate_insights(analytics_results, rca_results)
        _save_json("ai_insights.json", ai_insights)

        rec_engine = RecommendationEngine()
        recommendations = rec_engine.generate_recommendations(
            analytics_results, rca_results, ai_insights
        )
        _save_json("recommendations.json", recommendations)

        return {"message": "Files uploaded and analytics pipeline executed successfully."}

    except Exception as e:
        logger.error(f"Error processing upload: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ════════════════════════════════════════════════════════════════════════════════
# Endpoint 2 — Generic Upload (NEW)
# ════════════════════════════════════════════════════════════════════════════════

@router.post("/upload-generic", response_model=GenericUploadResponse)
async def upload_generic(files: List[UploadFile] = File(...)):
    """
    Generic multi-file upload endpoint.

    Accepts one or more CSV / XLSX / XLS files with any filename.
    For each file the system will:
      1. Validate format, MIME type, and file size.
      2. Parse the file into a Pandas DataFrame.
      3. Classify the dataset type by column-signature fingerprinting.
      4. Validate required columns and data quality.
    
    After all files are processed, the system resolves which analytics
    capabilities are available and executes only those pipeline steps.
    Files that fail pre-validation are reported without aborting the batch.
    """
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

    classifier = DatasetClassifier()
    resolver = CapabilityResolver()

    classification_results: List[Dict[str, Any]] = []
    classified_datasets: Dict[str, pd.DataFrame] = {}  # canonical_type → DataFrame

    # ── Per-file processing ───────────────────────────────────────────────────
    for file in files:
        filename = file.filename or "unknown"
        ext = _get_extension(filename)

        # 1. Extension check
        if ext not in _SUPPORTED_EXTENSIONS:
            classification_results.append(_file_error_result(
                filename,
                "Unsupported Format",
                f"Unsupported file format '{ext}'. Accepted formats: CSV, XLSX, XLS.",
            ))
            continue

        # 2. MIME type check (relaxed — browser MIME types vary)
        valid_mimes = _VALID_MIME_TYPES.get(ext, [])
        content_type = file.content_type or ""
        if content_type and content_type not in valid_mimes:
            classification_results.append(_file_error_result(
                filename,
                "Invalid MIME Type",
                f"Unexpected MIME type '{content_type}' for '{filename}'.",
            ))
            continue

        # 3. Read bytes & size check
        content = await file.read()
        if len(content) > MAX_FILE_SIZE:
            size_mb = len(content) / 1024 / 1024
            classification_results.append(_file_error_result(
                filename,
                "File Too Large",
                f"File '{filename}' is {size_mb:.1f} MB — exceeds the 10 MB limit.",
            ))
            continue

        # 4. Parse to DataFrame
        try:
            df = _read_to_dataframe(content, filename)
        except Exception as exc:
            classification_results.append(_file_error_result(
                filename,
                "Corrupted / Unparseable File",
                f"Could not parse '{filename}': {exc}",
            ))
            continue

        # 5. Classify
        result = classifier.classify(df, filename)

        # 6. Duplicate-type guard
        if result.dataset_type and result.dataset_type in classified_datasets:
            result.validation_warnings.append(
                f"Duplicate upload: '{result.display_name}' was already provided "
                "by an earlier file in this batch. This file will be ignored."
            )
            result.validation_status = "warning"
        elif result.dataset_type and result.dataframe is not None:
            classified_datasets[result.dataset_type] = result.dataframe
            _save_raw_dataset(result.dataset_type, result.dataframe)

        classification_results.append({
            "original_filename":         result.original_filename,
            "dataset_type":              result.dataset_type,
            "display_name":              result.display_name,
            "classification_confidence": result.classification_confidence,
            "matched_columns":           result.matched_columns,
            "missing_required_columns":  result.missing_required_columns,
            "validation_status":         result.validation_status,
            "validation_warnings":       result.validation_warnings,
            "records":                   result.records,
        })

    # ── Capability resolution ─────────────────────────────────────────────────
    available_types = set(classified_datasets.keys())
    capability = resolver.resolve(available_types)

    # ── Pipeline execution ────────────────────────────────────────────────────
    if classified_datasets:
        try:
            executor = DynamicPipelineExecutor()
            executor.run(classified_datasets, capability)
            n = len(classified_datasets)
            if capability["full_pipeline_available"]:
                pipeline_status = "success"
                message = "Full analytics pipeline executed successfully with all 3 datasets."
            else:
                pipeline_status = "partial"
                message = (
                    f"Partial pipeline executed with {n} of 3 recognised dataset(s). "
                    "Upload the missing datasets to unlock the full analysis."
                )
        except Exception as exc:
            logger.error(f"Pipeline execution error: {exc}")
            pipeline_status = "failed"
            message = f"Pipeline failed during execution: {exc}"
    else:
        pipeline_status = "failed"
        message = (
            "No recognisable datasets were found. "
            "Please upload valid CSV or Excel files containing clinical trial data."
        )

    return {
        "pipeline_status":        pipeline_status,
        "message":                message,
        "classification_results": classification_results,
        "capability":             capability,
    }
