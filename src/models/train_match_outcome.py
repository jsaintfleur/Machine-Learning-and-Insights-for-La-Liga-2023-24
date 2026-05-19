"""Train a leakage-safe match outcome model.

Run after building processed data:

    python3 src/data/build_intelligence_tables.py
    python3 src/models/train_match_outcome.py

This script intentionally excludes target-match goals, target-match xG, and
other post-match fields from the feature matrix.
"""

from __future__ import annotations

from pathlib import Path

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score, log_loss
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "processed" / "match_model_features.csv"
MODEL_DIR = ROOT / "models"


TARGET = "target_outcome"
FORBIDDEN = {
    "match_id",
    "kickoff_utc",
    "target_home_goals",
    "target_away_goals",
    "target_goal_total",
    TARGET,
}


def main() -> None:
    df = pd.read_csv(DATA).sort_values(["round", "kickoff_utc"]).reset_index(drop=True)
    feature_columns = [column for column in df.columns if column not in FORBIDDEN]
    X = df[feature_columns]
    y = df[TARGET]

    split_index = int(len(df) * 0.75)
    X_train, X_test = X.iloc[:split_index], X.iloc[split_index:]
    y_train, y_test = y.iloc[:split_index], y.iloc[split_index:]

    categorical = X.select_dtypes(include=["object", "string"]).columns.tolist()
    numeric = [column for column in X.columns if column not in categorical]

    preprocess = ColumnTransformer(
        transformers=[
            ("categorical", OneHotEncoder(handle_unknown="ignore"), categorical),
            ("numeric", StandardScaler(), numeric),
        ]
    )

    models = {
        "majority_baseline": DummyClassifier(strategy="most_frequent"),
        "logistic_regression": LogisticRegression(max_iter=2000),
        "random_forest": RandomForestClassifier(
            n_estimators=300,
            min_samples_leaf=6,
            random_state=42,
            class_weight="balanced_subsample",
        ),
    }

    results: list[dict[str, float | str]] = []
    best_name = ""
    best_pipeline: Pipeline | None = None
    best_log_loss = float("inf")

    for name, estimator in models.items():
        pipeline = Pipeline([("preprocess", preprocess), ("model", estimator)])
        pipeline.fit(X_train, y_train)
        predictions = pipeline.predict(X_test)
        probabilities = pipeline.predict_proba(X_test)
        labels = pipeline.classes_
        score_log_loss = log_loss(y_test, probabilities, labels=labels)
        result = {
            "model": name,
            "accuracy": accuracy_score(y_test, predictions),
            "macro_f1": f1_score(y_test, predictions, average="macro"),
            "log_loss": score_log_loss,
        }
        results.append(result)
        print(f"\n{name}")
        print(result)
        print(classification_report(y_test, predictions, zero_division=0))
        report = classification_report(y_test, predictions, output_dict=True, zero_division=0)
        pd.DataFrame(report).transpose().to_csv(MODEL_DIR / f"{name}_classification_report.csv")
        matrix = confusion_matrix(y_test, predictions, labels=labels)
        pd.DataFrame(matrix, index=[f"actual_{label}" for label in labels], columns=[f"pred_{label}" for label in labels]).to_csv(
            MODEL_DIR / f"{name}_confusion_matrix.csv"
        )
        if score_log_loss < best_log_loss and name != "majority_baseline":
            best_log_loss = score_log_loss
            best_name = name
            best_pipeline = pipeline

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(results).to_csv(MODEL_DIR / "match_outcome_model_results.csv", index=False)
    if best_pipeline is not None:
        joblib.dump(best_pipeline, MODEL_DIR / "match_outcome_pipeline.joblib")
        print(f"\nSaved best model: {best_name}")


if __name__ == "__main__":
    main()
