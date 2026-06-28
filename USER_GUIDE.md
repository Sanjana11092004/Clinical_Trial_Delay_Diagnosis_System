# User Guide

Welcome to the Clinical Trial Delay Diagnosis System. This application is designed to help clinical trial sponsors, managers, and analysts instantly diagnose operational bottlenecks in their clinical trials and receive AI-driven recommendations to fix them.

## Application Overview
This system takes your raw operational trial data (CSV files), processes it through a strict analytical pipeline, and presents the findings in a highly interactive, easy-to-read dashboard. 

## Uploading Datasets
To begin using the application, you must upload three specific datasets. 
1. Navigate to the **Upload Data** tab in the sidebar.
2. Ensure your files are in `.csv` format and do not exceed 10MB each.
3. You need the following three files:
   - **Trial Summary**: Contains general information about the trial phases and targets.
   - **Site Performance**: Contains activation dates and enrollment figures for individual trial sites.
   - **Patient Data**: Contains granular patient-level data (screening, randomization, dropouts).
4. Select the respective files and click **Upload Datasets**.
5. The system will take a few seconds to run the data through the analytics engine, the root cause analysis engine, and the Groq AI engine.
6. Upon success, you will be automatically redirected to the Dashboard.

## Understanding the Dashboard

### Dashboard Overview
The home page provides a 10,000-foot view of your clinical trial. You will see high-level KPI cards (e.g., Total Enrollment, Average Activation Delay, Screening Failure Rate). Color-coded indicators will immediately alert you to severe bottlenecks.

### Analytics
Navigate to the **Analytics** tab to view deep-dive charts powered by Recharts.
Here you can compare recruitment speeds across different countries, view enrollment timelines, and identify the top and bottom performing sites mathematically.

### Root Cause Analysis (RCA)
The **Root Cause Analysis** tab displays the deterministic issues detected by the system.
Rather than guessing what went wrong, this tab explicitly states:
- **Category**: (e.g., Recruitment, Site Activation)
- **Root Cause**: What exactly failed.
- **Severity**: High, Medium, or Low.
- **Evidence**: The raw metric that triggered this alert (e.g., "Screening failure rate is 25%, exceeding the 15% threshold").

### AI Insights
The **AI Insights** tab leverages a Large Language Model (Groq LLaMA) to read the RCA and Analytics data and produce an executive-friendly summary. Use this tab when you need to copy-paste a narrative summary into an email or a presentation for stakeholders.

### Recommendations
The **Recommendations** tab provides a prescriptive list of corrective actions. For every root cause identified, this tab gives you a timeline-bound (Immediate, Short-term, Long-term) action plan to get the trial back on track.

## Common Errors & Troubleshooting

- **"File exceeds the 10MB limit"**: The system enforces a hard limit of 10MB per CSV to prevent memory overload. Please truncate your synthetic data or split it.
- **"Invalid MIME type"**: You attempted to upload an Excel file (`.xlsx`) or a text file (`.txt`). Please strictly upload `.csv` files.
- **"Missing Required Fields"**: You forgot to select one of the three required datasets before clicking upload. All three are mandatory.
- **Dashboard shows empty data or loading infinitely**: The backend server might be down. Please ensure the Python FastAPI backend is running on port 8000.

## Best Practices
- **Data Cleanliness**: Ensure your CSV headers exactly match the expected schema.
- **Refresh Behavior**: If you upload new datasets, the dashboard will automatically fetch the latest analytical state. You do not need to refresh your browser manually.
- **Exporting**: While PDF export is not native to the UI, the dashboard is fully responsive. You can print the webpage to PDF using your browser for reports.
