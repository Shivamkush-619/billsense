# BillSense — Architecture & Design Notes

This document explains how BillSense is designed — useful for
presentations, vivas, and interviews.

## 1. High-Level Flow

```
CSV file ──► Flask API ──► pandas DataFrame
                             │
                             ▼
              expense_classifier.predict()  (rules → ML fallback)
                             │
                             ▼
                    categorized DataFrame
                             │
              ┌──────────────┼──────────────┐
              ▼              ▼              ▼
        monthly trend   top vendors    overspend alerts
              │              │              │
              └──────────────┼──────────────┘
                             ▼
                     JSON ──► Chart.js dashboard
                             └──► monthly report endpoint
```

## 2. Components

### 2.1 Web Layer (`app.py`)
- Flask serves the single-page dashboard (`templates/index.html`).
- `/api/upload` accepts a CSV, validates columns, normalizes types,
  categorizes rows, and stores the DataFrame in app config (in-memory
  store — swap for SQLite in production).
- `/api/analyze` returns all dashboard data as JSON.
- `/api/report` returns a plain-text monthly summary.

### 2.2 ML Layer (`analyzer/expense_classifier.py`)
**Hybrid classification** — why both?

| | Keyword rules | ML fallback |
|---|---|---|
| Speed | instant | milliseconds |
| Explainability | perfect (obvious match) | probabilistic |
| Coverage | only known keywords | generalizes to unseen text |

Flow per expense description:
1. Try each regex rule ("electric", "rent", "google ads", ...).
   First match wins (confidence 1.0).
2. No rule matched → TF-IDF vectorize (unigrams + bigrams) →
   Logistic Regression predicts category with a confidence score.

**Training data:** a small built-in labelled set (~22 examples).
In production this would be replaced by the owner's own corrected
history, forming an active-learning loop.

### 2.3 Analytics Layer (`analyzer/insights.py`)
- Monthly trend: `groupby` on month period.
- Category breakdown: `groupby` on category, sorted descending.
- Top vendors: heuristic vendor extraction (first two words of the
  description, title-cased) then grouped sum.
- Overspend alerts: pivot table of category × month; any category whose
  latest month grew more than **40%** over the previous month is flagged.

### 2.4 Frontend (`static/app.js`, Chart.js)
- Uploads via `FormData` → parses the JSON summary → calls
  `/api/analyze` → renders KPI cards, alert banners, a line chart
  (trend), a doughnut chart (categories), a vendor table, and fetches
  the monthly report on demand.

## 3. Design Decisions

| Decision | Rationale |
|----------|-----------|
| CSV input first | Simpler, deterministic demo; OCR/PDF is a stretch goal |
| Rules before ML | Explainable, zero false-positive risk on obvious cases |
| In-memory storage | Keeps the demo dependency-free; SQLite is the next step |
| Server-side analytics | pandas is far more capable than re-implementing it in JS |
| Threshold 40% | Deliberately conservative to avoid alert fatigue |

## 4. Limitations & Roadmap

1. **Single-user, in-memory** — data is lost on restart (fix: SQLite).
2. **Vendor detection is heuristic** — real invoices should carry a
   vendor column, or use NER.
3. **No auth** — add Flask-Login before any public deployment.
4. **No tests yet** — a good first contribution: `pytest` for the
   classifier and insights modules.

## 5. Demo Script (for your viva)

1. `python app.py` → open http://localhost:5000
2. Upload `data/sample_expenses.csv` — 24 transactions parsed.
3. Point at the KPI row: total spend, count, category count.
4. Show the trend line (July vs August).
5. Show the **Marketing** overspend alert — August marketing spend
   spiked in the sample data on purpose.
6. Click **Generate report** — walk through the accountant-ready text.