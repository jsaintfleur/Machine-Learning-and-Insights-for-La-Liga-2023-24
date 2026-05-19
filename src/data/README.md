# Data Pipeline

Run the processed data build from the repository root:

```bash
python3 src/data/build_intelligence_tables.py
```

Outputs:

- `data/processed/team_intelligence.csv`
- `data/processed/player_intelligence.csv`
- `data/processed/match_intelligence.csv`
- `data/processed/match_model_features.csv`

These files are designed to support dashboard views, README insight tables, and future leakage-safe machine learning.

`match_model_features.csv` is the model-ready table. It includes rolling form, rolling goals, rolling xG/xGA, rest days, travel distance, stadium capacity, and Elo-style team strength before kickoff.
