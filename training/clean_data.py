"""Ham CSV salt okunur açılır ve yalnız izinli sütunlar diske yazılır."""
import argparse
import hashlib
import tempfile
from http.client import HTTPException
from time import sleep
from urllib.request import Request, urlopen
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
COLUMNS = {
    "Order Id": "order_reference", "Order Item Id": "order_item_reference",
    "Order Item Quantity": "quantity", "Order Item Product Price": "product_price",
    "Order Item Discount Rate": "discount_rate", "order date (DateOrders)": "order_datetime",
    "Days for shipment (scheduled)": "scheduled_days", "Shipping Mode": "shipping_mode",
    "Category Name": "category_name", "Department Name": "department_name", "Market": "market",
    "Order Country": "order_country", "Order Region": "order_region", "Customer Segment": "customer_segment",
    "Type": "payment_type", "Late_delivery_risk": "actual_result", "Delivery Status": "delivery_status",
    "shipping date (DateOrders)": "outcome_recorded_at",
}
NUMERIC = ["quantity", "product_price", "discount_rate", "scheduled_days"]


DATA_URL = ("https://data.mendeley.com/public-files/datasets/8gx2fvg2k6/"
            "files/72784be5-36d3-44fe-b75d-0edbf1999f65/file_downloaded")
DATA_SHA256 = "fa6d022ed437155e1a2f0378710602848703c8a7f203f7ff5d77805bf8480aa6"


def download_dataset(target):
    request = Request(DATA_URL, headers={
        "User-Agent": "MAR/1.0 (https://github.com/skanjjo/MAR)", "Accept": "text/csv"
    })
    for attempt in range(1, 4):
        try:
            print(f"DataCo v5 indiriliyor ({attempt}/3)...", flush=True)
            digest = hashlib.sha256()
            with urlopen(request, timeout=60) as response, target.open("wb") as out:
                while chunk := response.read(1024 * 1024):
                    out.write(chunk)
                    digest.update(chunk)
            if digest.hexdigest() != DATA_SHA256:
                raise ValueError("DataCo v5 SHA-256 doğrulaması başarısız.")
            return
        except (OSError, HTTPException, ValueError) as error:
            if attempt == 3:
                raise SystemExit(f"{error} DataCo v5 dosyasını data/raw/DataCoSupplyChainDataset.csv "
                                 "konumuna yerleştirip Docker Compose'u yeniden başlatın.") from error
            sleep(2 * attempt)


def clean(source):
    raw = pd.read_csv(source, encoding="latin1")
    data = raw[list(COLUMNS)].rename(columns=COLUMNS).copy()
    missing = raw.isna().sum().astype(int).to_dict()
    for key in ("order_datetime", "outcome_recorded_at"):
        data[key] = pd.to_datetime(data[key], format="%m/%d/%Y %H:%M", errors="coerce")
    invalid = (data.isna().any(axis=1) | ~data.actual_result.isin([0, 1])
               | (data.quantity <= 0) | (data.product_price < 0)
               | ~data.discount_rate.between(0, 1) | (data.scheduled_days < 0))
    valid = data.loc[~invalid].drop_duplicates()
    if valid.order_item_reference.duplicated().any():
        raise ValueError("Aynı sipariş kaleminde çelişkili satırlar var.")
    # İptallerde sevk sonucu bilinmiyor. Eğitim ve payda dışında kalırlar.
    valid.loc[valid.delivery_status.eq("Shipping canceled"), ["actual_result", "outcome_recorded_at"]] = [None, pd.NaT]
    quartiles = valid[NUMERIC].quantile([.25, .75])
    iqr = quartiles.loc[.75] - quartiles.loc[.25]
    outliers = ((valid[NUMERIC] < quartiles.loc[.25] - 1.5 * iqr) |
                (valid[NUMERIC] > quartiles.loc[.75] + 1.5 * iqr)).sum().to_dict()
    quality = {
        "raw_rows": len(raw), "raw_columns": list(raw.columns), "types": raw.dtypes.astype(str).to_dict(),
        "missing": missing, "duplicate_rows": int(raw.duplicated().sum()), "invalid_rows": int(invalid.sum()),
        "usable_rows": len(valid), "orders": int(valid.order_reference.nunique()),
        "outliers_iqr": outliers, "source_status": valid.delivery_status.value_counts().to_dict(),
        "numeric_ranges": valid[NUMERIC].describe().to_dict(),
    }
    return valid.drop(columns="delivery_status"), quality


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    if args.source.is_file():
        cleaned, report = clean(args.source)
    elif args.source.resolve() == ROOT / "data/raw/DataCoSupplyChainDataset.csv":
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / args.source.name
            download_dataset(source)
            cleaned, report = clean(source)
    else:
        parser.error(f"Dosya bulunamadı: {args.source}")

    output = ROOT / "data/processed/delivery.csv"
    staged = output.with_suffix(".tmp")
    cleaned.to_csv(staged, index=False)
    (ROOT / "reports/quality.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    staged.replace(output)
    print(report["raw_rows"], report["usable_rows"], report["invalid_rows"])
