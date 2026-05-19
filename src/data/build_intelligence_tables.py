"""Build processed football intelligence tables from the raw La Liga CSVs.

The script intentionally uses the Python standard library so the core data
build works before a full analytics environment is installed.
"""

from __future__ import annotations

import csv
import math
from pathlib import Path
from datetime import datetime
from statistics import mean, pstdev


ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "FIFA_datasets" / "laliga2023_34"
TEAM = RAW / "team_stats"
PLAYER = RAW / "player_stats"
OUT = ROOT / "data" / "processed"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig", errors="replace") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, object]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def number(value: object, default: float = 0.0) -> float:
    try:
        cleaned = str(value).replace(",", "").strip()
        if cleaned == "":
            return default
        return float(cleaned)
    except (TypeError, ValueError):
        return default


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    a = math.sin(delta_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    return 2 * radius * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def zscore(value: float, values: list[float]) -> float:
    sigma = pstdev(values) if len(values) > 1 else 0.0
    if sigma == 0:
        return 0.0
    return (value - mean(values)) / sigma


def percentile_score(value: float, values: list[float], higher_is_better: bool = True) -> float:
    if not values:
        return 50.0
    count = sum(1 for item in values if item <= value)
    pct = 100 * count / len(values)
    return pct if higher_is_better else 100 - pct


def build_team_table() -> list[dict[str, object]]:
    table = {row["name"]: row for row in read_csv(TEAM / "Laliga_table_2023_24.csv")}
    xg = {row["name"]: row for row in read_csv(TEAM / "Laliga_table_xg_2023_24.csv")}
    possession = {row["Team"]: row for row in read_csv(TEAM / "possession_percentage_team.csv")}
    touches = {row["Team"]: row for row in read_csv(TEAM / "touches_in_opp_box_team.csv")}
    shots = {row["Team"]: row for row in read_csv(TEAM / "ontarget_scoring_att_team.csv")}
    chances = {row["Team"]: row for row in read_csv(TEAM / "big_chance_team.csv")}
    recoveries = {row["Team"]: row for row in read_csv(TEAM / "possession_won_att_3rd_team.csv")}
    clean_sheets = {row["Team"]: row for row in read_csv(TEAM / "clean_sheet_team.csv")}
    tackles = {row["Team"]: row for row in read_csv(TEAM / "won_tackle_team.csv")}
    interceptions = {row["Team"]: row for row in read_csv(TEAM / "interception_team.csv")}
    clearances = {row["Team"]: row for row in read_csv(TEAM / "effective_clearance_team.csv")}
    home = {row["name"]: row for row in read_csv(TEAM / "Laliga_table_home_2023_24.csv")}
    away = {row["name"]: row for row in read_csv(TEAM / "Laliga_table_away_2023_24.csv")}

    rows: list[dict[str, object]] = []
    for team, row in table.items():
        goals_for, goals_against = [number(item) for item in row["scoresStr"].split("-")]
        xg_row = xg.get(team, {})
        home_row = home.get(team, {})
        away_row = away.get(team, {})
        rows.append(
            {
                "team": team,
                "rank": int(number(row["idx"])),
                "played": int(number(row["played"])),
                "points": number(row["pts"]),
                "wins": number(row["wins"]),
                "draws": number(row["draws"]),
                "losses": number(row["losses"]),
                "goals_for": goals_for,
                "goals_against": goals_against,
                "goal_difference": number(row["goalConDiff"]),
                "xg": number(xg_row.get("xg")),
                "xga": number(xg_row.get("xgConceded")),
                "xpoints": number(xg_row.get("xPoints")),
                "xg_difference": number(xg_row.get("xgDiff")),
                "goals_minus_xg": goals_for - number(xg_row.get("xg")),
                "xga_minus_goals_against": number(xg_row.get("xgConceded")) - goals_against,
                "points_minus_xpoints": number(row["pts"]) - number(xg_row.get("xPoints")),
                "possession_pct": number(possession.get(team, {}).get("Possession (%)")),
                "touches_box": number(touches.get(team, {}).get("Touches in Opposition Box")),
                "shots_on_target": number(shots.get(team, {}).get("Shots on Target per Match")),
                "big_chances": number(chances.get(team, {}).get("Big Chances")),
                "final_third_recoveries": number(recoveries.get(team, {}).get("Possession Won Final 3rd per Match")),
                "clean_sheets": number(clean_sheets.get(team, {}).get("Clean Sheets")),
                "tackles_won": number(tackles.get(team, {}).get("Successful Tackles per Match")),
                "interceptions": number(interceptions.get(team, {}).get("Interceptions per Match")),
                "clearances": number(clearances.get(team, {}).get("Clearances per Match")),
                "home_points": number(home_row.get("pts")),
                "away_points": number(away_row.get("pts")),
            }
        )

    attack_inputs = {
        "xg": [row["xg"] for row in rows],
        "touches_box": [row["touches_box"] for row in rows],
        "shots_on_target": [row["shots_on_target"] for row in rows],
        "big_chances": [row["big_chances"] for row in rows],
        "final_third_recoveries": [row["final_third_recoveries"] for row in rows],
    }
    defense_inputs = {
        "xga": [row["xga"] for row in rows],
        "goals_against": [row["goals_against"] for row in rows],
        "clean_sheets": [row["clean_sheets"] for row in rows],
        "tackles_won": [row["tackles_won"] for row in rows],
        "interceptions": [row["interceptions"] for row in rows],
        "clearances": [row["clearances"] for row in rows],
    }

    for row in rows:
        attack = mean(
            [
                percentile_score(row["xg"], attack_inputs["xg"]),
                percentile_score(row["touches_box"], attack_inputs["touches_box"]),
                percentile_score(row["shots_on_target"], attack_inputs["shots_on_target"]),
                percentile_score(row["big_chances"], attack_inputs["big_chances"]),
                percentile_score(row["final_third_recoveries"], attack_inputs["final_third_recoveries"]),
            ]
        )
        defense = mean(
            [
                percentile_score(row["xga"], defense_inputs["xga"], higher_is_better=False),
                percentile_score(row["goals_against"], defense_inputs["goals_against"], higher_is_better=False),
                percentile_score(row["clean_sheets"], defense_inputs["clean_sheets"]),
                percentile_score(row["tackles_won"], defense_inputs["tackles_won"]),
                percentile_score(row["interceptions"], defense_inputs["interceptions"]),
                percentile_score(row["clearances"], defense_inputs["clearances"]),
            ]
        )
        possession_style = percentile_score(row["possession_pct"], [item["possession_pct"] for item in rows])
        directness = percentile_score(row["touches_box"], [item["touches_box"] for item in rows]) - possession_style
        row["attacking_threat_index"] = round(attack, 1)
        row["defensive_resistance_index"] = round(defense, 1)
        row["home_points_per_match"] = round(row["home_points"] / 19, 2)
        row["away_points_per_match"] = round(row["away_points"] / 19, 2)
        row["style_cluster"] = style_label(attack, defense, possession_style, directness)

    return sorted(rows, key=lambda item: item["rank"])


def style_label(attack: float, defense: float, possession: float, directness: float) -> str:
    if attack >= 78 and defense >= 70:
        return "Title-level two-way team"
    if attack >= 75:
        return "High-threat attacking side"
    if defense >= 72:
        return "Defensive control side"
    if possession >= 75:
        return "Possession-heavy controller"
    if directness >= 18:
        return "Direct box-entry team"
    if attack < 35 and defense < 35:
        return "Relegation-risk profile"
    return "Balanced mid-table profile"


def build_player_table() -> list[dict[str, object]]:
    xg = {f"{row['Player']}|{row['Team']}": row for row in read_csv(PLAYER / "player_expected_goals.csv")}
    xa = {f"{row['Player']}|{row['Team']}": row for row in read_csv(PLAYER / "player_expected_assists.csv")}
    scorers = {f"{row['Player']}|{row['Team']}": row for row in read_csv(PLAYER / "player_top_scorers.csv")}
    ratings = {f"{row['Player']}|{row['Team']}": row for row in read_csv(PLAYER / "player_player_ratings.csv")}
    shots = {f"{row['Player']}|{row['Team']}": row for row in read_csv(PLAYER / "player_on_target_scoring_attempts.csv")}
    tackles = {f"{row['Player']}|{row['Team']}": row for row in read_csv(PLAYER / "player_tackles_won.csv")}
    interceptions = {f"{row['Player']}|{row['Team']}": row for row in read_csv(PLAYER / "player_interceptions.csv")}

    keys = sorted(set(xg) | set(xa) | set(scorers) | set(ratings))
    rows: list[dict[str, object]] = []
    for key in keys:
        player, team = key.split("|", 1)
        base = xg.get(key) or xa.get(key) or scorers.get(key) or ratings.get(key) or {}
        minutes = number(base.get("Minutes") or scorers.get(key, {}).get("Minutes") or ratings.get(key, {}).get("Minutes"))
        goals = number(xg.get(key, {}).get("Actual Goals") or scorers.get(key, {}).get("Goals"))
        expected_goals = number(xg.get(key, {}).get("Expected Goals (xG)"))
        expected_assists = number(xa.get(key, {}).get("Expected Assists (xA)"))
        assists = number(xa.get(key, {}).get("Actual Assists"))
        row = {
            "player": player,
            "team": team,
            "country": base.get("Country", ""),
            "minutes": minutes,
            "matches": number(base.get("Matches")),
            "goals": goals,
            "xg": expected_goals,
            "goals_minus_xg": goals - expected_goals,
            "assists": assists,
            "xa": expected_assists,
            "assists_minus_xa": assists - expected_assists,
            "shots_on_target_per90": number(shots.get(key, {}).get("Shots on Target per 90")),
            "rating": number(ratings.get(key, {}).get("FotMob Rating")),
            "tackles_won": number(tackles.get(key, {}).get("Tackles per 90")),
            "interceptions": number(interceptions.get(key, {}).get("Interceptions per 90")),
        }
        row["goals_per90"] = round(goals / minutes * 90, 3) if minutes else 0
        row["xg_per90"] = round(expected_goals / minutes * 90, 3) if minutes else 0
        row["xa_per90"] = round(expected_assists / minutes * 90, 3) if minutes else 0
        rows.append(row)

    xg90s = [row["xg_per90"] for row in rows]
    goals90s = [row["goals_per90"] for row in rows]
    xa90s = [row["xa_per90"] for row in rows]
    defensive = [row["tackles_won"] + row["interceptions"] for row in rows]
    for row in rows:
        row["finishing_score"] = round(mean([percentile_score(row["goals_per90"], goals90s), percentile_score(row["xg_per90"], xg90s), percentile_score(row["goals_minus_xg"], [item["goals_minus_xg"] for item in rows])]), 1)
        row["creator_score"] = round(mean([percentile_score(row["xa_per90"], xa90s), percentile_score(row["assists_minus_xa"], [item["assists_minus_xa"] for item in rows])]), 1)
        row["defensive_activity_score"] = round(percentile_score(row["tackles_won"] + row["interceptions"], defensive), 1)

    return sorted(rows, key=lambda item: (item["finishing_score"], item["creator_score"], item["minutes"]), reverse=True)


def build_match_table(team_rows: list[dict[str, object]]) -> list[dict[str, object]]:
    strengths = {row["team"]: row for row in team_rows}
    rows: list[dict[str, object]] = []
    for match in read_csv(TEAM / "Laliga_matches_23_24.csv"):
        home = strengths.get(match["Home Team"], {})
        away = strengths.get(match["Away Team"], {})
        rows.append(
            {
                "round": int(number(match["Round"])),
                "match_id": match["Match ID"],
                "utc_time": match["UTC Time"],
                "home_team": match["Home Team"],
                "away_team": match["Away Team"],
                "home_goals": number(match["home_goals"]),
                "away_goals": number(match["away_goals"]),
                "match_outcome": match["Match Outcome"],
                "goal_total": number(match["goal_total"]),
                "venue": match["Venue"],
                "attendance": number(match["Attendance"]),
                "home_preseason_proxy_strength": home.get("xg_difference", 0),
                "away_preseason_proxy_strength": away.get("xg_difference", 0),
                "team_strength_delta": number(home.get("xg_difference")) - number(away.get("xg_difference")),
                "attack_index_delta": number(home.get("attacking_threat_index")) - number(away.get("attacking_threat_index")),
                "defense_index_delta": number(home.get("defensive_resistance_index")) - number(away.get("defensive_resistance_index")),
            }
        )
    return rows


def empty_team_state() -> dict[str, object]:
    return {
        "matches": 0,
        "points": 0.0,
        "points_by_match": [],
        "goals_for": [],
        "goals_against": [],
        "xg_for": [],
        "xg_against": [],
        "home_points": [],
        "away_points": [],
        "last_match_time": None,
        "elo": 1500.0,
    }


def avg(values: list[float], default: float = 0.0) -> float:
    return mean(values) if values else default


def last(values: list[float], n: int = 5) -> list[float]:
    return values[-n:] if values else []


def expected_result(elo_a: float, elo_b: float) -> float:
    return 1 / (1 + 10 ** ((elo_b - elo_a) / 400))


def encode_outcome(home_goals: float, away_goals: float) -> str:
    if home_goals > away_goals:
        return "home_win"
    if away_goals > home_goals:
        return "away_win"
    return "draw"


def build_match_model_features() -> list[dict[str, object]]:
    matches = sorted(read_csv(TEAM / "Laliga_matches_23_24.csv"), key=lambda row: parse_time(row["UTC Time"]))
    stadiums = {row["Team"]: row for row in read_csv(TEAM / "la_liga_stadiums.csv")}
    teams = sorted({row["Home Team"] for row in matches} | {row["Away Team"] for row in matches})
    states = {team: empty_team_state() for team in teams}
    rows: list[dict[str, object]] = []

    for match in matches:
        kickoff = parse_time(match["UTC Time"])
        home_team = match["Home Team"]
        away_team = match["Away Team"]
        home = states[home_team]
        away = states[away_team]
        home_stadium = stadiums.get(home_team, {})
        away_stadium = stadiums.get(away_team, {})
        distance = haversine_km(
            number(away_stadium.get("Latitude")),
            number(away_stadium.get("Longitude")),
            number(home_stadium.get("Latitude")),
            number(home_stadium.get("Longitude")),
        )
        home_rest = (kickoff - home["last_match_time"]).days if home["last_match_time"] else 7
        away_rest = (kickoff - away["last_match_time"]).days if away["last_match_time"] else 7

        feature_row = {
            "match_id": match["Match ID"],
            "round": int(number(match["Round"])),
            "kickoff_utc": match["UTC Time"],
            "home_team": home_team,
            "away_team": away_team,
            "venue": match["Venue"],
            "referee": match["Referee"],
            "attendance": number(match["Attendance"]),
            "stadium_capacity": number(home_stadium.get("Capacity")),
            "away_travel_km": round(distance, 1),
            "home_rest_days": home_rest,
            "away_rest_days": away_rest,
            "rest_days_delta": home_rest - away_rest,
            "home_matches_played": home["matches"],
            "away_matches_played": away["matches"],
            "home_points_per_match_pre": round(home["points"] / home["matches"], 3) if home["matches"] else 0.0,
            "away_points_per_match_pre": round(away["points"] / away["matches"], 3) if away["matches"] else 0.0,
            "home_form_points_last5": round(avg(last(home["points_by_match"], 5)), 3),
            "away_form_points_last5": round(avg(last(away["points_by_match"], 5)), 3),
            "home_goals_for_last5": round(avg(last(home["goals_for"], 5)), 3),
            "away_goals_for_last5": round(avg(last(away["goals_for"], 5)), 3),
            "home_goals_against_last5": round(avg(last(home["goals_against"], 5)), 3),
            "away_goals_against_last5": round(avg(last(away["goals_against"], 5)), 3),
            "home_xg_for_last5": round(avg(last(home["xg_for"], 5)), 3),
            "away_xg_for_last5": round(avg(last(away["xg_for"], 5)), 3),
            "home_xg_against_last5": round(avg(last(home["xg_against"], 5)), 3),
            "away_xg_against_last5": round(avg(last(away["xg_against"], 5)), 3),
            "home_xg_diff_last5": round(avg(last(home["xg_for"], 5)) - avg(last(home["xg_against"], 5)), 3),
            "away_xg_diff_last5": round(avg(last(away["xg_for"], 5)) - avg(last(away["xg_against"], 5)), 3),
            "home_home_points_per_match_pre": round(avg(home["home_points"]), 3),
            "away_away_points_per_match_pre": round(avg(away["away_points"]), 3),
            "home_elo_pre": round(home["elo"], 1),
            "away_elo_pre": round(away["elo"], 1),
            "elo_delta_pre": round(home["elo"] - away["elo"], 1),
            "target_home_goals": number(match["home_goals"]),
            "target_away_goals": number(match["away_goals"]),
            "target_goal_total": number(match["goal_total"]),
            "target_outcome": encode_outcome(number(match["home_goals"]), number(match["away_goals"])),
        }
        rows.append(feature_row)

        home_goals = number(match["home_goals"])
        away_goals = number(match["away_goals"])
        home_xg = number(match["xG_home"])
        away_xg = number(match["xG_away"])
        if home_goals > away_goals:
            home_points, away_points = 3.0, 0.0
            home_score, away_score = 1.0, 0.0
        elif away_goals > home_goals:
            home_points, away_points = 0.0, 3.0
            home_score, away_score = 0.0, 1.0
        else:
            home_points, away_points = 1.0, 1.0
            home_score, away_score = 0.5, 0.5

        expected_home = expected_result(home["elo"] + 65, away["elo"])
        expected_away = 1 - expected_home
        k_factor = 24
        home["elo"] += k_factor * (home_score - expected_home)
        away["elo"] += k_factor * (away_score - expected_away)

        home["matches"] += 1
        away["matches"] += 1
        home["points"] += home_points
        home["points_by_match"].append(home_points)
        away["points"] += away_points
        away["points_by_match"].append(away_points)
        home["goals_for"].append(home_goals)
        home["goals_against"].append(away_goals)
        home["xg_for"].append(home_xg)
        home["xg_against"].append(away_xg)
        home["home_points"].append(home_points)
        home["last_match_time"] = kickoff
        away["goals_for"].append(away_goals)
        away["goals_against"].append(home_goals)
        away["xg_for"].append(away_xg)
        away["xg_against"].append(home_xg)
        away["away_points"].append(away_points)
        away["last_match_time"] = kickoff

    return rows


def main() -> None:
    team_rows = build_team_table()
    player_rows = build_player_table()
    match_rows = build_match_table(team_rows)
    model_feature_rows = build_match_model_features()

    write_csv(OUT / "team_intelligence.csv", team_rows, list(team_rows[0].keys()))
    write_csv(OUT / "player_intelligence.csv", player_rows, list(player_rows[0].keys()))
    write_csv(OUT / "match_intelligence.csv", match_rows, list(match_rows[0].keys()))
    write_csv(OUT / "match_model_features.csv", model_feature_rows, list(model_feature_rows[0].keys()))
    print(
        f"Wrote {len(team_rows)} teams, {len(player_rows)} players, "
        f"{len(match_rows)} matches, {len(model_feature_rows)} model rows to {OUT}"
    )


if __name__ == "__main__":
    main()
