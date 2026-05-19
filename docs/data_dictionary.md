# Data Dictionary

This project uses La Liga 2023/24 match, team, player, xG, and stadium datasets.

## Core Tables

- `FIFA_datasets/laliga2023_34/team_stats/Laliga_matches_23_24.csv`: match-level results, xG, scoreline, venue, referee, attendance, and points earned.
- `FIFA_datasets/laliga2023_34/team_stats/Laliga_table_2023_24.csv`: final league table with wins, draws, losses, goals, goal difference, and points.
- `FIFA_datasets/laliga2023_34/team_stats/Laliga_table_xg_2023_24.csv`: team-level xG, xG conceded, xPoints, and points.
- `FIFA_datasets/laliga2023_34/team_stats/la_liga_stadiums.csv`: stadium location, capacity, and average attendance.
- `FIFA_datasets/laliga2023_34/player_stats/*.csv`: player-level attacking, creative, defensive, disciplinary, and goalkeeper metrics.

## Derived Metrics To Prioritize

- `goal_overperformance = goals - xG`
- `defensive_overperformance = xGA - goals_conceded`
- `points_overperformance = points - xPoints`
- `attacking_threat_index = scaled(xG + shots_on_target + touches_box + big_chances)`
- `defensive_resistance_index = scaled(-xGA - goals_conceded + clean_sheets + saves)`
- `home_strength = home_points / home_matches`
- `away_strength = away_points / away_matches`

## Processed Tables

- `data/processed/team_intelligence.csv`: team rankings, xG overperformance, xPoints overperformance, attacking/defensive indexes, home/away strength, and style clusters.
- `data/processed/player_intelligence.csv`: player finishing, creation, defensive activity, per-90 metrics, and over/underperformance signals.
- `data/processed/match_intelligence.csv`: match results plus non-label team-strength deltas for future modeling experiments.
- `data/processed/match_model_features.csv`: leakage-safe model table with rolling pre-match form, rolling xG, rest days, travel distance, Elo ratings, and outcome labels.

## Match Model Feature Families

- `home_points_per_match_pre`, `away_points_per_match_pre`: season-to-date points per match before kickoff.
- `home_form_points_last5`, `away_form_points_last5`: rolling points from each team's previous five matches.
- `home_xg_for_last5`, `away_xg_for_last5`: rolling attacking xG before kickoff.
- `home_xg_against_last5`, `away_xg_against_last5`: rolling defensive xG allowed before kickoff.
- `home_xg_diff_last5`, `away_xg_diff_last5`: rolling xG differential before kickoff.
- `home_rest_days`, `away_rest_days`, `rest_days_delta`: schedule congestion context.
- `away_travel_km`: approximate travel burden from away stadium to home stadium.
- `home_elo_pre`, `away_elo_pre`, `elo_delta_pre`: Elo-style strength before kickoff.

## Modeling Guardrail

Prediction models must use only information available before kickoff. Do not train match outcome models on final score, post-match xG, points earned, or goal difference from the target match.
