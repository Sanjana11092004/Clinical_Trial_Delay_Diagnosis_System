# Clinical Trial Delay Diagnosis System

An end-to-end AI-powered platform that ingests any clinical trial operational data files, automatically classifies and validates each dataset, dynamically executes the analytics pipeline based on what is available, identifies root causes of enrollment and site activation delays, generates AI-assisted business insights, and recommends prioritized corrective actions.

## Overview

Clinical trials frequently experience delays due to slow patient enrollment, site activation issues, or operational bottlenecks. Sponsors often lack a single intelligent system that can interpret heterogeneous operational data, identify underlying causes, and provide evidence-based corrective actions. This application bridges that gap by combining a generic, schema-aware upload system with rule-based analytics and Large Language Model (LLM) intelligence.

## Problem Statement

Sponsors receive massive amounts of operational data — often across multiple files, formats, and naming conventions — but struggle to extract actionable insights. Without a unified system, diagnosing trial delays is manual, error-prone, and time-consuming.

## Objectives

- Accept any clinical trial dataset file (CSV, XLS, XLSX) regardless of filename.
- Automatically classify uploaded files by schema and column signatures.
- Validate each dataset and report structural issues with per-column detail.
- Execute only the analytics steps whose required data is available.
- Detect root causes behind trial delays using deterministic business rules.
- Leverage AI (Groq LLM) to generate business-friendly explanations.
- Provide targeted, actionable recommendations to mitigate delays.
- Display everything in an enterprise-grade React dashboard.

## Key Features

| Feature | Description |
|---|---|
| **Generic File Upload** | Upload one or more CSV / XLS / XLSX files with any filename |
| **Automatic Dataset Classification** | Column-signature fingerprinting classifies each file into a known dataset type at ≥ 75% confidence |
| **Confidence Scoring** | Each classification carries a 0–100 % confidence score with matched and missing columns listed |
| **Dataset Validation** | Per-dataset checks for required columns, data types, duplicates, primary keys, and business rules |
| **Dynamic Analytics Execution** | Only the pipeline modules whose required datasets are available are executed |
| **Intelligent Capability Detection** | The system reports exactly which analyses are available, which are locked, and what to upload to unlock them |
| **Partial Analysis Support** | Uploading only a patient dataset runs patient-level analytics without crashing on missing site/trial data |
| **Full Pipeline** | All three datasets trigger the complete pipeline: Analytics → RCA → AI Insights → Recommendations |
| **AI Insight Engine** | Groq LLaMA translates deterministic RCA outputs into executive-friendly narrative summaries |
| **Recommendation Engine** | Generates prioritized, timeline-bound corrective actions mapped to each root cause |
| **React Dashboard** | Context-cached, zero-latency rendering across five dedicated view pages |

## System Workflow

```
User uploads files (any name, CSV/XLS/XLSX)
        │
        ▼
[1] Generic Upload Layer          ← validates format, MIME, size (per file)
        │
        ▼
[2] Dataset Classifier            ← fingerprints each file by column schema (≥ 75% confidence)
        │
        ▼
[3] Dataset Validator             ← checks required columns, types, PKs, business rules
        │
        ▼
[4] Capability Resolver           ← determines which analyses can execute
        │
        ▼
[5] Dynamic Pipeline Executor     ← runs only feasible engines
     ├── Validation & Feature Engineering  (always)
     ├── Analytics Engine                  (always; empty-safe per section)
     ├── RCA Engine                        (requires site_performance)
     ├── AI Insight Engine                 (requires site_performance + patient_data)
     └── Recommendation Engine             (requires RCA results)
        │
        ▼
[6] JSON Report Storage           ← pre-computed reports written to documentation/reports/
        │
        ▼
[7] React Dashboard               ← fetches reports via GET /dashboard/overview
```

## Technology Stack

| Layer | Technology |
|---|---|
| **Backend** | Python 3.10+, FastAPI, Pydantic, Pandas |
| **Excel support** | openpyxl (XLSX), xlrd (XLS) |
| **AI** | Groq API (LLaMA 3.3 70B) |
| **Frontend** | React 19, TypeScript, Vite, Tailwind CSS v3, shadcn/ui, Recharts |
| **Testing** | Pytest (54 tests, 100% pass rate) |

## Project Architecture

```mermaid
graph TD
    A["User uploads files\n(any name, CSV/XLS/XLSX)"] --> B["Generic Upload Layer\n/api/v1/data/upload-generic"]
    B --> C["Dataset Classifier\ndataset_classifier.py"]
    C --> D["Capability Resolver\ncapability_resolver.py"]
    D --> E["Dynamic Pipeline Executor\ndynamic_pipeline_executor.py"]
    E --> F["Validation & Feature Engineering"]
    F --> G["Analytics Engine"]
    G --> H["RCA Engine\n(if site_performance present)"]
    H --> I["Groq AI Insight Engine\n(if site + patient present)"]
    I --> J["Recommendation Engine\n(if RCA results present)"]
    J --> K["Local JSON Reports"]
    K --> L["React Dashboard\nGET /dashboard/overview"]

    style C fill:#3b82f6,color:#fff
    style D fill:#8b5cf6,color:#fff
    style E fill:#10b981,color:#fff
```

## Generic Dataset Upload System

The upload system accepts any number of files in any supported format and classifies each automatically — filenames are irrelevant.

### Supported File Formats

| Format | Extension | Notes |
|---|---|---|
| Comma-Separated Values | `.csv` | Primary format |
| Excel Workbook (modern) | `.xlsx` | Parsed via openpyxl |
| Excel Workbook (legacy) | `.xls` | Parsed via xlrd |

### Automatic Dataset Classification

Classification is performed by `DatasetClassifier` using a **weighted confidence score**:

| Component | Weight | What is checked |
|---|---|---|
| Column-name overlap with signature columns | 70 % | Headers vs. a known fingerprint set |
| Required column presence | 20 % | Mandatory columns that must exist |
| Data-type / categorical patterns | 10 % | Numeric dtypes, date parseability, known categorical values |

A file is classified only when the composite score reaches **≥ 75 %**.

### Recognised Dataset Types (built-in)

| Dataset Type | Key Signature Columns |
|---|---|
| **Patient Dataset** | `Patient_ID`, `Screening_Status`, `Enrollment_Status`, `Failure_Reason`, `Enrollment_Month` |
| **Site Performance Dataset** | `Site_ID`, `Activation_Delay_Days`, `Recruitment_Target`, `Screening_Failure_Rate`, `Dropout_Rate` |
| **Trial Summary Dataset** | `Trial_ID`, `Planned_Enrollment`, `Current_Enrollment`, `Planned_Sites`, `Active_Sites` |

**Adding a new dataset type** requires only a new `DatasetSchema` entry in `dataset_classifier.py` — no other code changes.

### Dataset Validation

After classification, each dataset undergoes:
- Required-column presence check
- Numeric data-type verification
- Date format validation
- Primary key uniqueness and null checks
- Relationship validation (e.g., Patient Site_IDs must exist in the Site dataset)
- Business rule validation (e.g., `Actual_Enrollment ≤ Recruitment_Target`)

Validation issues are non-blocking per file — one invalid file does not abort the rest of the batch.

### Capability Detection

After all files are classified, `CapabilityResolver` determines which analytics modules can execute:

| Datasets Available | Available Analyses |
|---|---|
| Patient only | Enrollment Trend, Screening Failure, Patient Demographics |
| Site Performance only | Site Performance, Activation Delay, Country Comparison, RCA Engine |
| Patient + Site | All above + AI Insight Engine, Recommendation Engine |
| Patient + Site + Trial Summary | Full pipeline — all 11 analytics modules |

### Partial Analysis

When datasets are missing, the platform:
- Runs only the feasible analytics steps
- Writes safe empty-default JSON for skipped steps (dashboard never crashes)
- Returns a structured capability report listing which analyses are available, which are locked, and which datasets are needed to unlock them

## Folder Structure

```text
Clinical_Trial_Delay/
├── backend/
│   ├── app/
│   │   ├── ai/                    # Groq LLM integration
│   │   ├── analytics/             # Analytics, RCA, and Recommendation engines
│   │   ├── api/v1/endpoints/      # FastAPI route handlers (upload.py, dashboard.py)
│   │   ├── core/                  # DataPipeline, config, logger
│   │   ├── models/                # Pydantic response schemas
│   │   └── services/              # Dataset Classifier, Capability Resolver,
│   │                              #   Dynamic Pipeline Executor, Validation Engine,
│   │                              #   Feature Engineering
│   ├── data/
│   │   ├── raw/                   # Classified datasets saved with canonical names
│   │   └── processed/             # Feature-engineered CSVs
│   ├── documentation/reports/     # Pre-computed JSON analytics reports
│   ├── tests/                     # 54 Pytest tests (unit + integration)
│   └── requirements.txt
└── frontend/
    └── src/
        ├── api/                   # Axios API client (api.ts)
        ├── context/               # Global React Context (DataContext.tsx)
        ├── components/ui/         # shadcn/ui primitives
        └── pages/                 # Dashboard views (Upload, Dashboard, Analytics,
                                   #   RCA, AI Insights, Recommendations)
```

## Setup Instructions

### 1. Prerequisites
- Python 3.10+
- Node.js 18+

### 2. Backend Setup

```bash
cd backend
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Linux / macOS
pip install -r requirements.txt
```

### 3. Environment Variables

**`backend/.env`**
```env
GROQ_API_KEY=your_actual_key_here
GROQ_MODEL=llama-3.3-70b-versatile
FRONTEND_URL=http://localhost:5173
```

**`frontend/.env`**
```env
VITE_API_BASE_URL=http://localhost:8000/api/v1
```

### 4. Running the Application

**Backend:**
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

## API Endpoints

### 1. Generic Upload API *(new — recommended)*

- **URL**: `POST /api/v1/data/upload-generic`
- **Purpose**: Upload any number of CSV / XLS / XLSX files with any filename. Automatically classifies each file, runs the dynamic pipeline, and returns a structured response.
- **Request**: `multipart/form-data`
  - `files`: one or more file uploads (repeat the field for multiple files)
- **Response (200)**:
  ```json
  {
    "pipeline_status": "success | partial | failed",
    "message": "Full analytics pipeline executed successfully with all 3 datasets.",
    "classification_results": [
      {
        "original_filename": "my_patients_q2.csv",
        "dataset_type": "patient_data",
        "display_name": "Patient Dataset",
        "classification_confidence": 0.9231,
        "matched_columns": ["Patient_ID", "Site_ID", "Screening_Status", "..."],
        "missing_required_columns": [],
        "validation_status": "classified",
        "validation_warnings": [],
        "records": 450
      }
    ],
    "capability": {
      "available_analyses": ["Enrollment Trend", "RCA Engine", "..."],
      "unavailable_analyses": ["Overall Trial KPIs"],
      "missing_datasets": ["Trial Summary Dataset"],
      "full_pipeline_available": false
    }
  }
  ```
- **Per-file error handling** (non-aborting):
  ```json
  {
    "original_filename": "lab_results.csv",
    "dataset_type": null,
    "display_name": "Unknown Dataset",
    "classification_confidence": 0.12,
    "validation_status": "unclassified",
    "validation_warnings": ["No matching schema found (best confidence: 12%). Columns: LabID, Result..."]
  }
  ```

### 2. Legacy Upload API *(preserved — backward compatible)*

- **URL**: `POST /api/v1/data/upload`
- **Purpose**: Original three-file upload requiring exact form-field names. Preserved for full backward compatibility.
- **Request**: `multipart/form-data`
  - `trial_summary`: File (CSV, max 10 MB)
  - `site_performance`: File (CSV, max 10 MB)
  - `patient_data`: File (CSV, max 10 MB)
- **Response (200)**:
  ```json
  { "message": "Files uploaded and analytics pipeline executed successfully." }
  ```
- **Error Responses**:
  - `400` — Invalid MIME type or non-CSV extension
  - `413` — File exceeds 10 MB
  - `422` — Missing required form fields

### 3. Dashboard Overview API

- **URL**: `GET /api/v1/dashboard/overview`
- **Purpose**: Fetches all pre-computed analytics reports for dashboard rendering.
- **Response (200)**:
  ```json
  {
    "kpis": { "average_activation_delay": 45, "enrollment_completion_pct": 72.4 },
    "site_performance": { "top_sites": [...], "performance_distribution": {...} },
    "country_comparison": { "country_stats": [...] },
    "enrollment_trend": { "enrollment_trend": {...} },
    "screening_failure": { "screening_failure_reasons": {...} },
    "root_causes": [...],
    "ai_insights": { "Executive Summary": "...", "AI-generated Insights": [...] },
    "recommendations": [...]
  }
  ```
- **Error Response**:
  - `404` — No analytics data found; upload datasets first.

### 4. Health API

- **URL**: `GET /api/v1/health/`
- **Purpose**: Liveness check for the backend server.
- **Response (200)**:
  ```json
  { "status": "active", "version": "1.0.0", "environment": "development" }
  ```

### Difference Between `/upload` and `/upload-generic`

| Aspect | `/upload` (legacy) | `/upload-generic` (recommended) |
|---|---|---|
| Files required | Exactly 3, specific field names | Any number, any filename |
| Formats | CSV only | CSV, XLSX, XLS |
| Classification | By form-field name | By column-signature fingerprinting |
| Error handling | Aborts on first error (HTTP 4xx) | Per-file errors; rest of batch continues |
| Response | Simple success/failure message | Full classification + capability report |
| Partial pipeline | Not supported | Supported |

## Dashboard Overview

The React UI provides five dedicated pages, all powered by pre-computed JSON:

| Page | Content |
|---|---|
| **Dashboard** | High-level KPI cards and AI executive summary |
| **Analytics** | Recharts-powered enrollment trend, country comparison, screening failure breakdown |
| **Root Cause Analysis** | Severity-coded, evidence-backed bottleneck cards |
| **AI Insights** | Natural language translation of technical findings |
| **Recommendations** | Timeline-bound, prioritized corrective action list |

## Troubleshooting Guide

| Symptom | Resolution |
|---|---|
| Upload returns `pipeline_status: "failed"` with no recognised datasets | Ensure your files contain the expected column names (see Recognised Dataset Types table above) |
| File classified with low confidence (< 75%) | Add more of the signature columns or check for column naming differences |
| `"Missing required columns"` warning | The classifier identified the dataset type but a mandatory column is absent; add it to your file |
| Dashboard shows empty sections after partial upload | Expected behaviour — only sections with available data render results |
| `404` on `/dashboard/overview` | No pipeline has run yet; upload at least one recognisable dataset |
| Backend `500` during AI step | Invalid or missing `GROQ_API_KEY` in `backend/.env` |
| CORS errors in browser | Ensure `FRONTEND_URL` in `backend/.env` exactly matches the frontend origin |
| Frontend build failure | Run `npm install` inside `frontend/`; ensure Node.js ≥ 18 |
| `"File exceeds the 10MB limit"` | Per-file 10 MB hard limit; split your dataset or use a smaller sample |

## Testing

```bash
cd backend
pytest tests/ -v
# Expected: 54 tests, 100% pass rate
```

Test coverage includes:
- Dataset classification (all types, unknown, below-threshold, missing required columns)
- Capability resolution (full/partial/empty dataset combinations)
- Generic upload endpoint (format validation, duplicates, partial/full batches)
- Legacy upload endpoint (all original tests preserved)
- Analytics, RCA, AI, and Recommendation engines

## Final Project Summary

- **Technology**: Python/FastAPI backend · React/Vite/Tailwind frontend · Groq LLM
- **Upload system**: Generic, schema-aware, multi-format (CSV/XLS/XLSX), any filename
- **Test coverage**: 54 backend tests, 100 % pass rate
- **Extensibility**: Adding a new dataset type = 1 `DatasetSchema` entry in `dataset_classifier.py`
- **Future scope**: Direct EDC integration, persistent SQL databases, async Celery pipeline

## License
MIT License
