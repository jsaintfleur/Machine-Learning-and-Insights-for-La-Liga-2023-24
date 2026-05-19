"""Generate fast Poisson scoreline probabilities from pre-match features."""

from __future__ import annotations

import csv
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "processed" / "match_model_features.csv"
MODEL_DIR = ROOT / "models"


def number(value: object, default: float = 0.0) -> float:
    try:
        value = str(value).strip()
        return float(value) if value else default
    except (TypeError, ValueError):
        return default


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig", errors="replace") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, object]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def poisson_pmf(k: int, lam: float) -> float:
    lam = max(0.05, min(lam, 4.5))
    return math.exp(-lam) * lam**k / math.factorial(k)


def scoreline_probs(home_lambda: float, away_lambda: float, max_goals: int = 8) -> dict[str, float | str]:
    home_win = draw = away_win = over_25 = btts = 0.0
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
        "poisson_home_win_prob": round(home_win / total, 4),
        "poisson_draw_prob": round(draw / total, 4),
        "poisson_away_win_prob": round(away_win / total, 4),
        "poisson_over_2_5_prob": round(over_25, 4),
        "poisson_btts_prob": round(btts, 4),
        "poisson_most_likely_score": best_score,
        "poisson_most_likely_score_prob": round(best_prob, 4),
    }


def predicted_goals(row: dict[str, str], league_home_goals: float, league_away_goals: float) -> tuple[float, float]:
    home_xg = number(row["home_xg_for_last5"], league_home_goals)
    away_xg = number(row["away_xg_for_last5"], league_away_goals)
    home_attack = home_xg if home_xg > 0 else league_home_goals
    away_attack = away_xg if away_xg > 0 else league_away_goals
    home_def_allowed = number(row["home_xg_against_last5"], league_away_goals) or league_away_goals
    away_def_allowed = number(row["away_xg_against_last5"], league_home_goals) or league_home_goals
    elo_delta = number(row["elo_delta_pre"]) / 400
    home_rest_edge = max(min(number(row["rest_days_delta"]) * 0.025, 0.12), -0.12)
    travel_boost = min(number(row["away_travel_km"]) / 6000, 0.18)

    home_lambda = 0.45 * home_attack + 0.35 * away_def_allowed + 0.20 * league_home_goals
    away_lambda = 0.45 * away_attack + 0.35 * home_def_allowed + 0.20 * league_away_goals
    home_lambda *= 1 + max(min(elo_delta, 0.22), -0.18) + home_rest_edge + travel_boost
    away_lambda *= 1 - max(min(elo_delta, 0.22), -0.18) - home_rest_edge * 0.5
    return round(max(home_lambda, 0.15), 3), round(max(away_lambda, 0.15), 3)


def main() -> None:
    rows = read_csv(DATA)
    split_index = int(len(rows) * 0.75)
    train = rows[:split_index]
    holdout = rows[split_index:]
    league_home_goals = sum(number(row["target_home_goals"]) for row in train) / len(train)
    league_away_goals = sum(number(row["target_away_goals"]) for row in train) / len(train)

    predictions = []
    absolute_errors = []
    for row in holdout:
        home_lambda, away_lambda = predicted_goals(row, league_home_goals, league_away_goals)
        probs = scoreline_probs(home_lambda, away_lambda)
        actual_home = number(row["target_home_goals"])
        actual_away = number(row["target_away_goals"])
        absolute_errors.extend([abs(actual_home - home_lambda), abs(actual_away - away_lambda)])
        predictions.append(
            {
                "match_id": row["match_id"],
                "round": row["round"],
                "home_team": row["home_team"],
                "away_team": row["away_team"],
                "actual_score": f"{int(actual_home)}-{int(actual_away)}",
                "actual_outcome": row["target_outcome"],
                "predicted_home_goals": home_lambda,
                "predicted_away_goals": away_lambda,
                **probs,
            }
        )

    mae = sum(absolute_errors) / len(absolute_errors)
    write_csv(MODEL_DIR / "goal_model_holdout_predictions.csv", predictions, list(predictions[0].keys()))
    write_csv(
        MODEL_DIR / "goal_model_results_summary.csv",
        [{"model": "poisson_feature_baseline", "goal_mae": round(mae, 4), "holdout_matches": len(holdout)}],
        ["model", "goal_mae", "holdout_matches"],
    )
    print(f"Wrote {len(predictions)} Poisson predictions. Goal MAE: {mae:.3f}")


if __name__ == "__main__":
    main()
