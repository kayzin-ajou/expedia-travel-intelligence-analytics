# Expedia Python EDA & Statistical Analysis

## Analysis Method

- DuckDB: scalable aggregation
- Pandas: analytical data handling
- Matplotlib: visual exploration
- SciPy: chi-square tests

## Generated Visualizations

- `search_position_performance.png`
- `search_price_deciles.png`
- `search_hotel_rating_performance.png`
- `search_promotion_performance.png`
- `search_booking_window_analysis.png`
- `search_stay_duration_analysis.png`
- `search_top_destinations.png`
- `recommendation_monthly_performance.png`
- `recommendation_cluster_performance.png`
- `recommendation_destination_performance.png`
- `recommendation_is_mobile_segmentation.png`
- `recommendation_is_package_segmentation.png`
- `recommendation_channel_segmentation.png`
- `recommendation_checkin_lead_time.png`
- `recommendation_stay_duration_analysis.png`

## Statistical Testing

Chi-square tests examine associations between customer
segments and observed click or booking outcomes.

Cramer's V reports association strength.
P-values do not establish practical importance or causality.

## Interpretation Limitations

- Search outcomes are impression-level measures.
- Recommendation outcomes are event-level measures.
- The two datasets are analyzed independently.
- Statistical significance can occur with very small effects
  when sample sizes are large.
- Observational associations do not prove causation.

## Output Files

- `statistical_tests.csv`
- `segment_metrics.csv`
- `search_kpis_summary.csv`
- `recommendation_kpis_summary.csv`
- `reports/figures/*.png`
