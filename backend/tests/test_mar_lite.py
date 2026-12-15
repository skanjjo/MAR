import os
from decimal import Decimal

import pandas as pd
import pytest
from sqlalchemy import text

from app import create_app
from app.ml import FEATURES, features
from app.models import db
from config import ROOT
from training.train_models import split


@pytest.fixture
def client():
    uri = os.environ["DATABASE_URL"]
    assert uri.split("/")[-1] == "mar_lite_test"
    app = create_app({"TESTING": True})
    with app.app_context():
        assert db.session.execute(text("SELECT current_database()")).scalar() == "mar_lite_test"
        assert db.session.execute(text("SELECT count(*) FROM alembic_version")).scalar() == 1
    return app.test_client()


def test_source_and_temporal_contract():
    path = ROOT / "data/processed/delivery.csv"
    frame = pd.read_csv(path, parse_dates=["order_datetime", "outcome_recorded_at"])
    assert len(frame) == 180519
    assert frame.order_item_reference.is_unique
    assert frame.order_reference.nunique() == 65752
    assert frame.actual_result.isna().sum() == 7754
    assert "Customer Email" not in frame.columns
    assert features(frame.head()).columns.tolist() == FEATURES
    assert "actual_result" not in FEATURES
    previous_orders = set()
    previous_end = None
    for part in split(frame.dropna(subset=["actual_result"])):
        orders = set(part.order_reference)
        assert not previous_orders.intersection(orders)
        if previous_end is not None:
            assert previous_end < part.order_datetime.min()
        previous_orders.update(orders)
        previous_end = part.order_datetime.max()


def test_health_analysis_and_seed(client):
    assert client.get("/api/health").status_code == 200
    dashboard = client.get("/api/dashboard").get_json()
    assert dashboard["historical"] == 180519
    assert dashboard["historical_outcomes"]["known_outcomes"] == 172765
    assert dashboard["model"]["name"] == "Gradient Boosting"
    dataset = client.get("/api/datasets").get_json()[0]
    quality = client.get(f"/api/datasets/{dataset['id']}/quality").get_json()
    assert quality["usable_rows"] == 180519
    for kind in ("summary", "distributions", "correlation", "risks", "trends"):
        assert client.get("/api/analysis/" + kind).status_code == 200
    assert len(client.get("/api/models").get_json()) == 6
    assert client.get("/apispec_1.json").status_code == 200


def test_manual_record_workflow(client):
    historical = client.get("/api/records?source_type=historical&per_page=1").get_json()
    assert historical["total"] == 180519 and len(historical["items"]) == 1
    sample = historical["items"][0]
    categories = client.get("/api/options").get_json()["categories"]
    body = dict(order_reference="MAR-LITE-TEST", order_datetime="2018-01-01T12:35",
                quantity=2, product_price=99, discount_rate=.15, scheduled_days=2,
                conditional_loss=120, currency="USD")
    body.update({key: sample[key] if sample[key] in options else options[0] for key, options in categories.items()})
    assert client.post("/api/records", json=body | {"shipping_mode": "unknown"}).status_code == 422
    assert client.post("/api/records", json=body | {"quantity": 0}).status_code == 422
    assert client.delete(f"/api/records/{sample['id']}").status_code == 409
    preview = client.post("/api/predict", json=body).get_json()
    created = client.post("/api/records", json=body)
    assert created.status_code == 201, created.get_json()
    item = created.get_json()
    path = f"/api/records/{item['id']}"
    try:
        pred = item["latest_prediction"]
        assert pred["probability"] == preview["probability"]
        assert 0 <= pred["probability"] <= 1
        bands = ["Low", "Medium", "High", "Critical"]
        assert pred["risk_level"] == bands[sum(pred["probability"] >= x for x in [0.25, 0.5, 0.75])]
        assert -Decimal(".005") <= Decimal(pred["expected_loss"]) - Decimal(str(pred["probability"])) * 120 <= Decimal(".005")
        assert item["actual_result"] is None
        edited = client.put(path, json=body | {"quantity": 4})
        assert edited.status_code == 200 and edited.get_json()["quantity"] == 4
        actual = client.patch(path + "/outcome", json={"actual_result": 1}).get_json()
        assert actual["actual_result"] == 1
        assert "actual_result" not in actual["latest_prediction"]["input_snapshot"]
        listing = client.get("/api/records", query_string={"source_type": "manual", "search": "MAR-LITE-TEST",
                             "from": "2018-01-01", "to": "2018-01-01",
                             "risk_level": actual["latest_prediction"]["risk_level"]})
        assert listing.status_code == 200
        assert listing.get_json()["items"][0]["id"] == item["id"]
        assert client.get("/api/records?page=0").status_code == 400
    finally:
        assert client.delete(path).status_code == 200
    assert client.get(path).status_code == 404
    assert client.get(path + "/predictions").get_json()["total"] == 2
