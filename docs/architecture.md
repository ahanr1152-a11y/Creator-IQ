# Architecture

```mermaid
flowchart LR
  UI[React + Vite] -->|REST JSON| API[FastAPI]
  API --> DB[(SQLite / SQLAlchemy)]
  API --> Trend[Trend Scout]
  API --> Audit[Campaign Auditor]
  API --> Opt[Budget optimizer]
  API --> Model[RandomForest + conformal interval]
  API -. optional intent/explanation .-> Gemini[Gemini API]
  CSV[Permitted post CSV] --> Train[Chronological training]
  Train --> Model
```

Forecast numbers originate in the trained model or, for visible demo IDs only, the historical average proxy. Gemini only parses intent and cannot provide campaign performance metrics. SQLite stores creator/post history, campaign plans and allocations, versions and prediction records. Current API writes campaign records and allocations; prediction record/model-version history tables exist but are not yet populated automatically.
