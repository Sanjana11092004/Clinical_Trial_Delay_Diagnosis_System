# Developer Guide

Welcome to the Clinical Trial Delay Diagnosis System. This guide provides technical insights into the system's architecture, module responsibilities, and instructions for extending its capabilities.

## Overall Project Architecture
The system follows a strictly decoupled architecture:
1. **FastAPI Backend**: Acts as a data processing engine and API server. It does not render any UI.
2. **React Frontend**: Acts purely as a presentation layer. It contains zero business logic and relies entirely on the JSON payloads returned by the backend.
3. **Storage**: Currently file-system based. Raw CSVs are stored in `backend/data/raw`, processed datasets in `backend/data/processed`, and JSON reports in `backend/documentation/reports`.

## Module Responsibilities

### Backend Modules
The backend is structured around modular, independent engines located in `backend/app/`:
- `core/data_pipeline.py`: Orchestrates dataset ingestion, validation, and feature engineering.
- `analytics/analytics_engine.py`: Calculates quantitative KPIs (e.g., enrollment rates, screening failures).
- `analytics/rca_engine.py`: Contains deterministic, rule-based logic to detect root causes (e.g., if screening failure > 20%, flag as recruitment issue).
- `ai/llm_service.py`: Integrates with the Groq API. It accepts the JSON outputs of the Analytics and RCA engines and translates them into natural language insights. *It does not calculate metrics.*
- `analytics/recommendation_engine.py`: Consumes RCA and AI outputs to map deterministic solutions to identified problems.
- `api/v1/endpoints/upload.py`: The single entry point that orchestrates the execution of all engines synchronously upon file upload.

### Frontend Modules
The frontend is a Vite + React + TypeScript SPA (Single Page Application) located in `frontend/src/`:
- `api/api.ts`: Centralized Axios client for all backend communication.
- `context/DataContext.tsx`: Global state manager. Fetches data once and supplies it to all views.
- `components/ui/`: Contains all reusable UI primitives (buttons, cards, alerts) powered by `shadcn/ui` and `Tailwind CSS`.
- `pages/`: Individual dashboard views. These are lazy-loaded via `React.lazy()` in `App.tsx` for performance.

## State Management
We utilize the React Context API (`DataContext.tsx`) rather than Redux or Zustand because the state is highly localized and only needs to be fetched once. 
When the user visits the dashboard or uploads new files, `DataContext` calls `GET /api/v1/dashboard/overview`, caches the massive JSON payload, and distributes it to the Recharts and UI components.

## How to Extend the System

### Adding New Analytics
1. Modify `backend/app/analytics/analytics_engine.py` to calculate the new metric using Pandas.
2. Ensure the metric is appended to the returned dictionary.
3. Update the frontend in `frontend/src/pages/AnalyticsPage.tsx` to render the new metric using a Recharts component or KPI card.

### Extending the Recommendation Engine
1. Open `backend/app/analytics/recommendation_engine.py`.
2. Locate the mapping dictionary or logic block for root causes.
3. Add a new `if` condition mapping a specific RCA category (e.g., "Budget Issue") to a predefined corrective action.
4. The frontend will dynamically render the new recommendation without any code changes.

### Replacing the LLM (Groq)
The AI engine is fully abstracted. To replace Groq with OpenAI or Anthropic:
1. Open `backend/app/ai/llm_service.py`.
2. Swap the `Groq` client instantiation with the new provider's SDK.
3. Update the payload structure in the `generate_insights` method to match the new provider's API.
4. Update `.env` variable names.
No other engine needs to be aware of this change.

## Coding Conventions
- **Backend**: Strict PEP-8. Use Pydantic models for request/response validation. Always inject dependencies. Use the centralized logger in `core/logger.py`.
- **Frontend**: Functional components only. Strict TypeScript typing. Use Tailwind CSS utility classes. Do not put business logic in `.tsx` files; if it requires calculation, it belongs in the backend.
