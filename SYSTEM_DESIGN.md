# System Design Documentation

This document outlines the architectural decisions, trade-offs, and design patterns used in the Clinical Trial Delay Diagnosis System.

---

## Why This Technology Stack?

| Technology | Rationale |
|---|---|
| **FastAPI (Python)** | Native Pydantic validation, excellent Pandas integration, async-capable, automatic OpenAPI docs |
| **Pandas** | Industry-standard in-memory data processing; column-based operations map naturally to the classification and analytics requirements |
| **openpyxl / xlrd** | Transparent Excel ingestion — XLSX via openpyxl, legacy XLS via xlrd — without vendor lock-in |
| **React + Vite (TypeScript)** | High-performance UI rendering, strong type safety, lightning-fast HMR, optimised production bundles |
| **Tailwind CSS + shadcn/ui** | Rapid, highly customisable UI development without the bloat of traditional component libraries |
| **Groq API** | Ultra-fast LLaMA 3.3 inference; faster response times improve UX during the synchronous upload pipeline |

---

## High-Level Architecture

The system employs a strict client-server decoupling. The React frontend is a stateless presentation layer; the FastAPI backend is a stateless processing layer (local file storage acts as a pseudo-database for the MVP).

```mermaid
graph TD
    A["User (React Dashboard)"]
    A -->|"Uploads files\n(any name, CSV/XLS/XLSX)"| B["FastAPI: /upload-generic"]
    A -->|"Uploads 3 named CSVs"| B2["FastAPI: /upload (legacy)"]

    B --> C["Generic Upload Layer\nMIME · size · extension validation"]
    C --> D["Dataset Classifier\nColumn-signature fingerprinting ≥ 75%"]
    D --> E["Capability Resolver\nDetermines runnable analyses"]
    E --> F["Dynamic Pipeline Executor"]

    B2 --> G["Data Pipeline Engine\n(legacy path)"]
    G --> H2["Validation & Feature Engineering"]

    F --> H["Validation & Feature Engineering"]
    H --> I["Analytics Engine"]
    I --> J["RCA Engine\n(if site_performance present)"]
    J --> K["Groq AI Insight Engine\n(if site + patient present)"]
    K --> L["Recommendation Engine\n(if RCA results present)"]
    L --> M[("Local JSON Reports")]

    H2 --> I2["Analytics Engine"]
    I2 --> J2["RCA Engine"]
    J2 --> K2["Groq AI Insight Engine"]
    K2 --> L2["Recommendation Engine"]
    L2 --> M

    A -->|"GET /dashboard/overview"| N["FastAPI: /dashboard/overview"]
    N --> M
```

---

## Generic Upload Layer Design

### Design Goal

The upload system must accept heterogeneous clinical data files — any filename, any supported format — and route them correctly through the analytics pipeline without requiring the user to rename files or upload all datasets simultaneously.

### Classification Architecture

`DatasetClassifier` uses a three-component weighted confidence score:

```
score = sig_score × 0.70 + req_score × 0.20 + type_score × 0.10

  sig_score  = |uploaded_cols ∩ signature_cols| / |signature_cols|
  req_score  = |uploaded_cols ∩ required_cols| / |required_cols|
  type_score = passed_type_checks / total_type_checks  (0.5 if none available)
```

A file is classified when `score ≥ 0.75`. This threshold was chosen to:
- Correctly classify production-quality files that include all or most expected columns (typically scoring 0.85–1.0)
- Reject genuinely unrelated files (e.g., lab results, financial tables) even if they share a few column names
- Tolerate column additions (files may contain extra columns the system does not know about)

### Extensible Registry Pattern

All dataset types are entries in `DATASET_REGISTRY`. Adding a new type requires only a new `DatasetSchema` dataclass entry — no changes to the upload endpoint, capability resolver, or pipeline executor are needed.

### Error Isolation

Errors are **per-file, non-aborting**. If one file fails format validation or classification, the remaining files continue processing. The endpoint always returns `200 OK` with a structured response detailing each file's outcome.

### Capability Resolution

`CapabilityResolver` maintains a declarative map of analytics capabilities to their required dataset types:

```python
CAPABILITY_MAP = {
    "Enrollment Trend":       {"patient_data"},
    "RCA Engine":             {"site_performance"},
    "AI Insight Engine":      {"site_performance", "patient_data"},
    "Full Trial Diagnosis":   {"patient_data", "site_performance", "trial_summary"},
    # ...
}
```

Adding a new analytics capability requires only a new entry here.

### Dynamic Execution

`DynamicPipelineExecutor` executes each engine conditionally and always writes a result — either real data or a safe empty default — to every JSON report file. This means the dashboard can always call `GET /dashboard/overview` without receiving a 404 or encountering `None` values, regardless of which datasets were uploaded.

---

## Backend Architecture — Pipeline Pattern

The backend follows the **Chain of Responsibility / Pipeline** pattern:

```
Raw Bytes (file upload)
    │
    ▼  [Generic Upload Layer]   — format, MIME, size
    │
    ▼  [Dataset Classifier]     — column fingerprinting, confidence scoring
    │
    ▼  [Capability Resolver]    — analytics module eligibility
    │
    ▼  [Dynamic Pipeline Executor]
         ├── ValidationEngine    — schema, types, PKs, business rules
         ├── FeatureEngineering  — derived columns
         ├── AnalyticsEngine     — KPIs, trends, comparisons
         ├── RCAEngine           — rule-based bottleneck detection
         ├── AIInsightEngine     — LLM translation (Groq)
         └── RecommendationEngine — prescriptive action plans
    │
    ▼  [JSON Report Files]      — documentation/reports/*.json
    │
    ▼  [React Dashboard]        — GET /dashboard/overview
```

This pipeline ensures that:
- AI is **not** used to calculate metrics or invent root causes (prevents hallucinations)
- Each engine is independently testable
- The pipeline degrades gracefully when input data is incomplete

---

## Frontend Architecture

The frontend uses a localised state management approach via the Context API:

```mermaid
graph TD
    A["React Router"] --> B["Main Layout (Sidebar + Header)"]
    B --> C["DataContext Provider"]
    C -->|"Fetches data once on mount"| D["Axios API Client"]
    C --> E["Suspense / Lazy-loaded Pages"]
    E --> F["UploadPage\n(drag-drop, multi-file, classification UI)"]
    E --> G["Dashboard Overview\n(KPIs, AI summary)"]
    E --> H["Analytics Page\n(Recharts charts)"]
    E --> I["RCA Page"]
    E --> J["AI Insights Page"]
    E --> K["Recommendations Page"]
```

The `UploadPage` is stateful (file list, uploading status, classification results) while all dashboard pages are purely presentational — they read from `DataContext` and render.

---

## Architectural Decisions & Trade-offs

### 1. Local File & JSON Storage *(intentional for MVP)*

Processed CSVs are in `data/processed/`, JSON reports in `documentation/reports/`.

- **Why chosen**: Eliminated database setup overhead, simplified deployment, and enabled rapid iteration. Analytical results for a single trial are read-only once uploaded, matching a document-cache model.
- **Migration path to PostgreSQL**:
  1. Define a `ReportRepository` base class with `save()` and `load()` methods.
  2. Implement `SQLReportRepository` wrapping SQLAlchemy or SQLModel.
  3. Swap the file-write calls in `upload.py` and `dynamic_pipeline_executor.py` to `repository.save()`.
  4. The analytics engines accept Pandas DataFrames and output dicts — they remain untouched.

### 2. Synchronous Upload Pipeline *(intentional trade-off)*

The entire pipeline runs synchronously within the `/upload-generic` or `/upload` HTTP request.

- **Trade-off**: The user waits 5–15 seconds for the pipeline (longer if Groq API is slow). A background worker (Celery + Redis) would improve scalability.
- **Migration path**: The `/upload-generic` endpoint would return a `task_id` immediately; the frontend would poll a `/tasks/{id}/status` endpoint or use WebSockets.

### 3. Context API over Redux

Redux adds boilerplate. Context API is lighter for a single shared read-only payload. Unnecessary re-renders are mitigated by caching the payload and distributing it without mutation.

### 4. 75 % Classification Confidence Threshold

A lower threshold (e.g., 60 %) increases false-positive classifications. A higher threshold (e.g., 90 %) rejects valid files that have additional columns the schema does not enumerate. 75 % was chosen as the optimal balance for clinical trial data files with 10–25 columns.

---

## Current Limitations

| Limitation | Impact | Planned Resolution |
|---|---|---|
| 10 MB per-file size ceiling | Large real-world datasets must be sampled or split | Async processing + S3 streaming |
| Single analytical state | Uploading new files overwrites previous reports | Multi-tenant PostgreSQL persistence |
| Synchronous Groq API call | AI step adds 3–8 seconds to upload time | Celery async queue |
| No authentication | All users share the same analytical state | OAuth2 / JWT |

---

## Future Enhancements & Scalability

1. **Database Integration** — Amazon S3 for raw file storage; PostgreSQL for relational persistence of validation reports, KPIs, RCA metrics, and recommendations.
2. **Asynchronous Execution Queue** — Celery + Redis. `/upload-generic` returns a `task_id`; the frontend polls for completion.
3. **Multi-tenant Security** — OAuth2 / JWT tokens with per-trial data isolation.
4. **EDC Integration** — Direct REST API connections to Medidata Rave, Veeva Vault, or Oracle InForm for real-time data ingestion without manual uploads.
5. **Extended Dataset Registry** — Adverse Events, Laboratory Results, Protocol Deviations, Financial Metrics, Site Monitoring Reports.
