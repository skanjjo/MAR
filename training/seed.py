"""PostgreSQL'e idempotent veri yükleme ve model kaydı."""
import argparse
import hashlib
import json
from datetime import datetime

import pandas as pd
from sqlalchemy import select, text, update
from sqlalchemy.dialects.postgresql import insert

from app import create_app
from app.models import AnalysisResult, Dataset, MLModel, Record, db
from config import ROOT
from training.explore_data import aggregate


def upsert(entity, values, index):
    statement = insert(entity).values(values)
    changes = {key: statement.excluded[key] for key in values if key not in index}
    statement = statement.on_conflict_do_update(index_elements=index, set_=changes)
    return db.session.execute(statement.returning(statement.table.c.id)).scalar()


def import_records(data_path, digest):
    dataset_id = db.session.scalar(select(Dataset.id).where(Dataset.name == "DataCo Supply Chain"))
    if dataset_id is None:
        dataset_id = upsert(Dataset, dict(name="DataCo Supply Chain", source="https://doi.org/10.17632/8gx2fvg2k6.5",
                                         description="DataCo order items, shipment outcomes. CC BY 4.0.",
                                         record_count=0, feature_count=17), ["name"])
    saved = db.session.scalar(select(AnalysisResult).where(AnalysisResult.dataset_id == dataset_id,
                                                            AnalysisResult.analysis_type == "quality"))
    existing_digest = saved.result.get("processed_sha256") if saved else None
    if existing_digest is not None and existing_digest != digest:
        raise ValueError("Bu veritabanına farklı bir veri sürümü yüklenmiş. Yeni veri için ayrı volume kullan.")
    if existing_digest == digest:
        return

    data = pd.read_csv(data_path, dtype={"order_reference": str, "order_item_reference": str},
                       parse_dates=["order_datetime", "outcome_recorded_at"])
    quality = json.loads((ROOT / "reports/quality.json").read_text(encoding="utf8"))
    quality["processed_sha256"] = digest
    entries = data.astype(object).where(data.notna(), None).to_dict("records")
    for start in range(0, len(entries), 1000):
        batch = entries[start:start + 1000]
        for entry in batch:
            entry.update(dataset_id=dataset_id, source_type="historical")
            if entry["actual_result"] is not None:
                entry["actual_result"] = int(entry["actual_result"])
                # Kaynak duvar saati korunur. UTC burada teknik saklama biçimidir.
                entry["outcome_recorded_at"] = entry["outcome_recorded_at"].tz_localize("UTC").to_pydatetime()
        db.session.execute(insert(Record).on_conflict_do_nothing(
            index_elements=["dataset_id", "order_item_reference"]), batch)
    for kind, result in (aggregate(data) | {"quality": quality}).items():
        upsert(AnalysisResult, dict(dataset_id=dataset_id, analysis_type=kind, result=result),
               ["dataset_id", "analysis_type"])
    db.session.get(Dataset, dataset_id).record_count = len(data)


def register_models(digest):
    manifest = json.loads((ROOT / "models/manifest.json").read_text(encoding="utf8"))
    if digest != manifest["source_sha256"]:
        raise ValueError("Model ve hazırlanan veri farklı sürümleri temsil ediyor.")
    db.session.execute(update(MLModel).values(status="evaluated"))
    for model in manifest["models"]:
        name = model["name"]
        active = name == manifest["selected"]
        upsert(MLModel.__table__, dict(name=name, algorithm=name, version=manifest["version"],
                                     threshold=model["threshold"], trained_at=datetime.fromisoformat(manifest["trained_at"]),
                                     status="active" if active else "evaluated",
                                     model_path=manifest["version"] + ".joblib" if active else None,
                                     metadata=model | {key: manifest[key] for key in ("features", "options", "split", "source_sha256", "sklearn")},
                                     **{key: model[key] for key in ("accuracy", "precision", "recall", "f1_score", "roc_auc", "brier_score")}),
               ["algorithm", "version"])


def seed(records_only=False):
    data_path = ROOT / "data/processed/delivery.csv"
    digest = hashlib.sha256(data_path.read_bytes()).hexdigest()
    with create_app().app_context():
        db.session.execute(text("SELECT pg_advisory_xact_lock(87123519)"))
        import_records(data_path, digest)
        if not records_only:
            register_models(digest)
        db.session.commit()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--records-only", action="store_true")
    seed(parser.parse_args().records_only)
