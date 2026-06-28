import pandas as pd
import os
import json
from typing import Dict
from app.core.config import settings
from app.core.logger import get_logger
from app.services.validation_engine import ValidationEngine
from app.services.feature_engineering import FeatureEngineering
from app.analytics.analytics_engine import AnalyticsEngine

logger = get_logger(__name__)

class DataPipeline:
    def __init__(self):
        self.raw_dir = settings.DATA_RAW_DIR
        self.processed_dir = settings.DATA_PROCESSED_DIR
        self.reports_dir = settings.REPORTS_DIR
        self.validation_engine = ValidationEngine()
        self.feature_engine = FeatureEngineering()
        self.analytics_engine = AnalyticsEngine()
        
    def load_data(self) -> Dict[str, pd.DataFrame]:
        datasets = {}
        for filename in os.listdir(self.raw_dir):
            if filename.endswith(".csv"):
                file_path = os.path.join(self.raw_dir, filename)
                df = pd.read_csv(file_path)
                datasets[filename.replace(".csv", "")] = df
                logger.info(f"Loaded {filename} with shape {df.shape}")
        return datasets

    def save_validation_report(self):
        report = self.validation_engine.get_report()
        report_path = os.path.join(self.reports_dir, "validation_report.json")
        with open(report_path, "w") as f:
            json.dump(report, f, indent=4)
        logger.info(f"Validation report saved to {report_path}")

    def save_processed_data(self, datasets: Dict[str, pd.DataFrame]):
        for name, df in datasets.items():
            output_path = os.path.join(self.processed_dir, f"{name}_processed.csv")
            df.to_csv(output_path, index=False)
            logger.info(f"Saved processed {name} to {output_path}")

    def run(self):
        logger.info("Starting Data Pipeline execution.")
        
        # 1. Load Data
        datasets = self.load_data()
        if not datasets:
            logger.error("No datasets found in raw directory.")
            return

        # 2. Validation & Cleaning
        logger.info("Running schema validation and cleaning...")
        datasets = self.validation_engine.validate_schema_and_clean(datasets)
        
        logger.info("Running relationship validation...")
        self.validation_engine.validate_relationships(datasets)
        
        logger.info("Running business rule validation...")
        self.validation_engine.validate_business_rules(datasets)
        
        self.save_validation_report()

        # 3. Feature Engineering
        logger.info("Running feature engineering...")
        datasets = self.feature_engine.generate_features(datasets)
        
        # 4. Save Processed Data
        self.save_processed_data(datasets)
        
        # Optional: Test Analytics Engine
        logger.info("Testing Analytics Engine extraction...")
        analysis_results = self.analytics_engine.generate_full_analysis(datasets)
        analysis_path = os.path.join(self.reports_dir, "initial_analytics_summary.json")
        with open(analysis_path, "w") as f:
            json.dump(analysis_results, f, indent=4)
            
        logger.info("Data Pipeline execution completed successfully.")

if __name__ == "__main__":
    import sys
    sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../")))
    pipeline = DataPipeline()
    pipeline.run()
