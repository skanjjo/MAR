from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import CheckConstraint, UniqueConstraint, func

db = SQLAlchemy()


class Dataset(db.Model):
    __tablename__ = "datasets"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(160), nullable=False, unique=True)
    source = db.Column(db.Text, nullable=False)
    description = db.Column(db.Text, nullable=False)
    record_count = db.Column(db.Integer, nullable=False)
    feature_count = db.Column(db.Integer, nullable=False)
    imported_at = db.Column(db.DateTime(timezone=True), server_default=func.now(), nullable=False)


class Record(db.Model):
    __tablename__ = "records"
    __table_args__ = (
        UniqueConstraint("dataset_id", "order_item_reference", name="uq_record_item"),
        CheckConstraint("source_type in ('historical','manual')", name="ck_record_source"),
        CheckConstraint("quantity > 0 and product_price >= 0 and discount_rate between 0 and 1 and scheduled_days >= 0", name="ck_record_inputs"),
        CheckConstraint("actual_result is not null and actual_result in (0,1) and outcome_recorded_at is not null or actual_result is null and outcome_recorded_at is null", name="ck_record_outcome"),
        CheckConstraint("conditional_loss is null and currency is null or conditional_loss is not null and conditional_loss >= 0 and currency is not null", name="ck_record_loss"),
    )
    id = db.Column(db.Integer, primary_key=True)
    dataset_id = db.Column(db.ForeignKey("datasets.id"), nullable=False, index=True)
    source_type = db.Column(db.String(12), nullable=False, index=True)
    order_reference = db.Column(db.String(96), nullable=False, index=True)
    order_item_reference = db.Column(db.String(96), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    product_price = db.Column(db.Numeric(16, 5), nullable=False)
    discount_rate = db.Column(db.Numeric(8, 6), nullable=False)
    order_datetime = db.Column(db.DateTime, nullable=False, index=True)
    scheduled_days = db.Column(db.Integer, nullable=False)
    shipping_mode = db.Column(db.String(120), nullable=False)
    category_name = db.Column(db.String(120), nullable=False)
    department_name = db.Column(db.String(120), nullable=False)
    market = db.Column(db.String(120), nullable=False)
    order_country = db.Column(db.String(120), nullable=False)
    order_region = db.Column(db.String(120), nullable=False)
    customer_segment = db.Column(db.String(120), nullable=False)
    payment_type = db.Column(db.String(120), nullable=False)
    actual_result = db.Column(db.SmallInteger)
    outcome_recorded_at = db.Column(db.DateTime(timezone=True))
    conditional_loss = db.Column(db.Numeric(16, 2))
    currency = db.Column(db.String(3))
    created_at = db.Column(db.DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    deleted_at = db.Column(db.DateTime(timezone=True))


class MLModel(db.Model):
    __tablename__ = "ml_models"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    algorithm = db.Column(db.String(100), nullable=False)
    version = db.Column(db.String(100), nullable=False)
    accuracy = db.Column(db.Float, nullable=False)
    precision = db.Column(db.Float, nullable=False)
    recall = db.Column(db.Float, nullable=False)
    f1_score = db.Column(db.Float, nullable=False)
    roc_auc = db.Column(db.Float, nullable=False)
    brier_score = db.Column(db.Float, nullable=False)
    threshold = db.Column(db.Float, nullable=False)
    model_path = db.Column(db.Text)
    trained_at = db.Column(db.DateTime(timezone=True), nullable=False)
    status = db.Column(db.String(12), nullable=False)
    details = db.Column("metadata", db.JSON, nullable=False)
    __table_args__ = (
        UniqueConstraint("algorithm", "version", name="uq_model_version"),
        CheckConstraint("status in ('active','evaluated') and threshold between 0 and 1", name="ck_model_state"),
    )


class Prediction(db.Model):
    __tablename__ = "predictions"
    id = db.Column(db.Integer, primary_key=True)
    record_id = db.Column(db.ForeignKey("records.id"), nullable=False, index=True)
    model_id = db.Column(db.ForeignKey("ml_models.id"), nullable=False, index=True)
    probability = db.Column(db.Float, nullable=False)
    predicted_class = db.Column(db.SmallInteger, nullable=False)
    risk_level = db.Column(db.String(12), nullable=False, index=True)
    conditional_loss = db.Column(db.Numeric(16, 2))
    expected_loss = db.Column(db.Numeric(16, 2))
    currency = db.Column(db.String(3))
    input_snapshot = db.Column(db.JSON, nullable=False)
    predicted_at = db.Column(db.DateTime(timezone=True), server_default=func.now(), nullable=False)
    __table_args__ = (
        CheckConstraint("probability between 0 and 1 and predicted_class in (0,1)", name="ck_prediction_probability"),
        CheckConstraint("risk_level in ('Low','Medium','High','Critical')", name="ck_prediction_risk"),
    )


class AnalysisResult(db.Model):
    __tablename__ = "analysis_results"
    id = db.Column(db.Integer, primary_key=True)
    dataset_id = db.Column(db.ForeignKey("datasets.id"), nullable=False, index=True)
    analysis_type = db.Column(db.String(40), nullable=False)
    result = db.Column(db.JSON, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), server_default=func.now(), nullable=False)
    __table_args__ = (UniqueConstraint("dataset_id", "analysis_type", name="uq_dataset_analysis"),)
