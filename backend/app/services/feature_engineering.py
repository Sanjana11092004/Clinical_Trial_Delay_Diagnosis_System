import pandas as pd
from typing import Dict
from app.core.logger import get_logger

logger = get_logger(__name__)

class FeatureEngineering:
    def __init__(self):
        pass

    def generate_features(self, datasets: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
        logger.info("Starting feature engineering...")
        site_df = datasets.get('site_performance')
        trial_df = datasets.get('trial_summary')
        
        if site_df is not None:
            site_df = site_df.copy()
            
            # Site Target Achievement %
            site_df['Target_Achievement_Pct'] = (site_df['Actual_Enrollment'] / site_df['Recruitment_Target']).fillna(0)
            
            # Screening Success Rate
            site_df['Screening_Success_Rate'] = (site_df['Eligible_Patients'] / site_df['Screened_Patients']).fillna(0)
            
            # Activation Delay Category
            def categorize_delay(days):
                if days <= 0: return "On Time"
                elif days <= 14: return "Minor Delay"
                elif days <= 30: return "Moderate Delay"
                else: return "Severe Delay"
                
            site_df['Activation_Delay_Category'] = site_df['Activation_Delay_Days'].apply(categorize_delay)
            
            # Site Performance Category
            def categorize_performance(achieved):
                if achieved >= 1.0: return "Overperforming"
                elif achieved >= 0.8: return "On Track"
                elif achieved >= 0.5: return "At Risk"
                else: return "Underperforming"
                
            site_df['Site_Performance_Category'] = site_df['Target_Achievement_Pct'].apply(categorize_performance)
            
            # Country Contribution % (requires total actual enrollment)
            total_enrollment = site_df['Actual_Enrollment'].sum()
            if total_enrollment > 0:
                country_totals = site_df.groupby('Country')['Actual_Enrollment'].transform('sum')
                site_df['Country_Contribution_Pct'] = country_totals / total_enrollment
            else:
                site_df['Country_Contribution_Pct'] = 0.0
                
            datasets['site_performance'] = site_df
            logger.info("Added derived features to site_performance.")
            
        if trial_df is not None:
            trial_df = trial_df.copy()
            # Enrollment Completion %
            trial_df['Enrollment_Completion_Pct'] = (trial_df['Current_Enrollment'] / trial_df['Planned_Enrollment']).fillna(0)
            datasets['trial_summary'] = trial_df
            logger.info("Added derived features to trial_summary.")
            
        return datasets
