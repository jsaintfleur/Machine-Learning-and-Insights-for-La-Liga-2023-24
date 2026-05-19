# Data Sources

## Original Kaggle Dataset

- Source: Kaggle, La Liga 2023/24 Players and Team Insights
- URL: https://www.kaggle.com/datasets/whisperingkahuna/la-liga-202324-players-and-team-insights
- Current use: team stats, player stats, xG, xPoints, match data, stadium metadata.

## Football-Data.co.uk

- Source: Football-Data.co.uk Spanish La Liga results and odds CSVs
- URL pattern: https://www.football-data.co.uk/mmz4281/{season}/SP1.csv
- Seasons added:
  - 2021/22: `2122/SP1.csv`
  - 2022/23: `2223/SP1.csv`
  - 2023/24: `2324/SP1.csv`
  - 2024/25: `2425/SP1.csv`

Current use:

- multi-season match history
- shots and shots on target
- corners
- fouls
- yellow and red cards
- average market odds
- normalized implied probabilities
- market expected points
- favorite win rate

Processed outputs:

- `data/processed/football_data_uk_laliga_matches.csv`
- `data/processed/football_data_uk_team_summary.csv`

The dashboard uses these files in the Market section.
