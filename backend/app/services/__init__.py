from datetime import datetime
from decimal import Decimal, InvalidOperation
from functools import lru_cache
import re

import joblib
from flask import abort, current_app
from sqlalchemy import select

from config import ROOT
from ..ml import CATEGORIES, features
from ..models import MLModel, db

FIELDS = ["order_reference", "order_datetime", "quantity", "product_price", "discount_rate",
          "scheduled_days", *CATEGORIES, "conditional_loss", "currency"]


def active_model():
    return db.session.scalar(select(MLModel).where(MLModel.status == "active").order_by(MLModel.id.desc()))


def validate(body, model):
    if not isinstance(body, dict) or set(body) - set(FIELDS):
        abort(400, "Send an object containing only supported input fields.")
    reference = body.get("order_reference")
    if not isinstance(reference, str) or not reference.strip() or len(reference.strip()) > 96:
        abort(422, "Provide an order reference of up to 96 characters.")
    values = {"order_reference": reference.strip()}
    try:
        date = datetime.fromisoformat(body["order_datetime"])
        if date.tzinfo is not None or "T" not in body["order_datetime"] or date.year < 1900:
            raise ValueError
        values["order_datetime"] = date
    except (KeyError, TypeError, ValueError):
        abort(422, "Provide a local order date and time without a timezone.")
    limits = {"quantity": (1, 2147483647, 0), "scheduled_days": (0, 2147483647, 0),
              "product_price": (0, 99999999999, 5), "discount_rate": (0, 1, 6),
              "conditional_loss": (0, 99999999999999, 2)}
    for field, (minimum, maximum, scale) in limits.items():
        value = body.get(field)
        if field == "conditional_loss" and value in (None, ""):
            values[field] = None
            continue
        try:
            number = Decimal(str(value))
            if (not number.is_finite() or not minimum <= number <= maximum
                    or number != number.quantize(Decimal(1).scaleb(-scale))):
                raise ValueError
        except (InvalidOperation, ValueError):
            abort(422, f"Invalid {field}. Expected {minimum}–{maximum} and up to {scale} decimal places.")
        values[field] = number if scale else int(number)
    currency = body.get("currency") or None
    if values["conditional_loss"] is not None:
        if not isinstance(currency, str) or not re.fullmatch("[A-Z]{3}", currency):
            abort(422, "Enter a three-letter currency code for the estimated loss.")
    elif currency is not None:
        abort(422, "Currency requires an estimated loss.")
    values["currency"] = currency
    for field in CATEGORIES:
        if body.get(field) not in model.details["options"][field]:
            abort(422, f"Unsupported {field}. Choose an option from the training vocabulary.")
        values[field] = body[field]
    return values


@lru_cache(maxsize=4)
def load_model(name):
    return joblib.load(ROOT / "models" / name)


def predict(values, model):
    row = {key: float(value) if isinstance(value, Decimal) else value for key, value in values.items()}
    frame = features([row])
    probability = float(load_model(model.model_path).predict_proba(frame)[0, 1])
    bounds = current_app.config["RISK_BOUNDS"]
    level = ["Low", "Medium", "High", "Critical"][sum(probability >= value for value in bounds)]
    loss = values["conditional_loss"]
    snapshot = frame.to_dict("records")[0]
    snapshot["order_datetime"] = values["order_datetime"].isoformat()
    return dict(probability=probability, predicted_class=int(probability >= model.threshold),
                risk_level=level, conditional_loss=loss, currency=values["currency"],
                expected_loss=None if loss is None else (Decimal(str(probability)) * loss).quantize(Decimal(".01")),
                input_snapshot=snapshot)
