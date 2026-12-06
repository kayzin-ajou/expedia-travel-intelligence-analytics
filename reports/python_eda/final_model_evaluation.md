# Expedia Machine Learning — Final Evaluation

## 1. Executive Summary

Three analytical models were developed using the official Expedia competition datasets.

1. Hotel Click Prediction
2. Hotel Booking Prediction
3. Destination-aware Hotel Recommendation

## 2. Classification Model Performance

| Metric | Click Prediction | Booking Prediction |
|---|---:|---:|
| ROC-AUC | 0.763578 | 0.833311 |
| PR-AUC | 0.158408 | 0.160082 |
| Brier Score | 0.040462 | 0.025081 |
| Model NDCG@5 | 0.393049 | 0.424160 |
| Position Baseline NDCG@5 | 0.372709 | 0.403506 |

Both models use group-based validation by search session.
The click and booking targets are trained independently.

## 3. Hotel Recommendation Performance

| Metric | Destination-aware | Global Popularity |
|---|---:|---:|
| Hit Rate@5 | 0.480950 | 0.092080 |
| MRR@5 | 0.274396 | 0.047730 |
| NDCG@5 | 0.325428 | N/A |
| Validation Events | 100,000.000000 | N/A |

- Hit Rate@5 difference: +0.388870
- MRR@5 difference: +0.226666

## 4. Model Validation

- Classification prediction records: 298,534
- Distinct validation searches: 6,000
- Recommendation test records: 2,528,243
- Unique recommendation IDs: 2,528,243
- Invalid recommendation rows: 0

## 5. Methodological Limitations

- Classification models use a sampled 30,000-search-session dataset.
- Classification validation is grouped by search session, not a future-time holdout.
- Existing search position is included as a classification feature; ranking comparisons are therefore not independent of the existing position.
- Recommendation validation uses a temporal holdout and a sample of up to 100,000 events.
- Recommendation is a popularity-based baseline, not a personalized collaborative filtering system.
- Destination-aware and global recommendation results are evaluated using the same validation events.
- Recommendation metrics are internal validation results, not official Kaggle competition scores.
- Statistical associations and predictive performance do not establish causality.

## 6. Artifacts

- `models/expedia_click_model.joblib`
- `models/expedia_booking_model.joblib`
- `reports/recommendations/expedia_hotel_recommendations_baseline.csv`
- `reports/python_eda/ml_model_metrics.csv`
- `reports/python_eda/final_model_comparison.csv`
- `reports/python_eda/model_validation_predictions.parquet`

## 7. Conclusion

The project now includes search behavior analysis, click and booking prediction,
and a destination-aware hotel recommendation baseline.
Further improvements should be guided by measured validation results,
more advanced ranking methods, and additional temporal and geographic testing.
