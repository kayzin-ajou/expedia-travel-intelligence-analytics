from pathlib import Path
import pandas as pd
import duckdb
import joblib
import py_compile

BASE = Path(__file__).resolve().parents[1]


def test_required_files():

    required = [
        "database/expedia_analytics.duckdb",
        "dashboard/app.py",
        "dashboard/requirements.txt",
        "dashboard/data/executive_kpis.csv",
        "dashboard/data/search_kpis.csv",
        "dashboard/data/recommendation_kpis.csv",
        "reports/excel/Expedia_Business_Analytics_Report.xlsx",
        "reports/python_eda/ml_model_metrics.csv",
        "reports/recommendations/recommendation_baseline_metrics.csv",
        "reports/recommendations/expedia_hotel_recommendations_baseline.csv",
    ]

    for filename in required:
        assert (BASE / filename).is_file(), f"Missing: {filename}"


def test_duckdb_warehouse():

    db = BASE / "database/expedia_analytics.duckdb"

    con = duckdb.connect(str(db), read_only=True)

    tables = {
        row[0] for row in con.execute("""
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'analytics'
        """).fetchall()
    }

    assert "search_kpis" in tables
    assert "recommendation_kpis" in tables

    for table in ["search_kpis", "recommendation_kpis"]:

        count = con.execute(
            f'SELECT COUNT(*) FROM analytics."{table}"'
        ).fetchone()[0]

        assert count > 0, f"Empty table: {table}"

    con.close()


def test_search_and_recommendation_kpis():

    for filename in [
        "search_kpis.csv",
        "recommendation_kpis.csv",
        "executive_kpis.csv"
    ]:

        df = pd.read_csv(
            BASE / "dashboard/data" / filename
        )

        assert not df.empty
        assert len(df.columns) > 1


def test_classification_models():

    models = {
        "click_bool": "expedia_click_model.joblib",
        "booking_bool": "expedia_booking_model.joblib"
    }

    for target, filename in models.items():

        path = BASE / "models" / filename

        assert path.exists()

        artifact = joblib.load(path)

        assert artifact["target"] == target
        assert len(artifact["features"]) > 0


def test_classification_metrics():

    path = BASE / "reports/python_eda/ml_model_metrics.csv"

    df = pd.read_csv(path)

    assert {"click_bool", "booking_bool"}.issubset(
        set(df["target"])
    )

    for column in [
        "roc_auc",
        "average_precision",
        "brier_score"
    ]:

        assert column in df.columns

        values = pd.to_numeric(
            df[column], errors="coerce"
        ).dropna()

        assert not values.empty
        assert values.between(0, 1).all()


def test_recommendation_metrics():

    path = (
        BASE /
        "reports/recommendations/recommendation_baseline_metrics.csv"
    )

    df = pd.read_csv(path)

    assert {"metric", "value"}.issubset(df.columns)

    required = {
        "Hit Rate@5",
        "MRR@5",
        "NDCG@5"
    }

    assert required.issubset(set(df["metric"]))

    values = pd.to_numeric(
        df.loc[df["metric"].isin(required), "value"],
        errors="coerce"
    )

    assert values.notna().all()
    assert values.between(0, 1).all()


def test_recommendation_output():

    path = (
        BASE /
        "reports/recommendations/expedia_hotel_recommendations_baseline.csv"
    )

    df = pd.read_csv(path, nrows=1000)

    assert {"id", "hotel_cluster"}.issubset(df.columns)
    assert not df.empty
    assert df["id"].notna().all()
    assert df["hotel_cluster"].notna().all()

    for value in df["hotel_cluster"]:
        assert len(str(value).split()) == 5


def test_excel_workbook():

    from openpyxl import load_workbook

    path = (
        BASE /
        "reports/excel/Expedia_Business_Analytics_Report.xlsx"
    )

    wb = load_workbook(path, read_only=True)

    assert "Executive Dashboard" in wb.sheetnames
    assert "Methodology" in wb.sheetnames

    assert len(wb.sheetnames) >= 10

    wb.close()


def test_tableau_data():

    folder = BASE / "reports/tableau_data"

    assert folder.exists()

    required = [
        "executive_kpis.csv",
        "search_kpis.csv",
        "recommendation_kpis.csv",
        "tableau_data_catalog.csv"
    ]

    for filename in required:

        path = folder / filename

        assert path.exists()
        assert path.stat().st_size > 0


def test_streamlit_data_package():

    folder = BASE / "dashboard/data"

    files = list(folder.glob("*.csv"))

    assert len(files) >= 3

    for path in files:
        assert path.stat().st_size > 0

    # Raw archives and database files must not be
    # included in the public application data folder.
    for path in folder.iterdir():
        assert path.suffix.lower() == ".csv", (
            f"Unexpected deployment file: {path.name}"
        )


def test_streamlit_syntax():

    py_compile.compile(
        str(BASE / "dashboard/app.py"),
        doraise=True
    )


def test_streamlit_all_pages():

    from streamlit.testing.v1 import AppTest

    app = BASE / "dashboard/app.py"

    pages = [
        "Executive Overview",
        "Search Performance",
        "Customer Segments",
        "Recommendation Analytics",
        "Machine Learning",
        "Data & Methodology"
    ]

    at = AppTest.from_file(
        str(app),
        default_timeout=30
    )

    at.run(timeout=30)

    assert len(at.exception) == 0, str(at.exception)

    assert len(at.radio) >= 1

    for page in pages:

        at.radio[0].set_value(page)
        at.run(timeout=30)

        assert len(at.exception) == 0, (
            f"Application error on {page}: {at.exception}"
        )

        print(f"PASS: {page}")
