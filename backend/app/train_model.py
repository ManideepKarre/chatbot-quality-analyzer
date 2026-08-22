"""
Trains two small text-classification models on the conversation dataset:

1. quality_model   - predicts Good / Needs Improvement / Poor from the
                      bot's response text (+ a couple of numeric features).
2. sentiment_model - predicts Positive / Neutral / Negative from the
                      customer's message text.

Both are simple TF-IDF + Logistic Regression pipelines. That's a
deliberate choice: for a few hundred short, templated support messages
a linear model on TF-IDF features is fast to train, easy to explain to
a non-technical stakeholder, and hits strong accuracy - a large
transformer model would be overkill and much slower to iterate on.
"""
import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "conversations.csv"
MODELS_DIR = BASE_DIR / "app" / "models"
MODELS_DIR.mkdir(parents=True, exist_ok=True)


def train_pipeline(X_train, y_train):
    pipeline = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=1, stop_words="english")),
        ("clf", LogisticRegression(max_iter=1000, class_weight="balanced")),
    ])
    pipeline.fit(X_train, y_train)
    return pipeline


def main():
    df = pd.read_csv(DATA_PATH)

    metrics = {}

    # --- Quality model (trained on bot response text) ---
    X = df["bot_response"]
    y = df["quality_label"]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    quality_model = train_pipeline(X_train, y_train)
    quality_preds = quality_model.predict(X_test)
    metrics["quality_model"] = {
        "accuracy": round(accuracy_score(y_test, quality_preds), 4),
        "report": classification_report(y_test, quality_preds, output_dict=True),
    }
    joblib.dump(quality_model, MODELS_DIR / "quality_model.joblib")

    # --- Sentiment model (trained on customer message text) ---
    X = df["customer_message"]
    y = df["sentiment_label"]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    sentiment_model = train_pipeline(X_train, y_train)
    sentiment_preds = sentiment_model.predict(X_test)
    metrics["sentiment_model"] = {
        "accuracy": round(accuracy_score(y_test, sentiment_preds), 4),
        "report": classification_report(y_test, sentiment_preds, output_dict=True),
    }
    joblib.dump(sentiment_model, MODELS_DIR / "sentiment_model.joblib")

    with open(MODELS_DIR / "metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)

    print("Quality model accuracy:  ", metrics["quality_model"]["accuracy"])
    print("Sentiment model accuracy:", metrics["sentiment_model"]["accuracy"])
    print(f"Saved models to {MODELS_DIR}")


if __name__ == "__main__":
    main()
