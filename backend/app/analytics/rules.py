class RCARules:
    # Site Activation thresholds
    ACTIVATION_DELAY_SEVERE_DAYS = 30
    ACTIVATION_DELAY_MODERATE_DAYS = 14
    
    # Recruitment thresholds
    RECRUITMENT_UNDERPERFORMING_PCT = 0.5
    RECRUITMENT_AT_RISK_PCT = 0.8
    
    # Screening Issues
    HIGH_SCREENING_FAILURE_RATE = 0.4
    MODERATE_SCREENING_FAILURE_RATE = 0.25
    
    # Patient Retention
    HIGH_DROPOUT_RATE = 0.1
    
    # Country/Regional
    LOW_COUNTRY_CONTRIBUTION_PCT = 0.05
    
    # Operational Capacity
    LOW_STAFF_AVAILABILITY = "Low"
    INEXPERIENCED_INVESTIGATOR = "Junior"
