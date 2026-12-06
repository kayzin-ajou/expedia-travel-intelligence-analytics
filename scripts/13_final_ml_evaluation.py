from pathlib import Path
import csv
import json
import joblib
import duckdb
import pandas as pd

BASE = Path.cwd()
OUT = BASE / "reports/python_eda"
REC = BASE / "reports/recommendations"
MODELS = BASE / "models"

OUT.mkdir(exist_ok=True)

print("\n========== 1. CLASSIFICATION MODEL VALIDATION ==========")

metrics_file = OUT / "ml_model_metrics.csv"

if not metrics_file.exists():
    raise SystemExit("ERROR: ML metrics file missing.")

metrics = pd.read_csv(metrics_file)

required_targets = {"click_bool", "booking_bool"}

if not required_targets.issubset(set(metrics["target"])):
    raise SystemExit("ERROR: Click or booking model metrics missing.")

for target in sorted(required_targets):

    row = metrics.loc[metrics["target"] == target].iloc[0]

    model_file = (
        MODELS / "expedia_click_model.joblib"
        if target == "click_bool"
        else MODELS / "expedia_booking_model.joblib"
    )

    if not model_file.exists():
        raise SystemExit(f"ERROR: Missing model: {model_file}")

    artifact = joblib.load(model_file)

    if artifact["target"] != target:
        raise SystemExit(f"ERROR: Model target mismatch: {target}")

    print(f"\n{target.upper()}")
    print("Training rows:", f"{int(row['train_rows']):,}")
    print("Validation rows:", f"{int(row['validation_rows']):,}")
    print("ROC-AUC:", row["roc_auc"])
    print("PR-AUC:", row["average_precision"])
    print("Brier Score:", row["brier_score"])
    print("NDCG@5:", row["model_ndcg_at_5"])
    print("Features:", len(artifact["features"]))
    print("Model file:", model_file.name)

print("\n========== 2. RECOMMENDATION MODEL VALIDATION ==========")

rec_metrics_file = REC / "recommendation_baseline_metrics.csv"

if not rec_metrics_file.exists():
    raise SystemExit("ERROR: Recommendation metrics missing.")

rec_metrics = pd.read_csv(rec_metrics_file)

rec_values = dict(zip(
    rec_metrics["metric"],
    rec_metrics["value"]
))

for metric, value in rec_values.items():
    print(f"{metric}: {value}")

print("\n========== 3. MODEL PREDICTION VALIDATION ==========")

prediction_file = OUT / "model_validation_predictions.parquet"

if not prediction_file.exists():
    raise SystemExit("ERROR: Prediction Parquet missing.")

con = duckdb.connect(
    str(BASE / "database/expedia_analytics.duckdb"),
    read_only=True
)

prediction_path = str(prediction_file.resolve())
prediction_path = prediction_path.replace("\\", "\\\\").replace("'", "''")

prediction_stats = con.execute(f"""
    SELECT
        COUNT(*) AS rows,
        COUNT(DISTINCT srch_id) AS searches,
        COUNT(DISTINCT target) AS targets,
        COUNT(*) FILTER (
            WHERE predicted_score < 0 OR predicted_score > 1
        ) AS invalid_scores
    FROM read_parquet('{prediction_path}')
""").fetchone()

print("Prediction records:", f"{prediction_stats[0]:,}")
print("Distinct searches:", f"{prediction_stats[1]:,}")
print("Model targets:", prediction_stats[2])
print("Invalid scores:", prediction_stats[3])

if prediction_stats[3] > 0:
    raise SystemExit("ERROR: Invalid prediction probabilities.")

if prediction_stats[2] != 2:
    raise SystemExit("ERROR: Expected two prediction targets.")

print("\n========== 4. RECOMMENDATION OUTPUT VALIDATION ==========")

submission = REC / "expedia_hotel_recommendations_baseline.csv"

if not submission.exists():
    raise SystemExit("ERROR: Recommendation output missing.")

submission_path = str(submission.resolve())
submission_path = submission_path.replace("\\", "\\\\").replace("'", "''")

submission_stats = con.execute(f"""
    SELECT
        COUNT(*) AS total_rows,
        COUNT(DISTINCT id) AS unique_ids,
        COUNT(*) FILTER (
            WHERE id IS NULL OR hotel_cluster IS NULL
        ) AS null_rows,
        COUNT(*) FILTER (
            WHERE ARRAY_LENGTH(
                STRING_SPLIT(CAST(hotel_cluster AS VARCHAR), ' ')
            ) != 5
        ) AS invalid_cluster_rows
    FROM read_csv_auto('{submission_path}', header=true)
""").fetchone()

print("Submission records:", f"{submission_stats[0]:,}")
print("Unique IDs:", f"{submission_stats[1]:,}")
print("Null records:", submission_stats[2])
print("Invalid Top-5 records:", submission_stats[3])

if submission_stats[0] != submission_stats[1]:
    raise SystemExit("ERROR: Duplicate recommendation IDs.")

if submission_stats[2] or submission_stats[3]:
    raise SystemExit("ERROR: Invalid recommendation output.")

con.close()

print("\n========== 5. COMPARATIVE REPORT ==========")

comparison_rows = []

for _, row in metrics.iterrows():

    for metric in [
        "roc_auc",
        "average_precision",
        "brier_score",
        "model_ndcg_at_5",
        "position_baseline_ndcg_at_5"
    ]:

        comparison_rows.append({
            "model": row["target"],
            "metric": metric,
            "value": row[metric]
        })

for metric, value in rec_values.items():

    comparison_rows.append({
        "model": "Hotel Recommendation",
        "metric": metric,
        "value": value
    })

comparison_file = OUT / "final_model_comparison.csv"

pd.DataFrame(comparison_rows).to_csv(
    comparison_file,
    index=False
)

def number(value):
    if pd.isna(value):
        return "N/A"
    return f"{float(value):,.6f}"

report = [
    "# Expedia Machine Learning — Final Evaluation",
    "",
    "## 1. Executive Summary",
    "",
    "Three analytical models were developed using the official Expedia competition datasets.",
    "",
    "1. Hotel Click Prediction",
    "2. Hotel Booking Prediction",
    "3. Destination-aware Hotel Recommendation",
    "",
    "## 2. Classification Model Performance",
    "",
    "| Metric | Click Prediction | Booking Prediction |",
    "|---|---:|---:|"
]

click = metrics.loc[
    metrics["target"] == "click_bool"
].iloc[0]

booking = metrics.loc[
    metrics["target"] == "booking_bool"
].iloc[0]

for metric, label in [
    ("roc_auc", "ROC-AUC"),
    ("average_precision", "PR-AUC"),
    ("brier_score", "Brier Score"),
    ("model_ndcg_at_5", "Model NDCG@5"),
    ("position_baseline_ndcg_at_5", "Position Baseline NDCG@5")
]:
    report.append(
        f"| {label} | {number(click[metric])} | "
        f"{number(booking[metric])} |"
    )

report.extend([
    "",
    "Both models use group-based validation by search session.",
    "The click and booking targets are trained independently.",
    "",
    "## 3. Hotel Recommendation Performance",
    "",
    "| Metric | Destination-aware | Global Popularity |",
    "|---|---:|---:|"
])

for metric, baseline in [
    ("Hit Rate@5", "Global Popularity Hit Rate@5"),
    ("MRR@5", "Global Popularity MRR@5")
]:
    report.append(
        f"| {metric} | {number(rec_values[metric])} | "
        f"{number(rec_values[baseline])} |"
    )

for metric in ["NDCG@5", "Validation Events"]:
    report.append(
        f"| {metric} | {number(rec_values[metric])} | N/A |"
    )

hit_delta = (
    float(rec_values["Hit Rate@5"])
    - float(rec_values["Global Popularity Hit Rate@5"])
)

mrr_delta = (
    float(rec_values["MRR@5"])
    - float(rec_values["Global Popularity MRR@5"])
)

report.extend([
    "",
    f"- Hit Rate@5 difference: {hit_delta:+.6f}",
    f"- MRR@5 difference: {mrr_delta:+.6f}",
    "",
    "## 4. Model Validation",
    "",
    f"- Classification prediction records: {prediction_stats[0]:,}",
    f"- Distinct validation searches: {prediction_stats[1]:,}",
    f"- Recommendation test records: {submission_stats[0]:,}",
    f"- Unique recommendation IDs: {submission_stats[1]:,}",
    f"- Invalid recommendation rows: {submission_stats[3]}",
    "",
    "## 5. Methodological Limitations",
    "",
    "- Classification models use a sampled 30,000-search-session dataset.",
    "- Classification validation is grouped by search session, not a future-time holdout.",
    "- Existing search position is included as a classification feature; ranking comparisons are therefore not independent of the existing position.",
    "- Recommendation validation uses a temporal holdout and a sample of up to 100,000 events.",
    "- Recommendation is a popularity-based baseline, not a personalized collaborative filtering system.",
    "- Destination-aware and global recommendation results are evaluated using the same validation events.",
    "- Recommendation metrics are internal validation results, not official Kaggle competition scores.",
    "- Statistical associations and predictive performance do not establish causality.",
    "",
    "## 6. Artifacts",
    "",
    "- `models/expedia_click_model.joblib`",
    "- `models/expedia_booking_model.joblib`",
    "- `reports/recommendations/expedia_hotel_recommendations_baseline.csv`",
    "- `reports/python_eda/ml_model_metrics.csv`",
    "- `reports/python_eda/final_model_comparison.csv`",
    "- `reports/python_eda/model_validation_predictions.parquet`",
    "",
    "## 7. Conclusion",
    "",
    "The project now includes search behavior analysis, click and booking prediction,",
    "and a destination-aware hotel recommendation baseline.",
    "Further improvements should be guided by measured validation results,",
    "more advanced ranking methods, and additional temporal and geographic testing."
])

report_file = OUT / "final_model_evaluation.md"

report_file.write_text(
    "\n".join(report) + "\n",
    encoding="utf-8"
)

print("Comparison:", comparison_file)
print("Evaluation report:", report_file)

print("\n========== FINAL ML VALIDATION ==========")
print("Classification models: PASS")
print("Prediction Parquet: PASS")
print("Recommendation output: PASS")
print("Comparative report: PASS")

print("\nSUCCESS: STEP 7-4 COMPLETE")
