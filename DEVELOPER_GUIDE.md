# Developer Guide

Welcome to the Clinical Trial Delay Diagnosis System. This guide provides technical details on the system architecture, module responsibilities, and instructions for extending its capabilities.

---

## Overall Project Architecture

The system is strictly decoupled across three layers:

1. **FastAPI Backend** — data processing engine and API server; renders no UI.
2. **React Frontend** — pure presentation layer; contains zero business logic; relies entirely on JSON payloads from the backend.
3. **File Storage** — file-system based for the current MVP. Raw canonical CSVs in `backend/data/raw/`, processed datasets in `backend/data/processed/`, JSON analytics reports in `backend/documentation/reports/`.

---

## Backend Module Responsibilities

All backend modules live under `backend/app/`:

### Upload Layer (`api/v1/endpoints/upload.py`)

Two endpoints are exposed:

| Endpoint | Purpose |
|---|---|
| `POST /api/v1/data/upload` | Legacy endpoint — requires exactly 3 named CSV form fields. Preserved for backward compatibility. |
| `POST /api/v1/data/upload-generic` | Generic endpoint — accepts any number of CSV / XLSX / XLS files with any filename. Orchestrates the classifier, capability resolver, and dynamic pipeline executor. |

### Generic Upload Services (`services/`)

| Module | Responsibility |
|---|---|
| `dataset_classifier.py` | **DatasetClassifier** — fingerprints each uploaded DataFrame by column name overlap (70 %), required-column presence (20 %), and data-type patterns (10 %). Returns `ClassificationResult` with confidence score, matched columns, and missing required columns. Threshold: ≥ 75 %. |
| `capability_resolver.py` | **CapabilityResolver** — maps the set of successfully classified dataset types to a list of runnable analytics capabilities. Returns `CapabilityReport` with available analyses, unavailable analyses, and missing dataset names. |
| `dynamic_pipeline_executor.py` | **DynamicPipelineExecutor** — executes only the pipeline steps whose required datasets are present. Writes safe empty-default JSON for skipped steps so the dashboard never crashes. |
| `validation_engine.py` | **ValidationEngine** — validates schema, cleans missing values, checks primary key integrity, validates relationships, and enforces business rules. |
| `feature_engineering.py` | **FeatureEngineering** — creates derived columns (e.g., `Enrollment_Completion_Pct`, `Activation_Delay_Days`) needed downstream. |

### Dataset Registry (extensible)

All recognised dataset types are defined in `DATASET_REGISTRY` inside `dataset_classifier.py`. Each entry is a `DatasetSchema` dataclass:

```python
@dataclass
class DatasetSchema:
    dataset_type: str            # canonical pipeline key, e.g. "patient_data"
    display_name: str            # human-readable label
    signature_columns: List[str] # fingerprinting columns (scored at 70%)
    required_columns: List[str]  # must be present for the dataset to be usable
    primary_key: Optional[str]   # PK column for uniqueness/null checks
    numeric_columns: List[str]   # expected numeric dtypes (type scoring)
    date_columns: List[str]      # expected date columns (type scoring)
    categorical_columns: Dict[str, List[str]]  # expected categorical values (type scoring)
```

**To add a new dataset type**, append a new `DatasetSchema` to `DATASET_REGISTRY`. No other code changes are needed.

### Analytics Engines (`analytics/`)

| Module | Responsibility |
|---|---|
| `analytics_engine.py` | Calculates quantitative KPIs: enrollment rates, activation delays, screening failure rates, country comparisons, enrollment trends. Each method guards safely for missing input (`if df is None or df.empty: return {}`). |
| `rca_engine.py` | Deterministic, rule-based root cause detection. Requires `site_performance`. |
| `recommendation_engine.py` | Maps root causes to predefined, timeline-bound corrective actions. |

### AI Layer (`ai/llm_service.py`)

Integrates with the Groq API (LLaMA 3.3 70B). Accepts the JSON outputs of the Analytics and RCA engines and translates them into natural language. **Does not calculate metrics** — strictly a translation layer to prevent LLM hallucinations in quantitative data.

### Pydantic Models (`models/schemas.py`)

All request/response contracts are defined here. The generic upload system adds three new models without modifying existing ones:

| Model | Used by |
|---|---|
| `ClassificationResult` | Per-file classification outcome |
| `CapabilityReport` | Available / unavailable analyses |
| `GenericUploadResponse` | Top-level response from `/upload-generic` |

### Core (`core/`)

| Module | Responsibility |
|---|---|
| `data_pipeline.py` | Used by the legacy `/upload` endpoint. Orchestrates load → validate → feature-engineer → analytics for the three-file workflow. |
| `config.py` | `Settings` class (loaded from `.env`): API keys, file size limits, directory paths, business rule thresholds. |
| `logger.py` | Centralised `get_logger()` factory. |

---

## Frontend Module Responsibilities

The frontend is a Vite + React + TypeScript SPA in `frontend/src/`:

| Module | Responsibility |
|---|---|
| `api/api.ts` | Centralised Axios client. Exposes `uploadGeneric(files)`, `uploadDatasets(...)` (legacy, preserved), `getDashboardOverview()`, `checkHealth()`. |
| `context/DataContext.tsx` | Global state manager. Fetches data once on mount via `GET /dashboard/overview` and supplies the cached payload to all views. |
| `pages/UploadPage.tsx` | Multi-file drag-and-drop upload form. Displays classification results, capability report, and "Dataset Not Available" cards after upload. |
| `pages/DashboardOverview.tsx` | KPI cards and AI executive summary. |
| `pages/AnalyticsPage.tsx` | Recharts-powered enrollment, site, and country charts. |
| `pages/RCAPage.tsx` | Severity-coded root cause cards. |
| `pages/AIInsightsPage.tsx` | Natural language AI summary. |
| `pages/RecommendationsPage.tsx` | Timeline-bound action list. |
| `components/ui/` | shadcn/ui primitives (Button, Card, Alert, Badge, …). |

---

## State Management

React Context API (`DataContext.tsx`) is used rather than Redux because the dashboard state is a single large read-only JSON payload, refreshed only on new uploads. When the user uploads files or visits the dashboard, `DataContext` calls `GET /api/v1/dashboard/overview`, caches the response, and distributes it to all page components.

---

## How to Extend the System

### Adding a New Dataset Type

1. Open `backend/app/services/dataset_classifier.py`.
2. Append a new `DatasetSchema` to `DATASET_REGISTRY`:
   ```python
   DatasetSchema(
       dataset_type="adverse_events",
       display_name="Adverse Events Dataset",
       signature_columns=["AE_ID", "Patient_ID", "AE_Term", "Severity", "Onset_Date", ...],
       required_columns=["AE_ID", "Patient_ID", "AE_Term", "Severity"],
       primary_key="AE_ID",
       numeric_columns=[],
       date_columns=["Onset_Date", "Resolution_Date"],
       categorical_columns={"Severity": ["Mild", "Moderate", "Severe"]},
   )
   ```
3. Optionally add a new capability entry in `capability_resolver.py`:
   ```python
   CAPABILITY_MAP["Adverse Event Analysis"] = {"patient_data", "adverse_events"}
   ```
4. Implement the analytics logic in `analytics_engine.py` (new method, guarded for absent data).
5. Add the dataset info card in `frontend/src/pages/UploadPage.tsx` under `DATASET_INFO`.

No changes to the upload endpoint, pipeline executor, validation engine, or any existing code are required.

### Adding New Analytics

1. Add a new method to `backend/app/analytics/analytics_engine.py`. Guard it: `if df is None or df.empty: return {}`.
2. Call the new method from `generate_full_analysis()`.
3. Add the analytics requirement to `CAPABILITY_MAP` in `capability_resolver.py` if it has dataset dependencies.
4. Render the new metric in the appropriate `frontend/src/pages/` file using a Recharts component or KPI card.

### Extending the Recommendation Engine

1. Open `backend/app/analytics/recommendation_engine.py`.
2. Add a new mapping condition for the new root cause category.
3. The frontend dynamically renders all returned recommendations — no frontend changes needed.

### Replacing the LLM (Groq → Another Provider)

The AI engine is fully abstracted. To swap providers:

1. Open `backend/app/ai/llm_service.py`.
2. Replace the `Groq` client with the new provider's SDK.
3. Adjust the `generate_insights()` payload structure.
4. Update `.env` variable names.

No other module needs to change.

---

## Running Tests

```bash
cd backend
pytest tests/ -v
```

**Current test count: 54 (100 % pass rate)**

| Test File | Coverage |
|---|---|
| `test_dataset_classifier.py` | All 3 dataset types, unknown files, below-threshold, missing required columns, confidence range, row counts, custom threshold |
| `test_capability_resolver.py` | Full/partial/empty datasets, specific capability membership, sorted outputs |
| `test_generic_upload.py` | Format validation, classification accuracy, partial/full batches, duplicate detection, response structure, legacy endpoint regression |
| `test_upload.py` | All 4 original legacy endpoint tests (unchanged) |
| `test_api.py` | Dashboard and health endpoints |
| `test_rca_engine.py` | All RCA categories |
| `test_llm_service.py` | Prompt generation, fallback behaviour |
| `test_recommendation_engine.py` | Prioritization, AI injection |

---

## Coding Conventions

- **Backend**: PEP-8. Pydantic models for all request/response validation. Centralised logger from `core/logger.py`. Every analytics method must guard against `None` or empty DataFrames.
- **Frontend**: Functional components with TypeScript strict typing. Tailwind CSS utility classes. Zero business logic in `.tsx` files — all calculations belong in the backend.
- **New dataset types**: Must include at least 8 signature columns, 3+ required columns, and a primary key to achieve reliable classification at the 75 % threshold.
