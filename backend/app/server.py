"""
Flask API for the Chatbot Quality Analyzer.

Endpoints
---------
GET  /api/health         - basic health check
POST /api/analyze        - score a single (customer_message, bot_response) pair
GET  /api/stats          - aggregate stats for the dashboard
GET  /api/conversations  - paginated/filterable conversation list
"""
import json
from pathlib import Path

import joblib
import pandas as pd
from flask import Flask, jsonify, request

from quality_rules import flag_issues

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "conversations.csv"
MODELS_DIR = BASE_DIR / "app" / "models"

app = Flask(__name__)

# --- load data + models once at startup ---
df = pd.read_csv(DATA_PATH, parse_dates=["timestamp"])
quality_model = joblib.load(MODELS_DIR / "quality_model.joblib")
sentiment_model = joblib.load(MODELS_DIR / "sentiment_model.joblib")
with open(MODELS_DIR / "metrics.json") as f:
    MODEL_METRICS = json.load(f)


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response


@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "conversations_loaded": len(df)})


@app.route("/api/analyze", methods=["POST", "OPTIONS"])
def analyze():
    if request.method == "OPTIONS":
        return "", 204

    payload = request.get_json(force=True) or {}
    customer_message = (payload.get("customer_message") or "").strip()
    bot_response = (payload.get("bot_response") or "").strip()
    response_time_seconds = payload.get("response_time_seconds")

    if not customer_message or not bot_response:
        return jsonify({"error": "customer_message and bot_response are required"}), 400

    quality_pred = quality_model.predict([bot_response])[0]
    quality_proba = quality_model.predict_proba([bot_response])[0]
    quality_confidence = float(max(quality_proba))

    sentiment_pred = sentiment_model.predict([customer_message])[0]
    sentiment_proba = sentiment_model.predict_proba([customer_message])[0]
    sentiment_confidence = float(max(sentiment_proba))

    issues = flag_issues(customer_message, bot_response, response_time_seconds)

    suggestions = []
    codes = {i["code"] for i in issues}
    if "generic_unhelpful_response" in codes:
        suggestions.append("Replace the generic deflection with a specific next step or answer.")
    if "no_clear_resolution" in codes:
        suggestions.append("State clearly what action was taken (refund issued, password reset, etc.).")
    if "too_short" in codes:
        suggestions.append("Expand the response - confirm you understood the issue before closing it out.")
    if "slow_response" in codes:
        suggestions.append("Investigate why this response took longer than the 45s target.")
    if not suggestions:
        suggestions.append("No major issues detected - response looks clear and actionable.")

    return jsonify({
        "quality_label": quality_pred,
        "quality_confidence": round(quality_confidence, 3),
        "sentiment_label": sentiment_pred,
        "sentiment_confidence": round(sentiment_confidence, 3),
        "issues": issues,
        "suggestions": suggestions,
    })


@app.route("/api/stats")
def stats():
    total = len(df)
    quality_counts = df["quality_label"].value_counts().to_dict()
    sentiment_counts = df["sentiment_label"].value_counts().to_dict()
    category_counts = df["category"].value_counts().to_dict()

    resolution_rate = round(float(df["resolved"].mean()) * 100, 1)
    escalation_rate = round(float(df["escalated"].mean()) * 100, 1)
    avg_response_time = round(float(df["response_time_seconds"].mean()), 1)

    # issue tag frequency
    issue_series = df["issue_tags"].fillna("").apply(lambda s: s.split(";") if s else [])
    all_issues = [tag for tags in issue_series for tag in tags if tag]
    issue_counts = pd.Series(all_issues).value_counts().to_dict() if all_issues else {}

    # daily trend of average quality (numeric mapping) over last 30 days
    quality_score_map = {"Good": 2, "Needs Improvement": 1, "Poor": 0}
    df_trend = df.copy()
    df_trend["quality_score"] = df_trend["quality_label"].map(quality_score_map)
    df_trend["date"] = df_trend["timestamp"].dt.date.astype(str)
    daily = (
        df_trend.groupby("date")
        .agg(avg_quality_score=("quality_score", "mean"), conversations=("conversation_id", "count"))
        .reset_index()
        .sort_values("date")
    )
    trend = daily.tail(30).to_dict(orient="records")

    return jsonify({
        "total_conversations": total,
        "quality_distribution": quality_counts,
        "sentiment_distribution": sentiment_counts,
        "category_distribution": category_counts,
        "resolution_rate_pct": resolution_rate,
        "escalation_rate_pct": escalation_rate,
        "avg_response_time_seconds": avg_response_time,
        "issue_frequency": issue_counts,
        "daily_trend": trend,
        "model_metrics": {
            "quality_model_accuracy": MODEL_METRICS["quality_model"]["accuracy"],
            "sentiment_model_accuracy": MODEL_METRICS["sentiment_model"]["accuracy"],
        },
    })


@app.route("/api/conversations")
def conversations():
    quality = request.args.get("quality")
    sentiment = request.args.get("sentiment")
    category = request.args.get("category")
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 20))

    filtered = df
    if quality:
        filtered = filtered[filtered["quality_label"] == quality]
    if sentiment:
        filtered = filtered[filtered["sentiment_label"] == sentiment]
    if category:
        filtered = filtered[filtered["category"] == category]

    total = len(filtered)
    start = (page - 1) * page_size
    end = start + page_size
    page_df = filtered.sort_values("timestamp", ascending=False).iloc[start:end]

    records = json.loads(page_df.to_json(orient="records", date_format="iso"))

    return jsonify({
        "total": total,
        "page": page,
        "page_size": page_size,
        "results": records,
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=False)
