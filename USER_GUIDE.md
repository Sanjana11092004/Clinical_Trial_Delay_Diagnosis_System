# User Guide

Welcome to the Clinical Trial Delay Diagnosis System. This application helps clinical trial sponsors, managers, and analysts instantly diagnose operational bottlenecks in their trials and receive AI-driven recommendations to fix them.

---

## Application Overview

Upload your raw operational trial data — in any format, with any filename — and the system will automatically classify each file, validate it, determine which analyses are possible, and run the appropriate pipeline steps. Results are displayed instantly on an interactive dashboard.

You do **not** need to rename your files or upload all three datasets at once. The system works with whatever you have and tells you exactly what additional data is needed to unlock further analyses.

---

## Uploading Datasets

### Step-by-Step

1. Navigate to the **Upload Data** tab in the sidebar.
2. **Drag and drop** one or more files onto the upload zone, or click the zone to browse your computer.
3. Accepted formats: **CSV**, **XLSX**, **XLS** — with any filename.
4. Files are listed below the drop zone with their size. Use the **×** button to remove any you do not want to upload.
5. Click **Analyze & Run Pipeline**.
6. The system classifies each file, validates its schema, and runs the analytics pipeline.
7. A detailed results page appears showing the classification outcome for each file and an analytics capability report.
8. If full data is available, click **Go to Dashboard** to view the complete diagnosis.

### Supported File Formats

| Format | Extension |
|---|---|
| Comma-Separated Values | `.csv` |
| Excel Workbook (modern) | `.xlsx` |
| Excel Workbook (legacy) | `.xls` |

Maximum file size: **10 MB per file**.

### File Classification — How it Works

The system identifies each file's dataset type by analysing its **column names and data patterns** — not its filename. You can upload a file named `export_q2_2025.csv` and the system will correctly classify it as a Patient Dataset if it contains the expected columns.

Three dataset types are currently recognised:

| Dataset Type | Key Columns |
|---|---|
| **Patient Dataset** | `Patient_ID`, `Screening_Status`, `Enrollment_Status`, `Failure_Reason`, `Enrollment_Month` |
| **Site Performance Dataset** | `Site_ID`, `Activation_Delay_Days`, `Recruitment_Target`, `Screening_Failure_Rate`, `Dropout_Rate` |
| **Trial Summary Dataset** | `Trial_ID`, `Planned_Enrollment`, `Current_Enrollment`, `Planned_Sites`, `Active_Sites` |

---

## Understanding the Classification Results Page

After clicking **Analyze & Run Pipeline**, a results page is displayed before the dashboard.

### Pipeline Status Banner

A coloured banner at the top indicates the outcome:

| Banner | Meaning |
|---|---|
| 🟢 **Full Pipeline Complete** | All three datasets were recognised and the complete analytics pipeline ran |
| 🟡 **Partial Pipeline Complete** | One or two datasets were recognised; partial analyses are available |
| 🔴 **Pipeline Could Not Run** | No recognisable datasets were found |

### Per-File Classification Cards

Each uploaded file gets its own card showing:

- **Status icon**: ✓ Classified · ⚠ Warning · ✗ Error · ? Unclassified
- **Detected dataset type** and record count
- **Confidence ring**: Percentage confidence of the classification (green ≥ 90 %, blue ≥ 75 %, amber otherwise)
- **Matched columns**: The column names that matched the schema fingerprint (shown as green tags)
- **Missing required columns**: Any mandatory columns absent from the file (shown as red tags)
- **Warnings**: Non-fatal issues such as unexpected data types

### Analytics Capability Report

Below the classification cards, the capability report shows:

- **Available Analyses** — green checkmarks: what the system can compute with your data
- **Unavailable Analyses** — grey items: what requires additional data
- **Dataset Not Available cards** — one card per missing dataset, explaining:
  - What the dataset provides
  - Which specific analyses uploading it would unlock

**Example — Patient Dataset only uploaded:**

```
✓ Available:   Enrollment Trend, Screening Failure, Patient Demographics
✗ Unavailable: Site Performance, Activation Delay, RCA Engine, AI Insight Engine, …

🔒 Site Performance Dataset — Not Uploaded
   Uploading this dataset will unlock: Site Performance, Activation Delay,
   Country Comparison, RCA Engine.

🔒 Trial Summary Dataset — Not Uploaded
   Uploading this dataset will unlock: Overall Trial KPIs, Full Trial Diagnosis.
```

---

## Partial vs. Full Analysis

### Partial Analysis (fewer than three datasets)

Upload whatever data you have. The system will run every analytics module it can:

| Datasets Uploaded | Available Analyses |
|---|---|
| Patient only | Enrollment Trend, Screening Failure, Patient Demographics |
| Site Performance only | Site Performance, Activation Delay, Country Comparison, RCA Engine |
| Patient + Site | All above + AI Insight Engine, Recommendation Engine |
| All three | Complete pipeline — all 11 analytics modules |

Dashboard sections that require missing data display empty states rather than errors.

### Full Analysis (all three datasets)

When all three datasets are successfully classified, the complete pipeline runs:
- Validation and feature engineering
- All KPIs and analytics
- Root cause analysis
- AI executive summary (via Groq LLaMA)
- Prioritized recommendations

---

## Understanding the Dashboard

### Dashboard Overview
High-level KPI cards (Total Enrollment, Average Activation Delay, Screening Failure Rate) with colour-coded severity indicators. The AI executive summary card provides a one-paragraph narrative for stakeholder communications.

### Analytics
Deep-dive charts showing enrollment trends over time, country-level comparison, top and bottom performing sites, and screening failure breakdowns.

### Root Cause Analysis (RCA)
Deterministic issues detected from the data, organized by:
- **Category** (e.g., Site Activation, Recruitment)
- **Root Cause** — the specific failure
- **Severity** — High, Medium, or Low
- **Evidence** — the metric that triggered the alert (e.g., "Screening failure rate is 25 %, exceeding the 15 % threshold")
- **Affected Sites / Countries**

### AI Insights
The Groq LLaMA model reads the RCA and analytics data to produce an executive-friendly summary. Use this tab to copy narrative content into emails or stakeholder presentations.

### Recommendations
A prescriptive list of corrective actions. For every identified root cause, this tab provides a timeline-bound (Immediate / Short-term / Long-term) action plan with expected business impact.

---

## Common Errors & Troubleshooting

| Error / Symptom | Resolution |
|---|---|
| `"No matching schema found"` for your file | Verify your column headers match the expected names in the Recognised Dataset Types table. Column names are case-sensitive. |
| Low confidence score (e.g., 45%) | Your file contains some but not enough matching columns. Add more of the expected signature columns. |
| `"Missing required columns"` | The dataset type was identified but a mandatory column is absent. Add the listed column to your file. |
| `"File exceeds the 10MB limit"` | The system enforces a hard 10 MB per-file limit. Use a smaller extract or split the file. |
| `"Unsupported file format"` | Only `.csv`, `.xlsx`, and `.xls` are accepted. |
| Dashboard sections appear empty | Expected when partial data is uploaded. Upload the missing datasets to unlock those sections. |
| Dashboard shows `"Upload datasets first"` | No pipeline has run yet. Upload at least one recognisable file. |
| Backend `500` error during AI step | Your `GROQ_API_KEY` in `backend/.env` is missing or invalid. |
| Dashboard loads indefinitely | Ensure the FastAPI backend is running on port 8000. |

---

## Best Practices

- **Column naming**: Ensure your file headers exactly match the expected column names (including underscores and capitalisation).
- **Upload order**: You may upload all three files in a single batch or in separate sessions. Each new upload replaces the previous reports.
- **Incremental uploads**: Start with the data you have. The system tells you what additional datasets would unlock more analyses.
- **Refresh behaviour**: After uploading, the dashboard automatically fetches the latest state. Manual browser refresh is not required.
- **Exporting**: The dashboard is fully responsive and print-friendly. Use your browser's print-to-PDF function to generate reports.
