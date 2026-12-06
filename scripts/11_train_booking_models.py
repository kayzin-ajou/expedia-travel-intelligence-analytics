from pathlib import Path
import json
import joblib
import duckdb
import numpy as np
import pandas as pd

from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import GroupShuffleSplit
from sklearn.metrics import (
    roc_auc_score,
    average_precision_score,
    brier_score_loss
)

DB = Path("database/expedia_analytics.duckdb")
MODEL_DIR = Path("models")
OUT = Path("reports/python_eda")

MODEL_DIR.mkdir(exist_ok=True)
OUT.mkdir(exist_ok=True)

SEARCH_LIMIT = 30000
RANDOM_STATE = 42

if not DB.exists():
    raise SystemExit("ERROR: Warehouse database not found.")

con = duckdb.connect(str(DB), read_only=True)
con.execute("SET memory_limit='2GB'")
con.execute("SET threads=4")
con.execute("SET preserve_insertion_order=false")

print("\n========== INSPECT SEARCH SCHEMA ==========")

schema = con.execute(
    "DESCRIBE SELECT * FROM search.train"
).fetchall()

available = {r[0] for r in schema}

required = {"srch_id", "click_bool", "booking_bool"}

if not required.issubset(available):
    raise SystemExit(
        f"ERROR: Missing required columns: {required - available}"
    )

# Exclude identifiers and outcome leakage.
candidate_features = [
    "position",
    "price_usd",
    "prop_starrating",
    "prop_review_score",
    "prop_location_score1",
    "prop_location_score2",
    "prop_log_historical_price",
    "promotion_flag",
    "srch_length_of_stay",
    "srch_booking_window",
    "srch_adults_count",
    "srch_children_count",
    "srch_room_count",
    "srch_saturday_night_bool",
    "random_bool",
    "prop_brand_bool",
    "orig_destination_distance",
]

features = [
    c for c in candidate_features if c in available
]

if "date_time" in available:
    features.extend([
        "search_month",
        "search_day_of_week",
        "search_hour"
    ])

if len(features) < 5:
    raise SystemExit("ERROR: Insufficient modeling features.")

print("Available features:", features)

# Build query dynamically using actual warehouse columns.
select_parts = [
    't."srch_id" AS srch_id',
    'TRY_CAST(t."click_bool" AS INTEGER) AS click_bool',
    'TRY_CAST(t."booking_bool" AS INTEGER) AS booking_bool'
]

for feature in features:

    if feature == "search_month":
        expression = 'EXTRACT(MONTH FROM t."date_time")'
    elif feature == "search_day_of_week":
        expression = 'EXTRACT(DOW FROM t."date_time")'
    elif feature == "search_hour":
        expression = 'EXTRACT(HOUR FROM t."date_time")'
    else:
        expression = f'TRY_CAST(t."{feature}" AS DOUBLE)'

    select_parts.append(
        f'{expression} AS "{feature}"'
    )

query = f"""
WITH sampled_searches AS (
    SELECT srch_id
    FROM search.train
    GROUP BY srch_id
    ORDER BY hash(srch_id), srch_id
    LIMIT {SEARCH_LIMIT}
)
SELECT
    {", ".join(select_parts)}
FROM search.train t
INNER JOIN sampled_searches s
    ON t.srch_id = s.srch_id
WHERE TRY_CAST(t.click_bool AS INTEGER) IN (0, 1)
  AND TRY_CAST(t.booking_bool AS INTEGER) IN (0, 1)
"""

print("\n========== EXTRACT MODELING SAMPLE ==========")

df = con.execute(query).df()
con.close()

if df.empty:
    raise SystemExit("ERROR: No modeling records extracted.")

df = df.replace([np.inf, -np.inf], np.nan)

X = df[features].apply(
    pd.to_numeric, errors="coerce"
)

# Remove features with no usable variation.
features = [
    c for c in X.columns
    if X[c].notna().any()
    and X[c].nunique(dropna=True) > 1
]

X = X[features]

if len(features) < 3:
    raise SystemExit("ERROR: Insufficient usable features.")

print("Sample rows:", f"{len(df):,}")
print("Unique searches:", f"{df.srch_id.nunique():,}")
print("Feature count:", len(features))

# Split by search session to prevent session leakage.
splitter = GroupShuffleSplit(
    n_splits=1,
    test_size=0.20,
    random_state=RANDOM_STATE
)

train_idx, test_idx = next(
    splitter.split(X, groups=df["srch_id"])
)

X_train = X.iloc[train_idx]
X_test = X.iloc[test_idx]

train_df = df.iloc[train_idx].reset_index(drop=True)
test_df = df.iloc[test_idx].reset_index(drop=True)

assert set(train_df.srch_id).isdisjoint(
    set(test_df.srch_id)
)

print("\n========== GROUP SPLIT ==========")
print("Training rows:", f"{len(train_idx):,}")
print("Validation rows:", f"{len(test_idx):,}")
print("Training searches:", f"{train_df.srch_id.nunique():,}")
print("Validation searches:", f"{test_df.srch_id.nunique():,}")
print("Session overlap: ZERO")

def dcg(relevance):
    relevance = np.asarray(relevance, dtype=float)

    if len(relevance) == 0:
        return 0.0

    discounts = np.log2(
        np.arange(2, len(relevance) + 2)
    )

    gains = (2 ** relevance - 1) / discounts

    return float(gains.sum())

def ndcg_at_k(frame, relevance, scores=None, k=5):

    relevance = np.asarray(relevance)
    values = []
    eligible = 0

    for _, positions in frame.groupby(
        "srch_id", sort=False
    ).indices.items():

        idx = np.asarray(positions)
        actual = relevance[idx]

        ideal = np.sort(actual)[::-1][:k]
        ideal_dcg = dcg(ideal)

        if ideal_dcg == 0:
            continue

        eligible += 1

        if scores is not None:
            order = np.argsort(
                -scores[idx], kind="mergesort"
            )[:k]

        else:
            if "position" not in frame.columns:
                continue

            position = pd.to_numeric(
                frame.iloc[idx]["position"],
                errors="coerce"
            ).to_numpy()

            position = np.where(
                np.isfinite(position),
                position,
                np.inf
            )

            order = np.argsort(
                position, kind="mergesort"
            )[:k]

        values.append(
            dcg(actual[order]) / ideal_dcg
        )

    return (
        float(np.mean(values)) if values else None,
        eligible
    )

metrics = []
prediction_frames = []

for target in ["click_bool", "booking_bool"]:

    print(f"\n========== TRAIN {target.upper()} ==========")

    y = df[target].astype(int)

    y_train = y.iloc[train_idx]
    y_test = y.iloc[test_idx]

    if y_train.nunique() < 2 or y_test.nunique() < 2:
        raise SystemExit(
            f"ERROR: Insufficient target classes for {target}."
        )

    model = HistGradientBoostingClassifier(
        max_iter=100,
        learning_rate=0.08,
        max_leaf_nodes=31,
        min_samples_leaf=30,
        l2_regularization=1.0,
        early_stopping=True,
        validation_fraction=0.1,
        n_iter_no_change=10,
        random_state=RANDOM_STATE
    )

    model.fit(X_train, y_train)

    scores = model.predict_proba(X_test)[:, 1]

    roc_auc = roc_auc_score(y_test, scores)
    pr_auc = average_precision_score(y_test, scores)
    brier = brier_score_loss(y_test, scores)

    model_ndcg, eligible_groups = ndcg_at_k(
        test_df,
        y_test.to_numpy(),
        scores=scores,
        k=5
    )

    baseline_ndcg, _ = ndcg_at_k(
        test_df,
        y_test.to_numpy(),
        scores=None,
        k=5
    )

    filename = (
        "expedia_click_model.joblib"
        if target == "click_bool"
        else "expedia_booking_model.joblib"
    )

    model_path = MODEL_DIR / filename

    joblib.dump({
        "model": model,
        "features": features,
        "target": target,
        "random_state": RANDOM_STATE,
        "training_searches": int(
            train_df.srch_id.nunique()
        )
    }, model_path)

    metrics.append({
        "target": target,
        "train_rows": len(train_idx),
        "validation_rows": len(test_idx),
        "training_searches": train_df.srch_id.nunique(),
        "validation_searches": test_df.srch_id.nunique(),
        "positive_rate": round(float(y_test.mean()), 6),
        "roc_auc": round(float(roc_auc), 6),
        "average_precision": round(float(pr_auc), 6),
        "brier_score": round(float(brier), 6),
        "model_ndcg_at_5": (
            round(model_ndcg, 6)
            if model_ndcg is not None else None
        ),
        "position_baseline_ndcg_at_5": (
            round(baseline_ndcg, 6)
            if baseline_ndcg is not None else None
        ),
        "ndcg_eligible_searches": eligible_groups,
        "model_file": str(model_path)
    })

    predictions = test_df[
        ["srch_id"] +
        (["position"] if "position" in test_df.columns else [])
    ].copy()

    predictions["target"] = target
    predictions["actual"] = y_test.to_numpy()
    predictions["predicted_score"] = scores

    prediction_frames.append(predictions)

    print("ROC-AUC:", round(roc_auc, 6))
    print("PR-AUC:", round(pr_auc, 6))
    print("Brier score:", round(brier, 6))
    print("Model NDCG@5:", model_ndcg)
    print("Position baseline NDCG@5:", baseline_ndcg)
    print("Saved:", model_path)

# Export evaluation results.
metrics_df = pd.DataFrame(metrics)

metrics_df.to_csv(
    OUT / "ml_model_metrics.csv",
    index=False
)

predictions_df = pd.concat(
    prediction_frames,
    ignore_index=True
)

predictions_df.to_parquet(
    OUT / "model_validation_predictions.parquet",
    index=False,
    compression="zstd"
)

# Reproducibility metadata.
metadata = {
    "dataset": "Expedia Personalized Search",
    "warehouse_table": "search.train",
    "sampled_searches": SEARCH_LIMIT,
    "actual_searches": int(df.srch_id.nunique()),
    "sample_rows": int(len(df)),
    "features": features,
    "targets": ["click_bool", "booking_bool"],
    "split_method": "GroupShuffleSplit by srch_id",
    "validation_fraction": 0.20,
    "random_state": RANDOM_STATE,
    "models": [
        "HistGradientBoostingClassifier"
    ]
}

(OUT / "model_metadata.json").write_text(
    json.dumps(metadata, indent=2),
    encoding="utf-8"
)

# Model documentation.
card = [
    "# Expedia Search Prediction Models",
    "",
    "## Objective",
    "Predict hotel click and booking outcomes using historical search-result data.",
    "",
    "## Dataset",
    "- Source: Expedia Personalized Hotel Search competition",
    "- Warehouse: `search.train`",
    f"- Sampled search sessions: {df.srch_id.nunique():,}",
    f"- Sample rows: {len(df):,}",
    "",
    "## Features",
]

card.extend([f"- `{f}`" for f in features])

card.extend([
    "",
    "## Model",
    "- HistGradientBoostingClassifier",
    "- Group-based 80/20 training and validation split",
    "- Group key: `srch_id`",
    "- Click and booking are trained as separate targets",
    "- Click outcome is not used as a booking-model feature",
    "",
    "## Evaluation",
    "- ROC-AUC",
    "- Average Precision (PR-AUC)",
    "- Brier Score",
    "- NDCG@5",
    "- Existing search-position ranking baseline",
    "",
    "## Limitations",
    "- Results use a sampled training dataset.",
    "- Validation is grouped by search session, not a future-time holdout.",
    "- NDCG is calculated only for searches with at least one positive outcome.",
    "- The model is a prototype, not a production recommendation service.",
    "- Predictive association does not establish causality.",
    "- Predicted scores should not be treated as calibrated booking probabilities.",
    "",
    "## Artifacts",
    "- `models/expedia_click_model.joblib`",
    "- `models/expedia_booking_model.joblib`",
    "- `reports/python_eda/ml_model_metrics.csv`",
    "- `reports/python_eda/model_validation_predictions.parquet`"
])

(OUT / "model_card.md").write_text(
    "\n".join(card),
    encoding="utf-8"
)

print("\n========== MODELING COMPLETE ==========")
print("Models saved:", len(metrics))
print("Metrics:", OUT / "ml_model_metrics.csv")
print("Predictions:", OUT / "model_validation_predictions.parquet")
print("Model card:", OUT / "model_card.md")

print("\nSUCCESS: STEP 7-2 COMPLETE")
