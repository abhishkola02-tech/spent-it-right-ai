# Spend It Right AI
### AI-Native Influencer Campaign Planning & Budget Optimization Platform

**Spend It Right AI** transforms a natural-language campaign goal and budget into a unified, explainable, risk-audited influencer plan powered by **three cooperating AI agents** and a **chronologically validated scikit-learn ML pipeline**.

---

## Key Highlights

- **3 Specialized AI Agents + Orchestrator**
  - **Trend Scout:** Real OLS time-series trend slope & 1-period forecast across observed content categories (`INvideos.csv`).
  - **Influencer Intel:** Real `scikit-learn` regression pipeline (`Random Forest Regressor` selected over `Gradient Boosting` and `Extra Trees` by chronological log-RMSE) predicting views, engagement rate, and **80% prediction intervals**.
  - **Campaign Auditor:** Real `Isolation Forest` outlier detector + z-scores + volatility consistency (CV) + brand-safety rules. Flags are framed strictly as *indicators for review, not proof of fraud*.
  - **Central Campaign Planner:** Detects and resolves inter-agent disagreements (e.g., high predicted reach vs. flagged audit risk).
- **Constrained Budget Optimization**
  - Hard guarantee: `allocated_budget <= total_budget` for ₹10,00,000, ₹6,00,000, or custom budgets.
  - 5 strategies: `balanced`, `max_reach`, `max_engagement`, `low_risk`, `affordable`.
  - Benchmarks every plan against a **Most-Followed-Creators Baseline** under identical budget and simulated prices.
- **True Natural-Language Campaign Copilot**
  - Commands like *"Reduce my budget to 6 lakhs"*, *"Remove Creator_003"*, *"Find creators with better engagement"*, *"Show me a more affordable campaign"*, and *"Why did you reject this creator?"* mutate campaign state, persist changes, and re-run optimization.
- **Strict Data Transparency**
  - Every metric is tagged: **Observed** (dataset), **ML Predicted** (scikit-learn), **Simulated** (creator pricing & audience proxy), or **Estimated** (trend forecast & audit score). All creators are anonymized (`Creator_001`…).

---

## Architecture

```text
├── backend/
│   ├── app/
│   │   ├── main.py                    # FastAPI entry, CORS, /health, OpenAPI
│   │   ├── config.py                  # Env config
│   │   ├── database/connection.py     # MongoDB Atlas + local JSON fallback
│   │   ├── schemas/                   # Pydantic request/response models
│   │   ├── agents/
│   │   │   ├── trend_scout.py         # Agent 1: time-series trend analysis
│   │   │   ├── influencer_intel.py    # Agent 2: ML forecast wrapper
│   │   │   ├── campaign_auditor.py    # Agent 3: Isolation Forest + rules
│   │   │   └── campaign_planner.py    # Orchestrator + conflict resolution + NL
│   │   ├── ml/
│   │   │   ├── prepare_data.py        # Dedupe, anonymize, causal lag features
│   │   │   ├── train_model.py         # Chronological split + 4-test validation
│   │   │   ├── evaluate.py            # Prints validation report
│   │   │   └── predict.py             # Vectorized inference API
│   │   ├── services/
│   │   │   ├── budget_optimizer.py    # Constrained optimizer + baseline
│   │   │   └── nl_parser.py           # Deterministic NLP + optional Gemini API
│   │   └── routes/                    # campaigns, influencers, predictions, agents
│   ├── datasets/
│   │   ├── raw/INvideos.csv           # Public Kaggle YouTube India Trending
│   │   ├── processed/                 # Clean anonymized CSVs
│   │   └── DATASET_CARD.md            # Source, anti-leakage rules & limitations
│   ├── models/                        # Saved .joblib models & metrics.json
│   ├── tests/run_smoke.py             # End-to-end verification suite
│   └── requirements.txt
├── frontend/                          # React + Vite + TypeScript + Tailwind + Recharts
│   └── src/
│       ├── api/client.ts              # Same-origin API client
│       ├── components/                # Landing, AgentsPanel, CreatorCard, BudgetCharts,
│       │                              # ComparisonView, CopilotPanel, ApprovalView, ErrorBoundary
│       ├── types/index.ts
│       └── utils/format.ts
├── Dockerfile                         # Single-server multi-stage container build
├── render.yaml                        # Single-server Render deployment spec
├── start.ps1                          # One-command local single-server launcher
└── docs/
    ├── REPORT.pdf                     # 4-page hackathon technical report
    └── DEMO_SCRIPT.md                 # 2-minute demo video script
```

---

## Real ML Validation Results (Strict Chronological Split)

- **Train:** 12,198 older posts (`2017-11-07` to `2018-04-25`)
- **Test:** 3,050 unseen newer posts (`2018-04-25` to `2018-06-13`)

| Model / Baseline | MAE (Views) | RMSE (Views) | Raw R² | Log-R² | MedAPE |
|---|---:|---:|---:|---:|---:|
| **Random Forest Regressor (Selected)** | **473,828** | 1,738,587 | 0.307 | **0.618** | **41.7%** |
| Gradient Boosting Regressor | 472,289 | 1,692,168 | 0.343 | 0.613 | 41.8% |
| Extra Trees Regressor | 473,572 | 1,729,414 | 0.314 | 0.617 | 42.4% |
| Baseline: Creator Recent 3-Post Avg | 534,010 | 1,691,718 | 0.344 | 0.512 | 45.1% |
| Baseline: Zero-Shot Heuristic (LLM Proxy) | 753,658 | 2,013,285 | 0.070 | -0.110 | 97.1% |

- **Interval Calibration (Test 4):** Claimed **80.0%** → Actual empirical coverage on unseen future posts: **79.15%** (`quantile_gb`; conformal residual backup achieved **82.00%**).
- **Vs. Recent Average (Views):** **+11.27%** MAE reduction, **+11.47%** log-RMSE reduction.
- **Engagement Rate Model (Honest Note):** Gradient Boosting achieves `R² = 0.674` and `MAE = 0.76%`, slightly behind the creator recent-average baseline (`MAE = 0.72%`).

---

## Quick Start (Single Server — Local)

```powershell
.\start.ps1
```

That builds the frontend bundle if needed and starts **one** FastAPI server serving both the React UI and API on `http://127.0.0.1:8000`:
- **Web App:** `http://127.0.0.1:8000/`
- **API Docs:** `http://127.0.0.1:8000/docs`
- **Health Check:** `http://127.0.0.1:8000/health`

To reproduce the dataset/model pipeline from scratch:
```powershell
# Optional: raw INvideos.csv (59.6 MB) is excluded from Git via .gitignore.
# Download from https://www.kaggle.com/datasets/datasnaek/youtube-new into backend/datasets/raw/INvideos.csv
cd backend
python -m pip install -r requirements.txt
# python -m app.ml.prepare_data
# python -m app.ml.train_model
python -m app.ml.evaluate
python -m tests.run_smoke
```

### Optional Environment Variables (`backend/.env` from `.env.example`)
- `MONGODB_URI` — MongoDB Atlas URI (falls back cleanly to local JSON store if empty).
- `GEMINI_API_KEY` — optional Gemini API key for enhanced NL brief parsing & live LLM baseline benchmark.
- `CORS_ORIGINS` — comma-separated allowed origins (only needed for cross-origin access; single-server is same-origin).

---

## Single-Server Deployment (Docker / Render)

- Deploy the repo root using `render.yaml` and `Dockerfile` (multi-stage build compiles `frontend/dist` and serves UI + FastAPI API from one container on `$PORT`, health check `/health`).
- Set `MONGODB_URI` in Render if using MongoDB Atlas.

---

## Honest Limitations

1. Source dataset (`INvideos.csv`) spans 2017–2018 and includes trending-feed selection bias.
2. Raw subscriber counts are unavailable, so the most-followed baseline uses a documented **Simulated Audience Proxy**.
3. Collaboration fees in INR are **simulated** using representative Indian creator CPM bands.
4. Statistical anomaly flags highlight unusual patterns for human review — **never proof of fraud**.
