import pandas as pd
from typing import Dict, List, Any
from app.core.logger import get_logger
from app.core.config import settings

logger = get_logger(__name__)

class ValidationEngine:
    def __init__(self):
        self.report = {
            "files_processed": [],
            "total_records": 0,
            "duplicate_records_removed": 0,
            "missing_values_handled": 0,
            "invalid_data_detected": [],
            "business_rule_violations": [],
            "relationship_validation_status": "Pending"
        }

    def validate_schema_and_clean(self, datasets: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
        cleaned_datasets = {}
        for name, df in datasets.items():
            self.report["files_processed"].append(name)
            self.report["total_records"] += len(df)
            
            # Duplicates
            initial_len = len(df)
            df = df.drop_duplicates()
            self.report["duplicate_records_removed"] += (initial_len - len(df))
            
            # Missing values and types
            for col in df.columns:
                missing = int(df[col].isnull().sum())
                if missing > 0:
                    self.report["missing_values_handled"] += missing
                    if df[col].dtype == 'object':
                        df[col] = df[col].fillna("Unknown" if 'Reason' not in col else "N/A")
                    else:
                        df[col] = df[col].fillna(0)
                        
            # Date format validation
            date_cols = [c for c in df.columns if 'Date' in c]
            for date_col in date_cols:
                try:
                    df[date_col] = pd.to_datetime(df[date_col], errors='raise')
                except Exception as e:
                    self.report["invalid_data_detected"].append(f"Invalid date format in {name}.{date_col}")
                    df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
            
            # Primary Key validation
            pk_map = {"patient_data": "Patient_ID", "site_performance": "Site_ID", "trial_summary": "Trial_ID"}
            pk = pk_map.get(name)
            if pk and pk in df.columns:
                if df[pk].isnull().any():
                    self.report["invalid_data_detected"].append(f"Missing Primary Key in {name}.{pk}")
                if df[pk].duplicated().any():
                    self.report["invalid_data_detected"].append(f"Duplicate Primary Key in {name}.{pk}")
            
            cleaned_datasets[name] = df
        return cleaned_datasets

    def validate_relationships(self, datasets: Dict[str, pd.DataFrame]):
        patient_df = datasets.get('patient_data')
        site_df = datasets.get('site_performance')
        
        status = "Passed"
        if patient_df is not None and site_df is not None:
            invalid_sites = patient_df[~patient_df['Site_ID'].isin(site_df['Site_ID'])]
            if not invalid_sites.empty:
                status = "Failed"
                self.report["invalid_data_detected"].append(f"{len(invalid_sites)} patients have invalid Site_IDs.")
        self.report["relationship_validation_status"] = status
        logger.info(f"Relationship validation: {status}")

    def validate_business_rules(self, datasets: Dict[str, pd.DataFrame]):
        site_df = datasets.get('site_performance')
        trial_df = datasets.get('trial_summary')
        
        if site_df is not None:
            # Actual_Enrollment <= Recruitment_Target
            violations = site_df[site_df['Actual_Enrollment'] > site_df['Recruitment_Target']]
            if not violations.empty:
                self.report["business_rule_violations"].append("Actual_Enrollment > Recruitment_Target found in site_performance.")
                
            # Eligible_Patients <= Screened_Patients
            violations = site_df[site_df['Eligible_Patients'] > site_df['Screened_Patients']]
            if not violations.empty:
                self.report["business_rule_violations"].append("Eligible_Patients > Screened_Patients found in site_performance.")
                
            # Screen_Failures = Screened_Patients - Eligible_Patients
            mismatch = site_df[site_df['Screen_Failures'] != (site_df['Screened_Patients'] - site_df['Eligible_Patients'])]
            if not mismatch.empty:
                self.report["business_rule_violations"].append("Screen_Failures formula mismatch in site_performance.")
                
            # Activation_Delay_Days >= 0
            if (site_df['Activation_Delay_Days'] < 0).any():
                self.report["business_rule_violations"].append("Negative Activation_Delay_Days found.")
                
            # Rates between 0 and 1
            if not site_df['Dropout_Rate'].between(settings.MIN_DROPOUT_RATE, settings.MAX_DROPOUT_RATE).all():
                self.report["business_rule_violations"].append("Dropout_Rate out of bounds [0,1].")
            if not site_df['Screening_Failure_Rate'].between(settings.MIN_SCREENING_FAILURE_RATE, settings.MAX_SCREENING_FAILURE_RATE).all():
                self.report["business_rule_violations"].append("Screening_Failure_Rate out of bounds [0,1].")
                
            # Cross-file validation
            if trial_df is not None:
                total_actual = site_df['Actual_Enrollment'].sum()
                trial_actual = trial_df['Current_Enrollment'].iloc[0]
                if total_actual != trial_actual:
                    self.report["business_rule_violations"].append(f"Current_Enrollment mismatch: Trial sum ({trial_actual}) != Site sum ({total_actual}).")
                
                active_sites = len(site_df[site_df['Site_Status'] == 'Active'])
                planned_sites = trial_df['Planned_Sites'].iloc[0]
                if active_sites > planned_sites:
                    self.report["business_rule_violations"].append("Active_Sites > Planned_Sites.")

    def get_report(self) -> Dict[str, Any]:
        import datetime
        self.report["timestamp"] = datetime.datetime.now().isoformat()
        return self.report
