"""Train leakage-safe goal models and derive scoreline probabilities."""

from __future__ import annotations

from math import exp, factorial
from pathlib import Path

import joblib
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import PoissonRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "processed" / "match_model_features.csv"
MODEL_DIR = ROOT / "models"

FORBIDDEN = {
    "match_id",
    "kickoff_utc",
    "target_home_goals",
    "target_away_goals",
    "target_goal_total",
    "target_outcome",
}


def poisson_pmf(k: int, lam: float) -> float:
    lam = max(lam, 0.05)
    return exp(-lam) * lam**k / factorial(k)


def scoreline_probs(home_lambda: float, away_lambda: float, max_goals: int = 7) -> dict[str, float | str]:
    home_win = 0.0
    draw = 0.0
    away_win = 0.0
    over_25 = 0.0
    btts = 0.0
    best_score = "0-0"
    best_prob = -1.0

    for home_goals in range(max_goals + 1):
        for away_goals in range(max_goals + 1):
            prob = poisson_pmf(home_goals, home_lambda) * poisson_pmf(away_goals, away_lambda)
            if home_goals > away_goals:
                home_win += prob
            elif away_goals > home_goals:
                away_win += prob
            else:
                draw += prob
            if home_goals + away_goals > 2.5:
                over_25 += prob
            if home_goals > 0 and away_goals > 0:
                btts += prob
            if prob > best_prob:
                best_prob = prob
                best_score = f"{home_goals}-{away_goals}"

    total = home_win + draw + away_win
    return {
        "poisson_home_win_prob": home_win / total,
        "poisson_draw_prob": draw / total,
        "poisson_away_win_prob": away_win / total,
        "poisson_over_2_5_prob": over_25,
        "poisson_btts_prob": btts,
        "poisson_most_likely_score": best_score,
        "poisson_most_likely_score_prob": best_prob,
    }


def make_preprocess(X: pd.DataFrame) -> ColumnTransformer:
    categorical = X.select_dtypes(include=["object", "string"]).columns.tolist()
    numeric = [column for column in X.columns if column not in categorical]
    return ColumnTransformer(
        transformers=[
            ("categorical", OneHotEncoder(handle_unknown="ignore"), categorical),
            ("numeric", StandardScaler(), numeric),
        ]
    )


def fit_model(name: str, estimator, X_train: pd.DataFrame, y_train: pd.Series, X_test: pd.DataFrame, y_test: pd.Series) -> tuple[Pipeline, dict[str, float | str], pd.Series]:
    pipeline = Pipeline([("preprocess", make_preprocess(X_train)), ("model", estimator)])
    pipeline.fit(X_train, y_train)
    preds = pd.Series(pipeline.predict(X_test), index=X_test.index).clip(lower=0.05)
    result = {
        "target": name,
        "mae": mean_absolute_error(y_test, preds),
        "rmse": mean_squared_error(y_test, preds) ** 0.5,
    }
    return pipeline, result, preds


def main() -> None:
    df = pd.read_csv(DATA).sort_values(["round", "kickoff_utc"]).reset_index(drop=True)
    feature_columns = [column for column in df.columns if column not in FORBIDDEN]
    X = df[feature_columns]
    y_home = df["target_home_goals"]
    y_away = df["target_away_goals"]

    split_index = int(len(df) * 0.75)
    X_train, X_test = X.iloc[:split_index], X.iloc[split_index:]
    y_home_train, y_home_test = y_home.iloc[:split_index], y_home.iloc[split_index:]
    y_away_train, y_away_test = y_away.iloc[:split_index], y_away.iloc[split_index:]
    holdout = df.iloc[split_index:].copy()

    estimators = {
        "poisson_regressor": PoissonRegressor(alpha=0.1, max_iter=1000),
        "random_forest_regressor": RandomForestRegressor(n_estimators=80, min_samples_leaf=8, random_state=42, n_jobs=1),
    }

    results: list[dict[str, float | str]] = []
    fitted: dict[str, Pipeline] = {}
    prediction_store: dict[str, pd.Series] = {}

    for model_name, estimator in estimators.items():
        home_pipeline, home_result, home_preds = fit_model(f"{model_name}_home_goals", clone(estimator), X_train, y_home_train, X_test, y_home_test)
        away_pipeline, away_result, away_preds = fit_model(f"{model_name}_away_goals", clone(estimator), X_train, y_away_train, X_test, y_away_test)
        results.extend([home_result, away_result])
        fitted[f"{model_name}_home"] = home_pipeline
        fitted[f"{model_name}_away"] = away_pipeline
        prediction_store[f"{model_name}_home"] = home_preds
        prediction_store[f"{model_name}_away"] = away_preds

    results_df = pd.DataFrame(results)
    results_df["model"] = results_df["target"].str.replace("_home_goals", "", regex=False).str.replace("_away_goals", "", regex=False)
    aggregate = results_df.groupby("model")[["mae", "rmse"]].mean().sort_values("rmse")
    best_model = aggregate.index[0]

    home_pred = prediction_store[f"{best_model}_home"]
    away_pred = prediction_store[f"{best_model}_away"]
    probability_rows = []
    for idx, row in holdout.iterrows():
        probs = scoreline_probs(home_pred.loc[idx], away_pred.loc[idx])
        probability_rows.append(
            {
                "match_id": row["match_id"],
                "round": row["round"],
                "home_team": row["home_team"],
                "away_team": row["away_team"],
                "actual_score": f"{int(row['target_home_goals'])}-{int(row['target_away_goals'])}",
                "actual_outcome": row["target_outcome"],
                "predicted_home_goals": round(home_pred.loc[idx], 3),
                "predicted_away_goals": round(away_pred.loc[idx], 3),
                **{key: round(value, 4) if isinstance(value, float) else value for key, value in probs.items()},
            }
        )

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    results_df.to_csv(MODEL_DIR / "goal_model_results.csv", index=False)
    aggregate.to_csv(MODEL_DIR / "goal_model_results_summary.csv")
    pd.DataFrame(probability_rows).to_csv(MODEL_DIR / "goal_model_holdout_predictions.csv", index=False)
    joblib.dump({"model_name": best_model, "home_model": fitted[f"{best_model}_home"], "away_model": fitted[f"{best_model}_away"]}, MODEL_DIR / "goal_model_pipeline.joblib")

    print("Goal model summary:")
    print(aggregate)
    print(f"\nSaved best goal model: {best_model}")


if __name__ == "__main__":
    main()
