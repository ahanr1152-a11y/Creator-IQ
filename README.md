# CreatorIQ AI

**Smarter Creators. Smarter Campaigns. Smarter Spending.** An EnCode 2027 “Spend It Right” creator planning copilot. This repository includes an operational React/FastAPI application, SQLite persistence, data import and ML training pipeline, three planning agents, Gemini intent integration, and clearly separated demo records.

## Features

- Campaign plan generation, natural-language follow-up recalculation, approval and history.
- Historical topic momentum, creator reliability/brand fit review, and constrained budget selection.
- Optional Gemini campaign intent parsing; deterministic workflow works without a key.
- Random forest post-view regression with prior-post features and a chronologically calibrated residual interval.
- Dashboard, planner, creators, trends, auditor, optimizer, analytics, history, settings and landing page.
- Explicit model-unavailable behavior. Demo proxy forecasts and prices carry visible labels.

## Stack and structure

React 19, Vite, Tailwind 4, Framer Motion, Recharts, React Router and Axios; Python 3.11+, FastAPI, Pydantic 2, SQLAlchemy 2, SQLite, Pandas, NumPy, scikit-learn and Joblib.

```text
backend/{agents,ml,services,database,schemas,tests}/
frontend/src/{components,pages,hooks,services}/
data/raw/       # permitted source data only; never demo data
models/         # locally trained artifacts, gitignored
docs/           # architecture, dataset, evaluation, limitations, demo, report
```

See [architecture](docs/architecture.md) for the system diagram.

## Run locally

Use Python 3.11 or 3.12 for broad scientific-package wheel availability and Node 20+.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn main:app --reload --port 8000
```

In another terminal:

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Open `http://localhost:5173`; API docs are at `http://localhost:8000/docs`. SQLite initializes on API startup. The frontend expects `VITE_API_URL=http://localhost:8000/api`.

## Real data and model

No public dataset or creator prices are bundled. Obtain permitted/anonymized post-level records with the columns in [dataset.md](docs/dataset.md). Import through `POST /api/data/import` as `{ "records": [{"creator_id":"anon-1","post_id":"p1","platform":"instagram","publish_date":"2025-01-01T12:00:00Z","content_category":"beauty","views":1234,"likes":90,"comments":8,"followers":12000,"data_collected_at":"2025-02-01T12:00:00Z"}] }`. Save an equivalent CSV, then from `backend/`:

```powershell
python -m ml.train ..\data\raw\posts.csv
python -m ml.evaluate
```

Training requires at least 20 generated creator-history examples and rejects invalid schemas. Metrics appear only after running evaluation on supplied data. Model predictions remain unavailable until the artifact exists. The evaluation protocol and outstanding hackathon comparisons are documented in [model-evaluation.md](docs/model-evaluation.md).

### Public influencer engagement snapshot

The project includes a reproducible fetch-and-anonymize workflow for Tyler Horan’s public Zenodo dataset, *Sponsored and Unsponsored Posts on Instagram* (DOI `10.5281/zenodo.5082114`). It contains 29,425 sponsored and 28,779 unsponsored posts collected during 2020-04-15–2020-05-15, with creator ID, follower count, likes and comments. From `backend/`, run:

```powershell
python -m ml.fetch_influencers
```

The script verifies the Zenodo-reported CC BY license before downloading, keeps raw rows in memory only, hashes creator IDs, and writes aggregated summaries to `data/processed/creator_engagement_snapshot.csv`. The Creator Intelligence page then displays this real historical engagement shortlist. Attribute the source to Tyler Horan, 2021, DOI `10.5281/zenodo.5082114`, CC BY 4.0. The dataset has no categories, per-post timestamps, video views, or creator rates; it supports historical likes/comments-per-follower comparison only. It does not train the view-prediction model and cannot produce a priced campaign plan by itself. Its age and single-month window limit present-day relevance.

## Gemini

Set `GEMINI_API_KEY` in `backend/.env` to enable optional structured brief parsing. `GEMINI_MODEL` defaults to `gemini-2.0-flash`. Without a key or when the service fails, deterministic parsing is used. Gemini never supplies performance numbers. Never set secrets in `frontend/.env` or commit `.env`.

## Tests

```powershell
cd backend
pytest -q
cd ..\frontend
npm test
npm run build
```

## Deployment

Frontend includes `frontend/vercel.json` for SPA routing. Set Vercel `VITE_API_URL` to the deployed backend URL plus `/api`. Backend has a Render `Procfile`; use `uvicorn main:app --host 0.0.0.0 --port $PORT`, set `CORS_ORIGINS` to the exact frontend origin, and configure `DATABASE_URL` with a persistent production database if the host filesystem is ephemeral. `GET /api/health` is the health check. SQLite is intended for local development. Add access control before production use.

## Known limitations

No live trend provider, genuine public dataset, real creator rate source, auth/multi-tenancy, migrations, post-campaign outcomes, causal uplift, LLM numerical baseline, or most-followed backtest are provided. Review [limitations.md](docs/limitations.md) and [demo-script.md](docs/demo-script.md).
