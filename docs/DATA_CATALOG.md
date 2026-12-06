# Data Catalog

## Analytical Data Sources

The following files contain derived analytical outputs.
Original competition datasets are not included in the deployment package.

| File | Source | Rows | Columns |
|---|---|---:|---:|
| search_kpis.csv | analytics.search_kpis | 1 | 10 |
| search_position.csv | analytics.search_position_performance | 40 | 6 |
| search_pricing.csv | analytics.search_price_deciles | 10 | 7 |
| search_ratings.csv | analytics.search_hotel_rating_performance | 6 | 4 |
| search_promotions.csv | analytics.search_promotion_performance | 2 | 6 |
| search_booking_window.csv | analytics.search_booking_window_analysis | 5 | 7 |
| search_stay_duration.csv | analytics.search_stay_duration_analysis | 5 | 5 |
| search_destinations.csv | analytics.search_top_destinations | 100 | 7 |
| search_property_countries.csv | analytics.search_property_country_analysis | 100 | 6 |
| recommendation_kpis.csv | analytics.recommendation_kpis | 1 | 6 |
| recommendation_clusters.csv | analytics.recommendation_cluster_performance | 100 | 5 |
| recommendation_destinations.csv | analytics.recommendation_destination_performance | 59,455 | 5 |
| recommendation_trends.csv | analytics.recommendation_monthly_performance | 24 | 4 |
| recommendation_mobile.csv | analytics.recommendation_is_mobile_segmentation | 2 | 5 |
| recommendation_package.csv | analytics.recommendation_is_package_segmentation | 2 | 5 |
| recommendation_channel.csv | analytics.recommendation_channel_segmentation | 11 | 5 |
| recommendation_destination_types.csv | analytics.recommendation_destination_type_analysis | 10 | 5 |
| recommendation_lead_time.csv | analytics.recommendation_checkin_lead_time | 6 | 5 |
| recommendation_stay_duration.csv | analytics.recommendation_stay_duration_analysis | 6 | 5 |
| ml_model_metrics.csv | reports/python_eda/ml_model_metrics.csv | 2 | 13 |
| ml_model_comparison.csv | reports/python_eda/final_model_comparison.csv | 17 | 3 |
| recommendation_metrics.csv | reports/recommendations/recommendation_baseline_metrics.csv | 7 | 2 |
| statistical_tests.csv | reports/python_eda/statistical_tests.csv | 3 | 11 |
| executive_kpis.csv | DuckDB search_kpis + recommendation_kpis | 11 | 5 |

## Data Handling

- Raw competition files remain local.
- Analytical outputs are exported as CSV.
- DuckDB provides the analytical warehouse.
- The Streamlit application reads derived CSV files.
- Search and recommendation datasets are analyzed independently.
