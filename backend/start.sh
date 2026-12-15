#!/bin/sh
set -eu
flask --app run db upgrade --directory backend/migrations
if [ ! -s data/processed/delivery.csv ] || [ ! -s reports/quality.json ]; then
    python -m training.clean_data data/raw/DataCoSupplyChainDataset.csv
fi
if [ ! -f models/manifest.json ] || ! python -c 'import json,pathlib,sklearn,hashlib; p=pathlib.Path("models"); m=json.loads((p/"manifest.json").read_text()); assert m["sklearn"]==sklearn.__version__; assert (p/(m["version"]+".joblib")).is_file(); assert m["source_sha256"]==hashlib.sha256(pathlib.Path("data/processed/delivery.csv").read_bytes()).hexdigest()'; then
    python -m training.seed --records-only
    python -m training.train_models --database
fi
python -m training.seed
exec gunicorn --bind 0.0.0.0:8000 --workers 2 run:app
