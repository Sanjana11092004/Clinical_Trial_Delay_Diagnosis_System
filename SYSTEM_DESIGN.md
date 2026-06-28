# System Design Documentation

This document outlines the architectural decisions, trade-offs, and design patterns utilized in building the Clinical Trial Delay Diagnosis System.

## Why This Technology Stack?
- **FastAPI (Python)**: Chosen for its speed, native Pydantic validation, and excellent integration with data science libraries (Pandas). Python is the industry standard for data processing.
- **React + Vite (TypeScript)**: Chosen for high-performance UI rendering and strong type safety. Vite provides lightning-fast HMR (Hot Module Replacement) and optimized production builds.
- **Tailwind CSS + shadcn/ui**: Chosen for rapid, highly customizable UI development without the bloat of traditional component libraries like Material UI.
- **Groq API**: Chosen for its ultra-fast LLaMA inference speeds. Faster inference drastically improves the user experience during the synchronous data processing pipeline.

## High-Level Architecture

The system employs a strict client-server decoupling. The React frontend is a stateless presentation layer, and the FastAPI backend is a stateless processing layer (with local file storage acting as a pseudo-database for the MVP).

```mermaid
graph TD
    A[User (React Dashboard)] -->|Uploads 3 CSVs| B(FastAPI: /upload)
    B --> C[Data Pipeline Engine]
    C --> D[Validation & Feature Engineering]
    D --> E[Analytics Engine]
    E --> F[Root Cause Analysis Engine]
    F --> G[Groq AI Insight Engine]
    G --> H[Recommendation Engine]
    H --> I[(Local JSON Reports)]
    A -->|GET /dashboard/overview| J(FastAPI: /dashboard/overview)
    J --> I
```

## Backend Architecture
The backend is designed around the **Chain of Responsibility / Pipeline** pattern.
1. Raw data is ingested.
2. It passes through the Validation layer.
3. Feature Engineering creates derived columns (e.g., `activation_delay_days`).
4. The Analytics Engine runs deterministic statistical calculations.
5. The RCA Engine applies business thresholds (e.g., if delay > 30 days -> Flag as Site Activation Issue).
6. The AI Insight Engine wraps these deterministic findings into natural language using an LLM.
7. The Recommendation Engine maps the root causes to predefined action plans.

This pipeline ensures that AI is **not** used to calculate math or invent root causes (preventing hallucinations). The AI strictly acts as a translator for deterministic findings.

## Frontend Architecture
The frontend utilizes a localized state management approach via the Context API.
Because the dashboard data is essentially a massive read-only JSON payload that is refreshed only upon new file uploads, complex state management like Redux was deemed unnecessary overhead. 

```mermaid
graph TD
    A[React Router] --> B[Main Layout]
    B --> C[DataContext Provider]
    C -->|Fetches data once on mount| D(Axios API Client)
    C --> E[Suspense / Lazy Pages]
    E --> F[Dashboard Overview]
    E --> G[Analytics Page]
    E --> H[RCA Page]
```

## Trade-offs Made
1. **Local File Storage over a Database**: For Phase 1, storing processed datasets as CSVs and reports as JSONs locally was significantly faster to implement and test than spinning up a PostgreSQL instance. **Trade-off**: The system currently does not support concurrent multi-tenant data storage easily.
2. **Synchronous Upload Pipeline**: The entire pipeline (Validation -> RCA -> LLM -> JSON generation) runs synchronously during the `/upload` API request. **Trade-off**: The user has to wait 5-10 seconds for the request to resolve. A background worker (Celery) would be better for scale.
3. **Context API over Redux**: Redux adds boilerplate. Context is lighter, but can cause unnecessary re-renders if not scoped carefully. We mitigated this by caching the payload and not mutating it.

## Scalability Considerations
To scale this application for enterprise production:
1. Move from local file storage to **Amazon S3** (for CSVs) and **PostgreSQL** (for reports).
2. Move the data processing pipeline into an asynchronous task queue (e.g., **Celery** + Redis). The `/upload` endpoint should return a `task_id` and the frontend should poll or use WebSockets for completion.
3. Add Authentication and Authorization (OAuth2).

## Current Limitations
- Maximum file size is strictly capped at 10MB per file due to synchronous memory processing.
- Only one analytical state exists at a time. Uploading new files overwrites the previous reports.
