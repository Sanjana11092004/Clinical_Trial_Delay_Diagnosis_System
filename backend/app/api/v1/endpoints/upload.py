import os
import json
import shutil
from fastapi import APIRouter, UploadFile, File, HTTPException
from typing import List
from app.core.config import settings
from app.core.logger import get_logger
from app.core.data_pipeline import DataPipeline
from app.analytics.rca_engine import RCAEngine
from app.ai.llm_service import AIInsightEngine
from app.analytics.recommendation_engine import RecommendationEngine

logger = get_logger(__name__)
router = APIRouter()

def _save_json(filename: str, data: dict | list):
    path = os.path.join(settings.REPORTS_DIR, filename)
    with open(path, "w") as f:
        json.dump(data, f, indent=4)

@router.post("/upload")
async def upload_datasets(
    trial_summary: UploadFile = File(...),
    site_performance: UploadFile = File(...),
    patient_data: UploadFile = File(...)
):
    MAX_FILE_SIZE = 10 * 1024 * 1024 # 10MB
    files = {
        "trial_summary.csv": trial_summary,
        "site_performance.csv": site_performance,
        "patient_data.csv": patient_data
    }
    
    logger.info("Received the 3 required datasets for upload.")
    
    # Save files to raw dir
    for expected_name, file in files.items():
        if not file.filename.endswith('.csv'):
            raise HTTPException(status_code=400, detail=f"The uploaded file for {expected_name} must be a CSV.")
            
        if file.content_type not in ["text/csv", "application/vnd.ms-excel"]:
            raise HTTPException(status_code=400, detail=f"Invalid MIME type for {expected_name}. Expected CSV.")
            
        # Validate size by seeking to the end
        file.file.seek(0, 2)
        file_size = file.file.tell()
        file.file.seek(0)
        
        if file_size > MAX_FILE_SIZE:
            raise HTTPException(status_code=413, detail=f"File {expected_name} exceeds the 10MB limit.")
            
        # Save using the expected filename so the pipeline can process it reliably
        file_path = os.path.join(settings.DATA_RAW_DIR, expected_name)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
    try:
        # 1. Run Data Pipeline (Validation, Features, Analytics)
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
        
        # 2. Run RCA Engine
        rca_engine = RCAEngine()
        rca_results = rca_engine.analyze(datasets)
        _save_json("rca_results.json", rca_results)
        
        # 3. Run AI Insight Engine
        ai_engine = AIInsightEngine()
        ai_insights = ai_engine.generate_insights(analytics_results, rca_results)
        _save_json("ai_insights.json", ai_insights)
        
        # 4. Run Recommendation Engine
        rec_engine = RecommendationEngine()
        recommendations = rec_engine.generate_recommendations(analytics_results, rca_results, ai_insights)
        _save_json("recommendations.json", recommendations)
        
        return {"message": "Files uploaded and analytics pipeline executed successfully."}
        
    except Exception as e:
        logger.error(f"Error processing upload: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
