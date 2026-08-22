# Chatbot Quality Analyzer

An ML-powered QA tool that scores customer-support chatbot conversations for
**response quality** and **customer sentiment**, flags specific issues with an
explainable rule layer, and visualizes trends across a support queue.

This project grew directly out of my work as an **AI Chatbot Analyst at
24/7.ai**, where I manually reviewed chatbot conversations for quality and
recurring errors. I built this to explore how much of that review process
could be automated with a small, fast, explainable ML pipeline instead of
doing it by hand.


## What it does

- **Quality classification** — a TF-IDF + Logistic Regression model reads a
  bot's response and classifies it as `Good`, `Needs Improvement`, or `Poor`
  (96.7% test accuracy on the labeled set).
- **Sentiment detection** — a second model reads the *customer's* message and
  classifies their tone as `Positive`, `Neutral`, or `Negative` (92.5% test
  accuracy), independent of how the bot responded.
- **Explainable rule checks** — alongside the ML prediction, a rule layer
  flags concrete, human-readable issues: generic/deflecting language, no
  clear resolution, slow response time, unnecessary escalation, responses
  that are too short — the kind of checklist a human QA reviewer would use.
- **Dashboard** — aggregate KPIs (resolution rate, escalation rate, average
  response time), quality/sentiment/category breakdowns, top recurring
  issues, and a 30-day quality trend line.
- **Live analyzer** — paste any customer message + bot response and get an
  instant score, flagged issues, and concrete suggestions for improving the
  response.


## Why these design choices

- **TF-IDF + Logistic Regression over a large transformer model.** For short,
  templated support responses, a linear model on n-gram features trains in
  seconds, is trivial to explain to a non-technical stakeholder ("these words
  push it toward Poor"), and reaches strong accuracy — a heavyweight model
  would add latency and cost for no real accuracy gain at this scale.
- **ML + rules together, not just ML.** The rule layer catches obvious,
  explicit issues (a response under 8 words, no resolution language) that
  don't need a trained model and gives a human-readable *reason* alongside
  the model's prediction — this mirrors how real QA/analyst workflows
  combine statistical scoring with an explicit checklist.
- **No frontend build step.** The dashboard is hand-written HTML/CSS/JS
  rendering plain SVG charts — no chart library, no bundler. It runs by
  opening a file and starting one static server; nothing to `npm install`
  or configure.
- **Synthetic but structured dataset.** `generate_dataset.py` builds 600
  labeled conversations across 5 categories with independently-varied
  tone (for sentiment) and response quality, plus realistic label noise
  (~6-8%) to avoid an unrealistically perfect, unrealistic model.

## Tech stack

| Layer | Tools |
|---|---|
| ML / data | Python, scikit-learn, pandas, NumPy, joblib |
| API | Flask (REST JSON API) |
| Frontend | HTML5, CSS3, vanilla JavaScript, hand-rolled SVG charts |
| Data | Synthetic labeled dataset (CSV), 600 conversations |

## Project structure

```
chatbot-quality-analyzer/
├── backend/
│   ├── app/
│   │   ├── generate_dataset.py   # builds the labeled conversation dataset
│   │   ├── train_model.py        # trains + saves the two ML models
│   │   ├── quality_rules.py      # rule-based issue detection
│   │   ├── server.py             # Flask API (analyze / stats / conversations)
│   │   └── models/                # saved model files + metrics.json
│   ├── data/conversations.csv
│   └── requirements.txt
├── frontend/
│   ├── index.html
│   ├── styles.css
│   ├── charts.js                 # reusable SVG bar/line chart renderers
│   └── app.js                    # dashboard + analyzer logic
└── docs/                         # README screenshots
```

## Running it locally

**Backend**

```bash
cd backend
pip install -r requirements.txt
python app/generate_dataset.py   # generates backend/data/conversations.csv
python app/train_model.py        # trains and saves the models
python app/server.py             # starts the API on http://localhost:5001
```

**Frontend** (in a second terminal)

```bash
cd frontend
npx http-server -p 8080          # or: python -m http.server 8080
```

Then open `http://localhost:8080` in your browser.

## API reference

| Endpoint | Method | Description |
|---|---|---|
| `/api/health` | GET | Health check |
| `/api/analyze` | POST | `{customer_message, bot_response}` → quality/sentiment scores, issues, suggestions |
| `/api/stats` | GET | Aggregate stats for the dashboard |
| `/api/conversations` | GET | Paginated conversation list, filterable by `quality`, `sentiment`, `category` |

## Possible next steps

- Swap the synthetic dataset for a real (anonymized) support log export.
- Add authentication and per-agent breakdowns for team-level QA reporting.
- Track model drift over time as new conversations come in.
