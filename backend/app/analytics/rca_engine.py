import pandas as pd
from typing import Dict, List, Any
from app.analytics.rules import RCARules
from app.core.logger import get_logger

logger = get_logger(__name__)

class RCAEngine:
    def __init__(self):
        self.rules = RCARules()

    def analyze(self, datasets: Dict[str, pd.DataFrame]) -> List[Dict[str, Any]]:
        logger.info("Starting Root Cause Analysis (RCA)...")
        site_df = datasets.get('site_performance')
        patient_df = datasets.get('patient_data')
        
        if site_df is None or site_df.empty:
            logger.warning("No site_performance data available for RCA.")
            return []

        causes = []
        
        causes.extend(self._analyze_activation(site_df))
        causes.extend(self._analyze_recruitment(site_df))
        causes.extend(self._analyze_screening(site_df))
        causes.extend(self._analyze_retention(site_df))
        causes.extend(self._analyze_operational(site_df))
        
        # Sort by Severity
        severity_map = {"High": 3, "Medium": 2, "Low": 1}
        causes.sort(key=lambda x: severity_map.get(x["Severity"], 0), reverse=True)
        
        logger.info(f"RCA completed. Found {len(causes)} root causes.")
        return causes

    def _analyze_activation(self, site_df: pd.DataFrame) -> List[Dict[str, Any]]:
        causes = []
        severe_sites = site_df[site_df['Activation_Delay_Days'] >= self.rules.ACTIVATION_DELAY_SEVERE_DAYS]
        
        if not severe_sites.empty:
            avg_delay = float(severe_sites['Activation_Delay_Days'].mean())
            causes.append({
                "Category": "Site Activation Issues",
                "Root Cause": "Severe Site Activation Delays",
                "Severity": "High",
                "Confidence Score": 0.9,
                "Supporting Metrics": {"average_delay_days": avg_delay, "impacted_sites_count": len(severe_sites)},
                "Supporting Evidence": f"{len(severe_sites)} sites experienced activation delays of 30+ days.",
                "Affected Sites/Countries": {
                    "sites": severe_sites['Site_ID'].tolist(),
                    "countries": list(set(severe_sites['Country'].tolist()))
                }
            })
        return causes

    def _analyze_recruitment(self, site_df: pd.DataFrame) -> List[Dict[str, Any]]:
        causes = []
        underperforming = site_df[site_df['Target_Achievement_Pct'] <= self.rules.RECRUITMENT_UNDERPERFORMING_PCT]
        
        if not underperforming.empty:
            causes.append({
                "Category": "Recruitment Issues",
                "Root Cause": "Chronic Under-enrollment",
                "Severity": "High",
                "Confidence Score": 0.85,
                "Supporting Metrics": {"underperforming_sites_count": len(underperforming)},
                "Supporting Evidence": f"{len(underperforming)} sites failed to achieve 50% of their recruitment targets.",
                "Affected Sites/Countries": {
                    "sites": underperforming['Site_ID'].tolist(),
                    "countries": list(set(underperforming['Country'].tolist()))
                }
            })
        return causes

    def _analyze_screening(self, site_df: pd.DataFrame) -> List[Dict[str, Any]]:
        causes = []
        high_fail = site_df[site_df['Screening_Failure_Rate'] >= self.rules.HIGH_SCREENING_FAILURE_RATE]
        
        if not high_fail.empty:
            avg_fail_rate = float(high_fail['Screening_Failure_Rate'].mean())
            causes.append({
                "Category": "Screening Issues",
                "Root Cause": "High Screening Failure Rate",
                "Severity": "High",
                "Confidence Score": 0.95,
                "Supporting Metrics": {"avg_screening_failure_rate": avg_fail_rate},
                "Supporting Evidence": f"{len(high_fail)} sites have a screening failure rate >= 40%.",
                "Affected Sites/Countries": {
                    "sites": high_fail['Site_ID'].tolist(),
                    "countries": list(set(high_fail['Country'].tolist()))
                }
            })
        return causes

    def _analyze_retention(self, site_df: pd.DataFrame) -> List[Dict[str, Any]]:
        causes = []
        high_dropout = site_df[site_df['Dropout_Rate'] >= self.rules.HIGH_DROPOUT_RATE]
        
        if not high_dropout.empty:
            avg_drop = float(high_dropout['Dropout_Rate'].mean())
            causes.append({
                "Category": "Patient Retention Issues",
                "Root Cause": "High Dropout Rate",
                "Severity": "Medium",
                "Confidence Score": 0.8,
                "Supporting Metrics": {"avg_dropout_rate": avg_drop},
                "Supporting Evidence": f"{len(high_dropout)} sites have a dropout rate >= 10%.",
                "Affected Sites/Countries": {
                    "sites": high_dropout['Site_ID'].tolist(),
                    "countries": list(set(high_dropout['Country'].tolist()))
                }
            })
        return causes

    def _analyze_operational(self, site_df: pd.DataFrame) -> List[Dict[str, Any]]:
        causes = []
        op_issues = site_df[(site_df['Staff_Availability'] == self.rules.LOW_STAFF_AVAILABILITY) | 
                            (site_df['Investigator_Experience'] == self.rules.INEXPERIENCED_INVESTIGATOR)]
        
        if not op_issues.empty:
            causes.append({
                "Category": "Operational Capacity",
                "Root Cause": "Low Staffing or Junior Investigators",
                "Severity": "Medium",
                "Confidence Score": 0.75,
                "Supporting Metrics": {"affected_sites_count": len(op_issues)},
                "Supporting Evidence": f"{len(op_issues)} sites flagged for low staff availability or junior investigators.",
                "Affected Sites/Countries": {
                    "sites": op_issues['Site_ID'].tolist(),
                    "countries": list(set(op_issues['Country'].tolist()))
                }
            })
        return causes
