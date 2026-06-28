# Clinical Trial Delay Diagnosis System

An end-to-end AI-powered system designed to ingest clinical trial operational datasets, perform analytical and root-cause analysis, and generate AI-driven business insights using the Groq API.

## Project Progress
Currently completed up to **Phase 7 (FastAPI Backend APIs)**. The backend exposes modular analytical engines via REST endpoints.

## Architecture
- **Data Pipeline**: Cleans and validates incoming CSV datasets.
- **Validation Engine**: Enforces business rules and relational integrity.
- **Feature Engineering**: Calculates derived metrics (e.g., target achievement).
- **Analytics Engine**: Extracts pre-calculated aggregations and KPIs.
- **RCA Engine**: Rule-based categorization of delays (no LLM).
- **AI Insight Engine**: Uses Groq LLM to inject business-friendly explanations.
- **Recommendation Engine**: Combines all previous outputs to map actionable interventions.

## Setup Instructions

### 1. Prerequisites
- Python 3.10+
- Node.js 18+ (for frontend - currently pending Phase 8)

### 2. Backend Setup
Navigate into the backend directory and activate the virtual environment:
```powershell
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Environment Variables
Copy `.env.example` to `.env` and set your Groq API key:
```powershell
cp .env.example .env
```
Open `.env` and add: `GROQ_API_KEY=your_actual_key_here`

### 4. Running the Backend
Start the FastAPI server using Uvicorn:
```powershell
uvicorn app.main:app --reload --port 8000
```
The server will start at `http://localhost:8000`.

### 5. Frontend Setup
Open a new terminal, navigate into the frontend directory, and install dependencies:
```powershell
cd frontend
npm install
```
Start the React development server:
```powershell
npm run dev
```
The application will be available at `http://localhost:5173`.
## API Documentation
Once running, interactive API documentation is available at:
- **Swagger UI**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc)

### Key Endpoints
- `GET /api/v1/health/` - Check system status.
- `POST /api/v1/data/upload` - Upload `patient_data.csv`, `site_performance.csv`, and `trial_summary.csv` to trigger the pipeline.
- `GET /api/v1/dashboard/overview` - Returns all merged outputs (KPIs, RCA, Insights, Recommendations) for the UI.
