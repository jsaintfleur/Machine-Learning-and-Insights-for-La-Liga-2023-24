# Methodology

## Analytical Positioning

This project evaluates La Liga 2023/24 through three linked questions:

1. Which teams were genuinely strong beneath the final table?
2. Which players created, finished, or defended value relative to opportunity?
3. Which pre-match signals can support outcome prediction without leaking post-match information?

## Team Intelligence Metrics

- **Goals minus xG:** finishing overperformance. Positive values indicate goals above expected output.
- **xGA minus goals against:** defensive or goalkeeper overperformance. Positive values indicate fewer goals conceded than expected.
- **Points minus xPoints:** table overperformance relative to chance quality.
- **Attacking Threat Index:** percentile blend of xG, touches in the box, shots on target, big chances, and final-third recoveries.
- **Defensive Resistance Index:** percentile blend of lower xGA, lower goals against, clean sheets, tackles, interceptions, and clearances.
- **Style Cluster:** rule-based label that translates the metrics into a football-readable tactical profile.

## Player Intelligence Metrics

- **Finishing Score:** percentile blend of goals per 90, xG per 90, and goals minus xG.
- **Creator Score:** percentile blend of xA per 90 and assists minus xA.
- **Defensive Activity Score:** percentile score based on tackles won plus interceptions.

Minimum-minute filters should be used in dashboard and reporting views to prevent small-sample leaders from dominating the analysis.

## Match Prediction Guardrails

The existing exploratory model reached perfect accuracy because it used post-match features. A professional pre-match model must exclude:

- home goals
- away goals
- goal difference from the target match
- points earned from the target match
- match xG from the target match
- match outcome labels encoded directly or indirectly

Acceptable feature families:

- rolling team form before kickoff
- rolling xG and xGA before kickoff
- home/away strength before kickoff
- rest days
- travel distance
- opponent-adjusted team ratings
- venue and attendance priors

## Evaluation Standard

Classification models should report macro F1, log loss, Brier score, calibration, and confusion matrix. Football outcomes are noisy, so calibrated probabilities are more valuable than chasing raw accuracy.
