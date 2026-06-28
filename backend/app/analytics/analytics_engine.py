import pandas as pd
from typing import Dict, Any
from app.core.logger import get_logger

logger = get_logger(__name__)

class AnalyticsEngine:
    def __init__(self):
        pass

    def calculate_kpis(self, datasets: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
        logger.info("Calculating KPIs...")
        site_df = datasets.get('site_performance')
        trial_df = datasets.get('trial_summary')
        
        kpis = {}
        if trial_df is not None and not trial_df.empty:
            kpis['total_planned_enrollment'] = int(trial_df['Planned_Enrollment'].iloc[0])
            kpis['current_enrollment'] = int(trial_df['Current_Enrollment'].iloc[0])
            kpis['enrollment_completion_pct'] = float(trial_df['Enrollment_Completion_Pct'].iloc[0])
            
        if site_df is not None and not site_df.empty:
            kpis['active_sites'] = int(len(site_df[site_df['Site_Status'] == 'Active']))
            kpis['average_activation_delay'] = float(site_df['Activation_Delay_Days'].mean())
            kpis['average_screening_failure_rate'] = float(site_df['Screening_Failure_Rate'].mean())
            
        return kpis

    def site_performance_analysis(self, datasets: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
        site_df = datasets.get('site_performance')
        if site_df is None or site_df.empty: return {}
        
        perf = site_df.groupby('Site_Performance_Category').size().to_dict()
        top_sites = site_df.nlargest(3, 'Actual_Enrollment')[['Site_Name', 'Actual_Enrollment']].to_dict(orient='records')
        bottom_sites = site_df.nsmallest(3, 'Actual_Enrollment')[['Site_Name', 'Actual_Enrollment']].to_dict(orient='records')
        
        return {
            "performance_distribution": perf,
            "top_sites": top_sites,
            "bottom_sites": bottom_sites
        }

    def country_comparison(self, datasets: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
        site_df = datasets.get('site_performance')
        if site_df is None or site_df.empty: return {}
        
        country_stats = site_df.groupby('Country').agg({
            'Actual_Enrollment': 'sum',
            'Screen_Failures': 'sum',
            'Activation_Delay_Days': 'mean'
        }).reset_index().to_dict(orient='records')
        
        return {"country_stats": country_stats}

    def enrollment_trend_analysis(self, datasets: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
        patient_df = datasets.get('patient_data')
        if patient_df is None or patient_df.empty: return {}
        
        trend = patient_df[patient_df['Enrollment_Status'] == 'Enrolled']
        trend = trend.groupby('Enrollment_Month').size().to_dict()
        return {"enrollment_trend": trend}

    def screening_failure_analysis(self, datasets: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
        patient_df = datasets.get('patient_data')
        if patient_df is None or patient_df.empty: return {}
        
        failures = patient_df[patient_df['Screening_Status'] == 'Screen Failure']
        reasons = failures.groupby('Failure_Reason').size().sort_values(ascending=False).to_dict()
        return {"screening_failure_reasons": reasons}

    def generate_full_analysis(self, datasets: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
        logger.info("Generating full analysis...")
        return {
            "kpis": self.calculate_kpis(datasets),
            "site_performance": self.site_performance_analysis(datasets),
            "country_comparison": self.country_comparison(datasets),
            "enrollment_trend": self.enrollment_trend_analysis(datasets),
            "screening_failure": self.screening_failure_analysis(datasets)
        }
