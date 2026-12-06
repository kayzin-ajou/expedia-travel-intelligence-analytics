from pathlib import Path
import csv
import json
import shutil
import duckdb

DB = Path("database/expedia_analytics.duckdb")
OUT = Path("reports/recommendations")
OUT.mkdir(parents=True, exist_ok=True)

if shutil.disk_usage(Path.home()).free < 2 * 1024**3:
    raise SystemExit("ERROR: At least 2 GB free storage is required.")

con = duckdb.connect(str(DB))
con.execute("SET memory_limit='2GB'")
con.execute("SET threads=4")
con.execute("SET preserve_insertion_order=false")

train_cols = {
    r[0] for r in con.execute(
        "DESCRIBE SELECT * FROM recommendations.train"
    ).fetchall()
}

test_cols = {
    r[0] for r in con.execute(
        "DESCRIBE SELECT * FROM recommendations.test"
    ).fetchall()
}

required_train = {
    "date_time", "srch_destination_id",
    "srch_destination_type_id", "hotel_cluster",
    "is_booking", "cnt"
}

required_test = {
    "id", "srch_destination_id",
    "srch_destination_type_id"
}

if not required_train.issubset(train_cols):
    raise SystemExit(
        f"Missing train columns: {required_train - train_cols}"
    )

if not required_test.issubset(test_cols):
    raise SystemExit(
        f"Missing test columns: {required_test - test_cols}"
    )

print("\n========== TEMPORAL SPLIT ==========")

cutoff = con.execute("""
    SELECT quantile_cont(date_time, 0.8)
    FROM recommendations.train
    WHERE date_time IS NOT NULL
""").fetchone()[0]

if cutoff is None:
    raise SystemExit("ERROR: No valid training timestamps.")

train_count = con.execute("""
    SELECT COUNT(*)
    FROM recommendations.train
    WHERE date_time < ?
""", [cutoff]).fetchone()[0]

validation_count = con.execute("""
    SELECT COUNT(*)
    FROM recommendations.train
    WHERE date_time >= ?
      AND date_time IS NOT NULL
      AND hotel_cluster IS NOT NULL
""", [cutoff]).fetchone()[0]

print("Validation cutoff:", cutoff)
print("Historical training events:", f"{train_count:,}")
print("Available validation events:", f"{validation_count:,}")

print("\n========== CREATE VALIDATION SAMPLE ==========")

con.execute("""
CREATE OR REPLACE TEMP TABLE validation_events AS
SELECT
    ROW_NUMBER() OVER () AS validation_id,
    *
FROM (
    SELECT
        srch_destination_id AS destination_id,
        srch_destination_type_id AS destination_type_id,
        hotel_cluster AS actual_cluster
    FROM recommendations.train
    WHERE date_time >= ?
      AND date_time IS NOT NULL
      AND hotel_cluster IS NOT NULL
    ORDER BY HASH(user_id, date_time, hotel_cluster)
    LIMIT 100000
)
""", [cutoff])

sample_count = con.execute(
    "SELECT COUNT(*) FROM validation_events"
).fetchone()[0]

if sample_count == 0:
    raise SystemExit("ERROR: Validation sample is empty.")

print("Validation sample:", f"{sample_count:,}")

print("\n========== BUILD POPULARITY RANKINGS ==========")

# Destination-level ranking.
con.execute("""
CREATE OR REPLACE TEMP TABLE destination_rank AS
WITH aggregated AS (
    SELECT
        srch_destination_id AS destination_id,
        hotel_cluster,
        SUM(CASE WHEN is_booking = 1 THEN 1 ELSE 0 END)
            AS booking_events,
        SUM(COALESCE(cnt, 0))
            AS interaction_count
    FROM recommendations.train
    WHERE date_time < ?
      AND srch_destination_id IS NOT NULL
      AND hotel_cluster IS NOT NULL
    GROUP BY 1, 2
),
ranked AS (
    SELECT *,
        ROW_NUMBER() OVER (
            PARTITION BY destination_id
            ORDER BY booking_events DESC,
                     interaction_count DESC,
                     hotel_cluster
        ) AS local_rank
    FROM aggregated
)
SELECT * FROM ranked
WHERE local_rank <= 5
""", [cutoff])

# Destination-type ranking.
con.execute("""
CREATE OR REPLACE TEMP TABLE destination_type_rank AS
WITH aggregated AS (
    SELECT
        srch_destination_type_id AS destination_type_id,
        hotel_cluster,
        SUM(CASE WHEN is_booking = 1 THEN 1 ELSE 0 END)
            AS booking_events,
        SUM(COALESCE(cnt, 0))
            AS interaction_count
    FROM recommendations.train
    WHERE date_time < ?
      AND srch_destination_type_id IS NOT NULL
      AND hotel_cluster IS NOT NULL
    GROUP BY 1, 2
),
ranked AS (
    SELECT *,
        ROW_NUMBER() OVER (
            PARTITION BY destination_type_id
            ORDER BY booking_events DESC,
                     interaction_count DESC,
                     hotel_cluster
        ) AS local_rank
    FROM aggregated
)
SELECT * FROM ranked
WHERE local_rank <= 5
""", [cutoff])

# Global ranking.
con.execute("""
CREATE OR REPLACE TEMP TABLE global_rank AS
WITH aggregated AS (
    SELECT
        hotel_cluster,
        SUM(CASE WHEN is_booking = 1 THEN 1 ELSE 0 END)
            AS booking_events,
        SUM(COALESCE(cnt, 0))
            AS interaction_count
    FROM recommendations.train
    WHERE date_time < ?
      AND hotel_cluster IS NOT NULL
    GROUP BY 1
)
SELECT *,
    ROW_NUMBER() OVER (
        ORDER BY booking_events DESC,
                 interaction_count DESC,
                 hotel_cluster
    ) AS local_rank
FROM aggregated
QUALIFY local_rank <= 5
""", [cutoff])

global_count = con.execute(
    "SELECT COUNT(*) FROM global_rank"
).fetchone()[0]

if global_count < 5:
    raise SystemExit("ERROR: Fewer than 5 global clusters.")

print("Destination ranking:", con.execute(
    "SELECT COUNT(*) FROM destination_rank"
).fetchone()[0])

print("Destination type ranking:", con.execute(
    "SELECT COUNT(*) FROM destination_type_rank"
).fetchone()[0])

print("Global clusters:", global_count)

print("\n========== VALIDATION RANKING ==========")

candidate_sql = """
WITH candidates AS (
    SELECT
        v.validation_id,
        d.hotel_cluster,
        1 AS priority,
        d.local_rank
    FROM validation_events v
    JOIN destination_rank d
      ON v.destination_id = d.destination_id

    UNION ALL

    SELECT
        v.validation_id,
        d.hotel_cluster,
        2 AS priority,
        d.local_rank
    FROM validation_events v
    JOIN destination_type_rank d
      ON v.destination_type_id = d.destination_type_id

    UNION ALL

    SELECT
        v.validation_id,
        g.hotel_cluster,
        3 AS priority,
        g.local_rank
    FROM validation_events v
    CROSS JOIN global_rank g
),
deduplicated AS (
    SELECT *,
        ROW_NUMBER() OVER (
            PARTITION BY validation_id, hotel_cluster
            ORDER BY priority, local_rank
        ) AS duplicate_rank
    FROM candidates
),
ranked AS (
    SELECT
        validation_id,
        hotel_cluster,
        ROW_NUMBER() OVER (
            PARTITION BY validation_id
            ORDER BY priority, local_rank, hotel_cluster
        ) AS final_rank
    FROM deduplicated
    WHERE duplicate_rank = 1
)
SELECT * FROM ranked
"""

con.execute(f"""
CREATE OR REPLACE TEMP TABLE validation_ranked AS
{candidate_sql}
""")

con.execute("""
CREATE OR REPLACE TEMP TABLE validation_scores AS
SELECT
    v.validation_id,
    v.actual_cluster,
    MIN(r.final_rank) AS actual_rank
FROM validation_events v
LEFT JOIN validation_ranked r
    ON v.validation_id = r.validation_id
   AND v.actual_cluster = r.hotel_cluster
GROUP BY 1, 2
""")

metrics = con.execute("""
SELECT
    COUNT(*) AS validation_events,
    SUM(CASE WHEN actual_rank <= 5 THEN 1 ELSE 0 END)
        AS hits_at_5,
    AVG(CASE WHEN actual_rank <= 5
        THEN 1.0 ELSE 0.0 END) AS hit_rate_at_5,
    AVG(CASE WHEN actual_rank <= 5
        THEN 1.0 / actual_rank ELSE 0.0 END) AS mrr_at_5,
    AVG(CASE WHEN actual_rank <= 5
        THEN 1.0 / LOG2(actual_rank + 1)
        ELSE 0.0 END) AS ndcg_at_5
FROM validation_scores
""").fetchone()

global_metrics = con.execute("""
SELECT
    AVG(CASE WHEN g.local_rank <= 5
        THEN 1.0 ELSE 0.0 END),
    AVG(CASE WHEN g.local_rank <= 5
        THEN 1.0 / g.local_rank ELSE 0.0 END)
FROM validation_events v
LEFT JOIN global_rank g
    ON v.actual_cluster = g.hotel_cluster
""").fetchone()

metric_rows = [
    ("Validation Events", metrics[0]),
    ("Hits@5", metrics[1]),
    ("Hit Rate@5", metrics[2]),
    ("MRR@5", metrics[3]),
    ("NDCG@5", metrics[4]),
    ("Global Popularity Hit Rate@5", global_metrics[0]),
    ("Global Popularity MRR@5", global_metrics[1]),
]

with (OUT / "recommendation_baseline_metrics.csv").open(
    "w", newline="", encoding="utf-8-sig"
) as f:
    writer = csv.writer(f)
    writer.writerow(["metric", "value"])
    writer.writerows(metric_rows)

print("\n========== VALIDATION RESULTS ==========")

for name, value in metric_rows:
    print(f"{name}: {value}")

print("\n========== GENERATE TEST RECOMMENDATIONS ==========")

test_candidate_sql = """
WITH candidates AS (
    SELECT
        t.id,
        d.hotel_cluster,
        1 AS priority,
        d.local_rank
    FROM recommendations.test t
    JOIN destination_rank d
      ON t.srch_destination_id = d.destination_id

    UNION ALL

    SELECT
        t.id,
        d.hotel_cluster,
        2 AS priority,
        d.local_rank
    FROM recommendations.test t
    JOIN destination_type_rank d
      ON t.srch_destination_type_id = d.destination_type_id

    UNION ALL

    SELECT
        t.id,
        g.hotel_cluster,
        3 AS priority,
        g.local_rank
    FROM recommendations.test t
    CROSS JOIN global_rank g
),
deduplicated AS (
    SELECT *,
        ROW_NUMBER() OVER (
            PARTITION BY id, hotel_cluster
            ORDER BY priority, local_rank
        ) AS duplicate_rank
    FROM candidates
),
ranked AS (
    SELECT
        id,
        hotel_cluster,
        ROW_NUMBER() OVER (
            PARTITION BY id
            ORDER BY priority, local_rank, hotel_cluster
        ) AS final_rank
    FROM deduplicated
    WHERE duplicate_rank = 1
)
SELECT
    id,
    STRING_AGG(
        CAST(hotel_cluster AS VARCHAR),
        ' ' ORDER BY final_rank
    ) AS hotel_cluster
FROM ranked
WHERE final_rank <= 5
GROUP BY id
"""

con.execute(f"""
CREATE OR REPLACE TEMP TABLE test_predictions AS
{test_candidate_sql}
""")

test_count = con.execute(
    "SELECT COUNT(*) FROM recommendations.test"
).fetchone()[0]

prediction_count = con.execute(
    "SELECT COUNT(*) FROM test_predictions"
).fetchone()[0]

invalid_count = con.execute("""
SELECT COUNT(*)
FROM test_predictions
WHERE ARRAY_LENGTH(STRING_SPLIT(hotel_cluster, ' ')) != 5
""").fetchone()[0]

if prediction_count != test_count:
    raise SystemExit(
        f"ERROR: Prediction coverage mismatch "
        f"{prediction_count:,}/{test_count:,}"
    )

if invalid_count:
    raise SystemExit(
        f"ERROR: {invalid_count} predictions do not contain 5 clusters."
    )

output = OUT / "expedia_hotel_recommendations_baseline.csv"
output_sql = str(output.resolve()).replace("\\", "\\\\").replace("'", "''")

con.execute(f"""
COPY (
    SELECT id, hotel_cluster
    FROM test_predictions
    ORDER BY id
)
TO '{output_sql}'
(FORMAT CSV, HEADER, DELIMITER ',')
""")

print("Test records:", f"{test_count:,}")
print("Predictions:", f"{prediction_count:,}")
print("Invalid prediction rows:", invalid_count)
print("Submission file:", output)
print("File size:", f"{output.stat().st_size / (1024**2):.2f} MB")

# Document methodology.
documentation = f"""
# Expedia Hotel Recommendation Baseline

## Method
Destination-aware popularity ranking with three fallback levels.

1. Destination-specific historical popularity.
2. Destination-type historical popularity.
3. Global historical popularity.

Clusters are ranked by booking event count, then reported interaction count.

## Temporal Validation
- Cutoff: {cutoff}
- Historical training events: {train_count:,}
- Validation sample: {sample_count:,}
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
`{output}`
"""

(OUT / "recommendation_baseline_model_card.md").write_text(
    documentation.strip() + "\n",
    encoding="utf-8"
)

con.close()

print("\nSUCCESS: RECOMMENDATION BASELINE COMPLETE")
