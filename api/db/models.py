from sqlalchemy import Column, String, Float, Boolean, DateTime, JSON, Text
from sqlalchemy.orm import declarative_base
from datetime import datetime
import uuid

Base = declarative_base()


class AlertRecord(Base):
    __tablename__ = "alerts"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    transaction_id = Column(String, nullable=False)
    customer_id = Column(String, nullable=False)
    account_id = Column(String, nullable=False)
    amount = Column(Float, nullable=False)
    currency = Column(String, default="TRY")
    location_country = Column(String)
    location_city = Column(String)
    is_foreign = Column(Boolean, default=False)
    transaction_type = Column(String)
    merchant_name = Column(String)

    if_score = Column(Float, default=0.0)
    lstm_score = Column(Float, default=0.0)
    anomaly_score = Column(Float, default=0.0)
    is_anomaly_predicted = Column(Boolean, default=False)
    rule_triggered = Column(Boolean, default=False)
    triggered_rules = Column(JSON, default=list)
    rule_severity = Column(String, nullable=True)

    explanation = Column(Text, nullable=True)
    shap_values = Column(JSON, nullable=True)
    top_factors = Column(JSON, nullable=True)

    model_version = Column(String, default="1.0.0")
    created_at = Column(DateTime, default=datetime.utcnow)


class TransactionLog(Base):
    __tablename__ = "transaction_logs"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    transaction_id = Column(String, nullable=False)
    customer_id = Column(String, nullable=False)
    amount = Column(Float, nullable=False)
    anomaly_score = Column(Float, default=0.0)
    is_anomaly_predicted = Column(Boolean, default=False)
    raw_features = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)