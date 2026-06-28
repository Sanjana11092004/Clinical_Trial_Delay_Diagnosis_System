import os

class Settings:
    BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../"))
    DATA_RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
    DATA_PROCESSED_DIR = os.path.join(BASE_DIR, "data", "processed")
    REPORTS_DIR = os.path.join(BASE_DIR, "documentation", "reports")
    
    # Ensure directories exist
    os.makedirs(DATA_RAW_DIR, exist_ok=True)
    os.makedirs(DATA_PROCESSED_DIR, exist_ok=True)
    os.makedirs(REPORTS_DIR, exist_ok=True)

    # Validation thresholds and settings
    MAX_SCREENING_FAILURE_RATE = 1.0
    MIN_SCREENING_FAILURE_RATE = 0.0
    MAX_DROPOUT_RATE = 1.0
    MIN_DROPOUT_RATE = 0.0

settings = Settings()
