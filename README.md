# Clinical Trial Delay Diagnosis System

An end-to-end AI-powered system designed to analyze clinical trial operational data, identify the root causes of enrollment and site activation delays, generate AI-assisted business insights, and recommend prioritized corrective actions.

## Overview
Clinical trials frequently experience delays due to slow patient enrollment, site activation issues, or operational bottlenecks. Sponsors often lack a single intelligent system that can interpret operational data, identify underlying causes, and provide evidence-based corrective actions. This application bridges that gap using rule-based analytics combined with the power of Large Language Models (LLMs).

## Problem Statement
Sponsors receive massive amounts of operational data but struggle to extract actionable insights. Without a unified system, diagnosing trial delays is manual, error-prone, and time-consuming.

## Objectives
- Automatically ingest and validate synthetic clinical trial datasets.
- Perform feature engineering and calculate trial KPIs.
- Detect root causes behind trial delays using business rules.
- Leverage AI (Groq LLM) to generate business-friendly explanations.
- Provide targeted, actionable recommendations to mitigate delays.
- Display everything in an enterprise-grade React dashboard.

## Key Features
- **File Validation Engine**: Validates MIME types, file sizes (10MB limit), and dataset relationships.
- **Analytics Engine**: Calculates granular KPIs such as enrollment speed, activation delays, and screening failure rates.
- **Root Cause Analysis (RCA)**: Deterministic, rule-based detection of operational bottlenecks.
- **AI Insight Engine**: Abstracted LLM integration utilizing the Groq API to translate technical RCA outputs into executive summaries.
- **Recommendation Engine**: Generates prioritized, timeline-bound corrective actions.
- **Instant UI**: React Context prevents redundant API calls by caching the analytical state globally.

## System Workflow
1. User uploads `trial_summary.csv`, `site_performance.csv`, and `patient_data.csv`.
2. Backend validates files and runs the data processing pipeline.
3. Feature Engineering calculates necessary metrics.
4. Analytics Engine extracts KPIs and trends.
5. RCA Engine identifies issues.
6. Groq AI generates executive insights based on RCA and Analytics outputs.
7. Recommendation Engine prescribes fixes.
8. Dashboard instantly reads pre-computed JSON reports for zero-latency rendering.

## Technology Stack
- **Backend**: Python 3.10+, FastAPI, Pydantic, Pandas, Pytest.
- **AI**: Groq API (LLaMA 3.3).
- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS (v3), shadcn/ui, Recharts.

## Project Architecture

```mermaid
graph TD
    A[Raw CSV Uploads] --> B[Validation Engine]
    B --> C[Feature Engineering]
    C --> D[Analytics Engine]
    D --> E[Root Cause Analysis]
    E --> F[Groq AI Insight Engine]
    F --> G[Recommendation Engine]
    G --> H[FastAPI Backend JSON Storage]
    H --> I[React Dashboard]
```

## Folder Structure
```text
Clinical_Trial_Delay/
├── backend/
│   ├── app/                # FastAPI application logic
│   ├── data/               # Raw and processed datasets
│   ├── documentation/      # JSON analytics reports
│   └── tests/              # Pytest integration tests
└── frontend/
    ├── src/
    │   ├── api/            # Axios API client
    │   ├── components/     # React UI components (shadcn & layouts)
    │   ├── context/        # Global React Context
    │   └── pages/          # Dashboard views
```

## Dataset Requirements
The system strictly requires the following three CSV datasets to function:
- `trial_summary.csv`: Core trial KPIs and overall status.
- `site_performance.csv`: Individual site activation and enrollment metrics.
- `patient_data.csv`: Granular patient screening, randomization, and dropout data.

## Setup Instructions

### 1. Prerequisites
- Python 3.10+
- Node.js 18+

### 2. Backend Setup
Navigate into the backend directory and set up a virtual environment:
```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Environment Variables
Copy `.env.example` to `.env` in the `backend/` directory and configure it:
```env
GROQ_API_KEY=your_actual_key_here
GROQ_MODEL=llama-3.3-70b-versatile
FRONTEND_URL=http://localhost:5173
```
Configure the frontend `.env` inside the `frontend/` directory:
```env
VITE_API_BASE_URL=http://localhost:8000/api/v1
```

### 4. Running the Application
**Backend Server:**
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```
**Frontend Server:**
```bash
cd frontend
npm install
npm run dev
```

## API Endpoints

### 1. Upload API
- **Purpose**: Uploads and triggers the entire processing pipeline.
- **HTTP Method**: `POST`
- **URL**: `/api/v1/data/upload`
- **Request Parameters**: `multipart/form-data`
- **Request Body**: 
  - `trial_summary`: File (CSV, max 10MB)
  - `site_performance`: File (CSV, max 10MB)
  - `patient_data`: File (CSV, max 10MB)
- **Sample Response (200)**: 
  ```json
  { "message": "Files uploaded and analytics pipeline executed successfully." }
  ```
- **Error Responses**: 
  - `400 Bad Request`: "Invalid MIME type for trial_summary. Expected CSV."
  - `413 Payload Too Large`: "File trial_summary exceeds the 10MB limit."

### 2. Dashboard Overview API
- **Purpose**: Fetches the processed analytics payload.
- **HTTP Method**: `GET`
- **URL**: `/api/v1/dashboard/overview`
- **Sample Response (200)**:
  ```json
  {
    "analytics": { "kpis": { "average_activation_delay": 45 } },
    "rca": [ ... ],
    "insights": { "executive_summary": "..." },
    "recommendations": [ ... ]
  }
  ```
- **Error Responses**:
  - `404 Not Found`: "Analytics data not found. Please upload datasets first."

### 3. Health API
- **Purpose**: Verifies that the backend server is running.
- **HTTP Method**: `GET`
- **URL**: `/api/v1/health/`
- **Sample Response (200)**:
  ```json
  { "status": "ok", "message": "API is healthy" }
  ```

## Dashboard Overview
The React UI provides several dedicated pages:
- **Dashboard**: High-level KPIs and executive summaries.
- **Analytics**: Recharts-powered graphs analyzing trends.
- **Root Cause Analysis**: Severity-coded bottleneck detection.
- **AI Insights**: Natural language translations of trial performance.
- **Recommendations**: Prioritized action items.

## Troubleshooting Guide

- **Missing .env**: Ensure both `backend/.env` and `frontend/.env` exist.
- **Invalid Groq API Key**: You will receive a 500 error during upload. Ensure your `GROQ_API_KEY` is valid.
- **Backend not running**: The frontend will show "Network Error". Run `uvicorn app.main:app --port 8000`.
- **Upload Validation Failures**: Only upload `.csv` files under 10MB.
- **CORS Errors**: Ensure `FRONTEND_URL` in the backend `.env` perfectly matches the frontend's origin URL (e.g., `http://localhost:5173`).
- **Build Failures (Frontend)**: Run `npm install` again. Ensure you are using Node 18+.

## Final Project Summary
The project has progressed through 10 full development phases, scaling from data processing to full AI integration and an enterprise React dashboard.
- **Technology Stack**: Python/FastAPI backend, React/Vite/Tailwind frontend, Groq LLM integration.
- **Testing Summary**: 100% backend test pass rate across 18 integration tests.
- **Optimization**: Frontend initial payload reduced by ~56% via React lazy-loading. Backend secured with 10MB strict upload limits.
- **Future Scope**: Direct integration into EDC systems and persistent SQL databases.

## License
MIT License
