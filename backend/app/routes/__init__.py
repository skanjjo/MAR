from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from flask import Blueprint, abort, jsonify, request
from sqlalchemy import func, select, text

from ..models import AnalysisResult, Dataset, MLModel, Prediction, Record, db
from ..services import FIELDS, active_model, predict, validate

api = Blueprint("api", __name__, url_prefix="/api")


def encode(value):
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    return value


def row_dict(row, omit=()):
    return {field.key: encode(getattr(row, field.key)) for field in row.__mapper__.column_attrs if field.key not in omit}


def model_data(model, detailed=False):
    result = row_dict(model, ("details", "model_path"))
    for key in ("train_size", "test_size", "limited", "training_seconds", "prediction_seconds"):
        result[key] = model.details.get(key)
    if detailed:
        result["details"] = {key: value for key, value in model.details.items() if key != "options"}
    return result


def data_set():
    dataset = db.session.scalar(select(Dataset))
    if dataset is None:
        abort(409, "Dataset has not been imported.")
    return dataset


def analysis(kind, dataset_id=None):
    dataset_id = dataset_id if dataset_id is not None else data_set().id
    result = db.session.scalar(select(AnalysisResult).where(
        AnalysisResult.dataset_id == dataset_id, AnalysisResult.analysis_type == kind))
    if result is None:
        abort(404, "Analysis not available.")
    return result.result


def page(query, serializer):
    try:
        number = int(request.args.get("page", 1))
        size = int(request.args.get("per_page", 25))
        if not 1 <= size <= 100 or not 1 <= number <= 1000000:
            raise ValueError
    except ValueError:
        abort(400, "Invalid pagination parameters.")
    result = db.paginate(query, page=number, per_page=size, error_out=False)
    return dict(items=[serializer(item) for item in result.items], total=result.total,
                page=number, pages=result.pages, per_page=size)


def prediction_data(prediction):
    return row_dict(prediction) | {
        "model": model_data(db.session.get(MLModel, prediction.model_id)),
        "compatible": True,
        "explanation": "Estimated probability of the DataCo shipment-delay label. Risk bands follow dashboard policy. Predictions are estimates.",
    }


def record_query():
    return select(Record).where(Record.deleted_at.is_(None))


def get_record(record_id, write=False):
    query = record_query().where(Record.id == record_id)
    item = db.session.scalar(query.with_for_update() if write else query)
    if item is None:
        abort(404, "Record not found.")
    if write and item.source_type != "manual":
        abort(409, "Historical records are read-only.")
    return item


def newest():
    return select(Prediction.id).where(Prediction.record_id == Record.id).order_by(
        Prediction.id.desc()).limit(1).correlate(Record).scalar_subquery()


def record_data(item):
    latest = db.session.scalar(select(Prediction).where(Prediction.record_id == item.id)
                               .order_by(Prediction.id.desc()).limit(1))
    return row_dict(item) | {"latest_prediction": prediction_data(latest) if latest else None}


@api.get("/health")
def health():
    db.session.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}


@api.get("/dashboard")
def dashboard():
    counts = dict(db.session.execute(select(Record.source_type, func.count()).where(
        Record.deleted_at.is_(None)).group_by(Record.source_type)).all())
    latest_predictions = select(Prediction).join(Record, Prediction.id == newest()).where(Record.deleted_at.is_(None))
    risky = db.session.scalar(select(func.count()).select_from(latest_predictions.where(Prediction.predicted_class == 1).subquery()))
    last = db.session.scalar(select(func.max(Prediction.predicted_at)))
    selected = active_model()
    quality = analysis("quality")
    return dict(total=sum(counts.values()), historical=counts.get("historical", 0), manual=counts.get("manual", 0),
                historical_outcomes=analysis("summary"), predicted_risky=risky,
                quality=quality["usable_rows"] / quality["raw_rows"], last_analysis=encode(last),
                model=model_data(selected) if selected else None)


@api.get("/datasets")
def datasets():
    return jsonify([row_dict(item) for item in db.session.scalars(select(Dataset))])


@api.get("/datasets/<int:dataset_id>")
def dataset_detail(dataset_id):
    return row_dict(db.get_or_404(Dataset, dataset_id))


@api.get("/datasets/<int:dataset_id>/quality")
def quality(dataset_id):
    return analysis("quality", dataset_id)


@api.get("/options")
def options():
    model = active_model()
    categories = model.details["options"] if model else {}
    routes = {}
    if model:
        frequency = func.count()
        statement = (select(Record.order_country, Record.market, Record.order_region)
                     .where(Record.source_type == "historical",
                            Record.order_country.in_(categories["order_country"]),
                            Record.market.in_(categories["market"]),
                            Record.order_region.in_(categories["order_region"]))
                     .group_by(Record.order_country, Record.market, Record.order_region)
                     .order_by(Record.order_country, frequency.desc(), Record.market, Record.order_region))
        for country, market, region in db.session.execute(statement):
            routes.setdefault(country, {"market": market, "order_region": region})
    return {"categories": categories, "country_routes": routes, "risk_bounds": list(api_risk_bounds())}


def api_risk_bounds():
    from flask import current_app
    return current_app.config["RISK_BOUNDS"]


@api.get("/records")
def records():
    query = record_query()
    source = request.args.get("source_type")
    risk = request.args.get("risk_level")
    search = request.args.get("search", "").strip()
    if source:
        if source not in ("historical", "manual"):
            abort(400, "Invalid source type.")
        query = query.where(Record.source_type == source)
    if risk:
        if risk not in ("Low", "Medium", "High", "Critical"):
            abort(400, "Invalid risk level.")
        query = query.join(Prediction, Prediction.id == newest()).where(Prediction.risk_level == risk)
    if search:
        query = query.where(Record.order_reference.icontains(search, autoescape=True))
    for key, operator in [("from", Record.order_datetime.__ge__), ("to", Record.order_datetime.__lt__)]:
        date = request.args.get(key)
        if date:
            try:
                from datetime import timedelta
                parsed = datetime.strptime(date, "%Y-%m-%d")
                query = query.where(operator(parsed + timedelta(days=int(key == "to"))))
            except (ValueError, OverflowError):
                abort(400, f"Invalid date filter: {key}.")
    return page(query.order_by(Record.id.desc()), record_data)


@api.get("/records/<int:record_id>")
def record_detail(record_id):
    return record_data(get_record(record_id))


def prediction_inputs():
    model = active_model()
    if model is None:
        abort(409, "No trained model is active.")
    values = validate(request.get_json(silent=True), model)
    try:
        return model, values, predict(values, model)
    except Exception as exc:
        from flask import current_app
        current_app.logger.error("Prediction failed (%s)", type(exc).__name__)
        abort(500, "Prediction failed. No record changes were saved.")


@api.post("/records")
def create_record():
    model, values, result = prediction_inputs()
    item = Record(**values, dataset_id=data_set().id, source_type="manual",
                  order_item_reference="manual-" + uuid4().hex)
    db.session.add(item)
    db.session.flush()
    db.session.add(Prediction(**result, record_id=item.id, model_id=model.id))
    db.session.commit()
    return record_data(item), 201


@api.put("/records/<int:record_id>")
def update_record(record_id):
    item = get_record(record_id, write=True)
    model, values, result = prediction_inputs()
    for field, value in values.items():
        setattr(item, field, value)
    db.session.add(Prediction(**result, record_id=item.id, model_id=model.id))
    db.session.commit()
    return record_data(item)


@api.delete("/records/<int:record_id>")
def delete_record(record_id):
    item = get_record(record_id, write=True)
    item.deleted_at = datetime.now(timezone.utc)
    db.session.commit()
    return {"deleted": True}


@api.patch("/records/<int:record_id>/outcome")
def save_outcome(record_id):
    item = get_record(record_id, write=True)
    body = request.get_json(silent=True)
    if not isinstance(body, dict) or set(body) != {"actual_result"} or type(body["actual_result"]) is not int or body["actual_result"] not in (0, 1):
        abort(422, "Actual result must be 0 or 1.")
    item.actual_result = body["actual_result"]
    item.outcome_recorded_at = datetime.now(timezone.utc)
    db.session.commit()
    return record_data(item)


@api.get("/analysis/geography")
def geographic_analysis():
    statement = (select(Record.order_country, func.count(), func.count().filter(Record.actual_result == 1))
                 .where(Record.source_type == "historical", Record.actual_result.is_not(None))
                 .group_by(Record.order_country))
    return jsonify([{"name": country, "total": total, "late": late}
                    for country, total, late in db.session.execute(statement)])


@api.get("/analysis/<kind>")
def analyses(kind):
    if kind not in ("summary", "distributions", "correlation", "risks", "trends"):
        abort(404)
    return jsonify(analysis(kind))


@api.get("/models")
def models():
    return jsonify([model_data(model) for model in db.session.scalars(select(MLModel).order_by(MLModel.id))])


@api.get("/models/<int:model_id>/metrics")
def metrics(model_id):
    return model_data(db.get_or_404(MLModel, model_id), detailed=True)


@api.post("/predict")
def preview():
    model, _, result = prediction_inputs()
    return {key: encode(value) for key, value in result.items()} | {"model": model_data(model), "compatible": True}


@api.get("/predictions")
def all_predictions():
    return page(select(Prediction).order_by(Prediction.id.desc()), prediction_data)


@api.get("/records/<int:record_id>/predictions")
def history(record_id):
    db.get_or_404(Record, record_id)
    return page(select(Prediction).where(Prediction.record_id == record_id).order_by(Prediction.id.desc()), prediction_data)


def swagger_paths():
    get_paths = {
        "/health": "Check PostgreSQL connectivity", "/dashboard": "Get dashboard KPIs",
        "/datasets": "List datasets", "/datasets/{dataset_id}": "Read dataset metadata",
        "/datasets/{dataset_id}/quality": "Read data quality checks", "/options": "Read training vocabulary",
        "/records": "Search and page records", "/records/{record_id}": "Read a record",
        **{f"/analysis/{kind}": f"Read historical {kind}" for kind in ("summary", "distributions", "correlation", "risks", "trends")},
        "/analysis/geography": "Read historical shipment outcomes by country",
        "/models": "List evaluated models", "/models/{model_id}/metrics": "Read model curves and performance",
        "/predictions": "Page prediction history", "/records/{record_id}/predictions": "Page record prediction history",
    }
    operations = {(path, "get"): (summary, 200, None) for path, summary in get_paths.items()}
    input_schema = {"type": "object", "properties": {
        key: {"type": "number" if key in ("quantity", "product_price", "discount_rate", "scheduled_days", "conditional_loss") else "string"}
        for key in FIELDS}, "required": FIELDS[:-2]}
    operations.update({
        ("/records", "post"): ("Create manual record and store prediction", 201, input_schema),
        ("/records/{record_id}", "put"): ("Update manual record and append prediction", 200, input_schema),
        ("/records/{record_id}", "delete"): ("Soft-delete manual record", 200, None),
        ("/records/{record_id}/outcome", "patch"): ("Record observed shipment outcome", 200, {
            "type": "object", "properties": {"actual_result": {"type": "integer", "enum": [0, 1]}}, "required": ["actual_result"]}),
        ("/predict", "post"): ("Preview a prediction", 200, input_schema),
    })
    empty_page = {"items": [], "total": 0, "page": 1, "pages": 0, "per_page": 25}
    historical = {"id": 1, "source_type": "historical", "actual_result": None, "latest_prediction": None}
    examples = {
        "/health": {"status": "ok", "database": "connected"},
        "/dashboard": {"total": 180519, "historical": 180519, "manual": 0, "predicted_risky": 0},
        "/datasets": [], "/datasets/{dataset_id}": {"id": 1, "name": "DataCo Supply Chain"},
        "/datasets/{dataset_id}/quality": {"raw_rows": 180519, "usable_rows": 180519},
        "/options": {"categories": {}, "risk_bounds": [.25, .5, .75]},
        "/records": empty_page, "/records/{record_id}": historical,
        "/records/{record_id}/outcome": {"id": 1, "source_type": "manual", "actual_result": 1},
        "/analysis/summary": {"rows": 180519, "known_outcomes": 172765, "late": 98977},
        "/analysis/distributions": {"numeric": {}, "categorical": {}},
        "/analysis/correlation": {}, "/analysis/risks": {}, "/analysis/trends": [],
        "/analysis/geography": [],
        "/models": [], "/models/{model_id}/metrics": {"name": "Gradient Boosting", "details": {}},
        "/predictions": empty_page, "/records/{record_id}/predictions": empty_page,
        "/predict": {"compatible": True, "currency": None, "expected_loss": None},
    }
    paths = {}
    for (path, method), (summary, status, schema) in operations.items():
        parameters = [{"in": "path", "name": name, "required": True, "type": "integer"}
                      for name in ("dataset_id", "record_id", "model_id") if "{" + name + "}" in path]
        if method == "get" and path in ("/records", "/predictions", "/records/{record_id}/predictions"):
            parameters.extend({"in": "query", "name": name, "type": "integer"} for name in ("page", "per_page"))
        if method == "get" and path == "/records":
            parameters.extend({"in": "query", "name": name, "type": "string"}
                              for name in ("search", "source_type", "risk_level", "from", "to"))
        if schema:
            parameters.append({"in": "body", "name": "body", "required": True, "schema": schema})
        errors = {str(code): {"description": message, "examples": {"application/json": {"error": message}}}
                  for code, message in [(400, "Invalid request"), (404, "Resource not found"), (409, "Conflict"),
                                        (422, "Incompatible input"), (500, "Server error")]}
        success = {"description": summary}
        example = examples[path]
        if method == "delete":
            example = {"deleted": True}
        elif method in ("post", "put") and path.startswith("/records"):
            example = {"id": 1, "source_type": "manual", "latest_prediction": {"compatible": True}}
        success["examples"] = {"application/json": example}
        paths.setdefault("/api" + path, {})[method] = dict(
            summary=summary, description=summary, parameters=parameters,
            produces=["application/json"], responses={str(status): success, **errors})
    return paths
