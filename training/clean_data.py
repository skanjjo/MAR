"""Ham CSV salt okunur açılır ve yalnız izinli sütunlar diske yazılır."""
import argparse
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
    cleaned, report = clean(args.source)
    cleaned.to_csv(ROOT / "data/processed/delivery.csv", index=False)
    (ROOT / "reports/quality.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    print(report["raw_rows"], report["usable_rows"], report["invalid_rows"])
