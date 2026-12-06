# Expedia Hotel Recommendation Baseline

## Method
Destination-aware popularity ranking with three fallback levels.

1. Destination-specific historical popularity.
2. Destination-type historical popularity.
3. Global historical popularity.

Clusters are ranked by booking event count, then reported interaction count.

## Temporal Validation
- Cutoff: 2014-10-09 04:59:51.400000
- Historical training events: 30,136,234
- Validation sample: 100,000
- Validation sampling: deterministic hash ordering.

## Evaluation
- Hit Rate@5
- MRR@5
- NDCG@5
- Global popularity baseline comparison.

## Important Limitations
- This is a popularity-based baseline, not a personalized collaborative filtering model.
- Validation uses one observed hotel cluster per event.
- These are internal row-level validation metrics, not an official Kaggle score.
- No causal interpretation is supported.
- The test submission is generated from historical training data only.

## Output
`reports/recommendations/expedia_hotel_recommendations_baseline.csv`
