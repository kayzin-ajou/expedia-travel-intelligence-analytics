# Expedia Machine Learning Model Card

## 1. Model Overview

This project includes three predictive and ranking components:

1. Hotel Click Prediction
2. Hotel Booking Prediction
3. Destination-aware Hotel Recommendation

## 2. Classification Models

| Target | ROC-AUC | PR-AUC | Brier Score |
|---|---:|---:|---:|
| click_bool | 0.76358 | 0.15841 | 0.04046 |
| booking_bool | 0.83331 | 0.16008 | 0.02508 |

## 3. Recommendation Evaluation

| Metric | Observed Value |
|---|---:|
| Validation Events | 100000.00000 |
| Hits@5 | 48095.00000 |
| Hit Rate@5 | 0.48095 |
| MRR@5 | 0.27440 |
| NDCG@5 | 0.32543 |
| Global Popularity Hit Rate@5 | 0.09208 |
| Global Popularity MRR@5 | 0.04773 |

## 4. Validation Methodology

- Classification models use search-session group-based validation.
- Click and booking outcomes are modeled separately.
- Recommendation evaluation uses a temporal holdout.
- Recommendation results are compared with a global popularity baseline.

## 5. Limitations

- Classification results are based on a sampled search dataset.
- Existing search position is included as a classification feature.
- Recommendation uses a popularity-based baseline rather than a fully personalized collaborative filtering model.
- Validation results are internal project evaluations, not official Kaggle competition scores.
- Statistical association and predictive performance do not establish causality.
- Historical competition data may not represent current travel-market conditions.

## 6. Model Artifacts

- `models/expedia_click_model.joblib`
- `models/expedia_booking_model.joblib`

Detailed metrics are available in `reports/python_eda/` and `reports/recommendations/`.
