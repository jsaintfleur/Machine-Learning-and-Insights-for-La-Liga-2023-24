"""Process Football-Data.co.uk La Liga CSVs into app-ready tables."""

from __future__ import annotations

import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "data" / "external" / "football-data-uk"
OUT = ROOT / "data" / "processed"

SEASONS = {
    "SP1_2021_2022.csv": "2021/22",
    "SP1_2022_2023.csv": "2022/23",
    "SP1_2023_2024.csv": "2023/24",
    "SP1_2024_2025.csv": "2024/25",
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig", errors="replace") as handle:
        return [row for row in csv.DictReader(handle) if row.get("HomeTeam") and row.get("AwayTeam")]


def write_csv(path: Path, rows: list[dict[str, object]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def number(value: object, default: float = 0.0) -> float:
    try:
        value = str(value).strip()
        return float(value) if value else default
    except (TypeError, ValueError):
        return default


def normalized_implied_probs(home_odds: float, draw_odds: float, away_odds: float) -> tuple[float, float, float]:
    raw = [1 / home_odds if home_odds else 0, 1 / draw_odds if draw_odds else 0, 1 / away_odds if away_odds else 0]
    total = sum(raw)
    if total == 0:
        return 0.0, 0.0, 0.0
    return tuple(value / total for value in raw)


def points_for(result: str) -> tuple[int, int]:
    if result == "H":
        return 3, 0
    if result == "A":
        return 0, 3
    return 1, 1


def build_combined_matches() -> list[dict[str, object]]:
    combined: list[dict[str, object]] = []
    for file_name, season in SEASONS.items():
        for row in read_csv(SOURCE / file_name):
            home_odds = number(row.get("AvgH"))
            draw_odds = number(row.get("AvgD"))
            away_odds = number(row.get("AvgA"))
            implied_home, implied_draw, implied_away = normalized_implied_probs(home_odds, draw_odds, away_odds)
            favorite = max(
                [("H", implied_home), ("D", implied_draw), ("A", implied_away)],
                key=lambda item: item[1],
            )[0]
            combined.append(
                {
                    "season": season,
                    "date": row.get("Date", ""),
                    "time": row.get("Time", ""),
                    "home_team": row["HomeTeam"],
                    "away_team": row["AwayTeam"],
                    "home_goals": int(number(row.get("FTHG"))),
                    "away_goals": int(number(row.get("FTAG"))),
                    "result": row.get("FTR", ""),
                    "home_shots": number(row.get("HS")),
                    "away_shots": number(row.get("AS")),
                    "home_shots_on_target": number(row.get("HST")),
                    "away_shots_on_target": number(row.get("AST")),
                    "home_corners": number(row.get("HC")),
                    "away_corners": number(row.get("AC")),
                    "home_fouls": number(row.get("HF")),
                    "away_fouls": number(row.get("AF")),
                    "home_yellow_cards": number(row.get("HY")),
                    "away_yellow_cards": number(row.get("AY")),
                    "home_red_cards": number(row.get("HR")),
                    "away_red_cards": number(row.get("AR")),
                    "avg_home_odds": home_odds,
                    "avg_draw_odds": draw_odds,
                    "avg_away_odds": away_odds,
                    "implied_home_prob": round(implied_home, 4),
                    "implied_draw_prob": round(implied_draw, 4),
                    "implied_away_prob": round(implied_away, 4),
                    "market_favorite": favorite,
                    "favorite_won": int(favorite == row.get("FTR", "")),
                }
            )
    return combined


def build_team_summary(matches: list[dict[str, object]]) -> list[dict[str, object]]:
    teams: dict[tuple[str, str], dict[str, object]] = {}
    for match in matches:
        for side in ["home", "away"]:
            team = str(match[f"{side}_team"])
            key = (str(match["season"]), team)
            record = teams.setdefault(
                key,
                {
                    "season": match["season"],
                    "team": team,
                    "matches": 0,
                    "points": 0,
                    "goals_for": 0,
                    "goals_against": 0,
                    "shots": 0.0,
                    "shots_on_target": 0.0,
                    "corners": 0.0,
                    "cards": 0.0,
                    "market_expected_points": 0.0,
                    "favorite_matches": 0,
                    "favorite_wins": 0,
                },
            )
            home_points, away_points = points_for(str(match["result"]))
            points = home_points if side == "home" else away_points
            opp_side = "away" if side == "home" else "home"
            record["matches"] += 1
            record["points"] += points
            record["goals_for"] += int(match[f"{side}_goals"])
            record["goals_against"] += int(match[f"{opp_side}_goals"])
            record["shots"] += number(match[f"{side}_shots"])
            record["shots_on_target"] += number(match[f"{side}_shots_on_target"])
            record["corners"] += number(match[f"{side}_corners"])
            record["cards"] += number(match[f"{side}_yellow_cards"]) + 2 * number(match[f"{side}_red_cards"])
            if side == "home":
                record["market_expected_points"] += 3 * number(match["implied_home_prob"]) + number(match["implied_draw_prob"])
                is_favorite = match["market_favorite"] == "H"
            else:
                record["market_expected_points"] += 3 * number(match["implied_away_prob"]) + number(match["implied_draw_prob"])
                is_favorite = match["market_favorite"] == "A"
            record["favorite_matches"] += int(is_favorite)
            record["favorite_wins"] += int(is_favorite and points == 3)

    summary = []
    for record in teams.values():
        matches_played = number(record["matches"], 1)
        summary.append(
            {
                **record,
                "points_per_match": round(number(record["points"]) / matches_played, 3),
                "market_expected_points": round(number(record["market_expected_points"]), 2),
                "points_minus_market_xpts": round(number(record["points"]) - number(record["market_expected_points"]), 2),
                "shots_per_match": round(number(record["shots"]) / matches_played, 2),
                "sot_per_match": round(number(record["shots_on_target"]) / matches_played, 2),
                "corners_per_match": round(number(record["corners"]) / matches_played, 2),
                "cards_per_match": round(number(record["cards"]) / matches_played, 2),
                "favorite_win_rate": round(number(record["favorite_wins"]) / number(record["favorite_matches"], 1), 3),
            }
        )
    return sorted(summary, key=lambda row: (str(row["season"]), -number(row["points"])))


def main() -> None:
    matches = build_combined_matches()
    summary = build_team_summary(matches)
    write_csv(OUT / "football_data_uk_laliga_matches.csv", matches, list(matches[0].keys()))
    write_csv(OUT / "football_data_uk_team_summary.csv", summary, list(summary[0].keys()))
    print(f"Wrote {len(matches)} Football-Data matches and {len(summary)} team-season summaries.")


if __name__ == "__main__":
    main()
