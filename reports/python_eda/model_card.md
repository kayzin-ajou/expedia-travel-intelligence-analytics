# Expedia Search Prediction Models

## Objective
Predict hotel click and booking outcomes using historical search-result data.

## Dataset
- Source: Expedia Personalized Hotel Search competition
- Warehouse: `search.train`
- Sampled search sessions: 30,000
- Sample rows: 743,156

## Features
- `position`
- `price_usd`
- `prop_starrating`
- `prop_review_score`
- `prop_location_score1`
- `prop_location_score2`
- `prop_log_historical_price`
- `promotion_flag`
- `srch_length_of_stay`
- `srch_booking_window`
- `srch_adults_count`
- `srch_children_count`
- `srch_room_count`
- `srch_saturday_night_bool`
- `random_bool`
- `prop_brand_bool`
- `orig_destination_distance`
- `search_month`
- `search_day_of_week`
- `search_hour`

## Model
- HistGradientBoostingClassifier
- Group-based 80/20 training and validation split
- Group key: `srch_id`
- Click and booking are trained as separate targets
- Click outcome is not used as a booking-model feature

## Evaluation
- ROC-AUC
- Average Precision (PR-AUC)
- Brier Score
- NDCG@5
- Existing search-position ranking baseline

## Limitations
- Results use a sampled training dataset.
- Validation is grouped by search session, not a future-time holdout.
- NDCG is calculated only for searches with at least one positive outcome.
- The model is a prototype, not a production recommendation service.
- Predictive association does not establish causality.
- Predicted scores should not be treated as calibrated booking probabilities.

## Artifacts
- `models/expedia_click_model.joblib`
- `models/expedia_booking_model.joblib`
- `reports/python_eda/ml_model_metrics.csv`
- `reports/python_eda/model_validation_predictions.parquet`
