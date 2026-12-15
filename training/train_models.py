"""Çalıştırma: PYTHONPATH=backend python -m training.train_models"""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.frozen import FrozenEstimator
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, confusion_matrix, f1_score
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

from app.ml import CATEGORIES, NUMERIC, FEATURES, features
from training.evaluate_models import evaluate

ROOT = Path(__file__).resolve().parents[1]


def split(data):
    day = data.order_datetime.dt.normalize()
    cutoffs = day.sort_values().iloc[[int(len(day) * q) for q in (.60, .73, .86)]].to_list()
    window = np.searchsorted(cutoffs, day, side="right")
    windows = pd.Series(window, index=data.index)
    # Zaman sınırını geçen siparişler tüm kümelerden dışarıda bırakılır.
    consistent = windows.groupby(data.order_reference).transform("nunique").eq(1)
    # Her değerlendirme anında geçmiş grubun etiketleri biliniyor olmalıdır.
    return [data.loc[(windows == i) & consistent &
            ((data.outcome_recorded_at < cutoffs[i]) if i < 3 else True)] for i in range(4)]


def operating_point(labels, probabilities):
    candidates = []
    for threshold in np.linspace(.10, .90, 81):
        predicted = probabilities >= threshold
        tn, fp, _, _ = confusion_matrix(labels, predicted, labels=[0, 1]).ravel()
        false_alarm = fp / (tn + fp)
        score = f1_score(labels, predicted, zero_division=0)
        candidates.append((score - .25 * false_alarm, float(threshold)))
    return max(candidates)


def training_data(source, database):
    if not database:
        return pd.read_csv(source, parse_dates=["order_datetime", "outcome_recorded_at"])

    from sqlalchemy import select
    from app import create_app
    from app.models import Record, db

    fields = ["order_reference", "order_datetime", "outcome_recorded_at", "actual_result",
              "scheduled_days", "quantity", "product_price", "discount_rate", *CATEGORIES]
    statement = select(*(getattr(Record, field) for field in fields)).where(
        Record.source_type == "historical", Record.actual_result.is_not(None)).order_by(Record.id)
    with create_app().app_context():
        data = pd.read_sql_query(statement, db.engine)
    data["outcome_recorded_at"] = pd.to_datetime(data["outcome_recorded_at"], utc=True).dt.tz_localize(None)
    return data


def train(database=False):
    source = ROOT / "data/processed/delivery.csv"
    data = training_data(source, database)
    data = data.dropna(subset=["actual_result", "outcome_recorded_at"])
    parts = split(data)
    x_train, x_cal, x_valid, x_test = [features(p) for p in parts]
    y_train, y_cal, y_valid, y_test = [p.actual_result.astype(int) for p in parts]
    choices = [
        ("Dummy Classifier", DummyClassifier(strategy="prior")),
        ("Logistic Regression", LogisticRegression(max_iter=500, random_state=42)),
        ("Decision Tree", DecisionTreeClassifier(max_depth=10, min_samples_leaf=60, random_state=42)),
        ("Random Forest", RandomForestClassifier(n_estimators=60, max_depth=13, min_samples_leaf=20, n_jobs=2, random_state=42)),
        ("Gradient Boosting", GradientBoostingClassifier(n_estimators=65, max_depth=3, random_state=42)),
        ("K-Nearest Neighbors", KNeighborsClassifier(n_neighbors=45, n_jobs=2)),
    ]
    trained = []
    for name, estimator in choices:
        limited = name == "K-Nearest Neighbors"
        start = perf_counter()
        prep = ColumnTransformer([("numeric", StandardScaler(), NUMERIC),
                                  ("category", OneHotEncoder(handle_unknown="ignore"), CATEGORIES)])
        base = make_pipeline(prep, estimator)
        if limited:
            sampled = x_train.sample(n=min(len(x_train), 4000), random_state=42)
            base.fit(sampled, y_train.loc[sampled.index])
        else:
            base.fit(x_train, y_train)
        model = CalibratedClassifierCV(FrozenEstimator(base), method="sigmoid")
        model.fit(x_cal, y_cal)
        seconds = perf_counter() - start
        probability = model.predict_proba(x_valid)[:, 1]
        operating_score, threshold = operating_point(y_valid, probability)
        score = operating_score - .25 * brier_score_loss(y_valid, probability)
        trained.append((name, model, threshold, seconds, limited, score))
        print(name, round(seconds, 2), flush=True)
    selected = max((item for item in trained if not item[4]), key=lambda item: item[5])[0]
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    now = datetime.now(timezone.utc)
    version = now.strftime("%Y%m%dT%H%M%SZ") + "-" + digest[:10]
    options = {field: sorted(x_train[field].unique().tolist()) for field in CATEGORIES}
    model_rows = []
    for name, model, threshold, seconds, limited, score in trained:
        indices = x_test.sample(n=min(5000, len(x_test)), random_state=42).index if limited else x_test.index
        metrics = evaluate(model, x_test.loc[indices], y_test.loc[indices], threshold)
        model_rows.append(dict(name=name, threshold=threshold, limited=limited, selection_score=score,
                               training_seconds=seconds, train_size=min(4000, len(x_train)) if limited else len(x_train),
                               test_size=len(indices), **metrics))
        if name == selected:
            joblib.dump(model, ROOT / "models" / (version + ".joblib"), compress=3)
    manifest = dict(version=version, trained_at=now.isoformat(), source_sha256=digest, selected=selected,
                    sklearn=sklearn.__version__, features=FEATURES, options=options, models=model_rows,
                    split=[dict(rows=len(p), orders=int(p.order_reference.nunique()),
                                start=str(p.order_datetime.min()), end=str(p.order_datetime.max())) for p in parts])
    (ROOT / "models/manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")
    print(selected, manifest["split"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", action="store_true")
    train(parser.parse_args().database)
