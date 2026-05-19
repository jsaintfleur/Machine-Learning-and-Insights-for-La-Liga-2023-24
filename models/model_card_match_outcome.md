# Model Card: Match Outcome Prediction

## Status

Concept scaffold only. The previous notebook experiments should not be treated as production-quality because they include post-match leakage.

## Intended Use

Estimate pre-match probabilities for home win, draw, and away win for La Liga fixtures.

## Non-Goals

- Predict exact scores without a goal model.
- Use in betting or financial decisions.
- Claim perfect or near-perfect accuracy.

## Required Training Data

One row per completed match with only features available before kickoff:

- rolling team points per match
- rolling goals for and against
- rolling xG and xGA
- home and away form splits
- rest days
- travel distance
- team strength ratings
- stadium context

The processed table `data/processed/match_model_features.csv` now provides these feature families.

## Forbidden Features

- final score
- match outcome
- target-match xG
- target-match points earned
- target-match goal difference

## Baselines

1. Majority-class classifier.
2. Home-advantage prior.
3. Elo-style team strength model.
4. Poisson goal model.

## Candidate Models

- multinomial logistic regression
- calibrated random forest
- XGBoost or LightGBM classifier
- Poisson/negative-binomial home and away goal models

The starter script `src/models/train_match_outcome.py` trains a majority-class baseline, logistic regression, and random forest using a chronological train/test split.

`src/models/generate_poisson_baseline.py` adds a football-native goal model baseline that converts predicted home and away goals into scoreline probabilities.

## Evaluation

- macro F1
- log loss
- Brier score
- calibration curve
- confusion matrix
- feature importance and SHAP explanations

## Success Criteria

A useful model should beat the home-advantage and Elo-style baselines on log loss and calibration, not merely accuracy.
