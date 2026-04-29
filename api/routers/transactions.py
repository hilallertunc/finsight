from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from api.db.session import get_db
from api.db.models import AlertRecord, TransactionLog
from stream_processing.enrichment import enrich_transaction
from stream_processing.feature_engineering import extract_features
from stream_processing.rule_engine import apply_rules
from ml.inference.scorer import AnomalyScorer
from ml.inference.explainer import AnomalyExplainer
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/transactions", tags=["transactions"])

scorer = AnomalyScorer()
explainer = AnomalyExplainer()


class TransactionRequest(BaseModel):
    transaction_id: Optional[str] = None
    account_id: str
    customer_id: str
    amount: float
    currency: str = "TRY"
    transaction_type: str = "purchase"
    merchant_name: Optional[str] = None
    merchant_category: Optional[str] = None
    location_city: str = "Istanbul"
    location_country: str = "Turkey"
    is_foreign: bool = False
    device_type: Optional[str] = "web"
    timestamp: Optional[str] = None


@router.post("/analyze")
def analyze_transaction(
    request: TransactionRequest,
    db: Session = Depends(get_db),
):
    tx_dict = request.model_dump()
    if not tx_dict.get("timestamp"):
        tx_dict["timestamp"] = datetime.utcnow().isoformat()
    if not tx_dict.get("transaction_id"):
        import uuid
        tx_dict["transaction_id"] = str(uuid.uuid4())

    enriched = enrich_transaction(tx_dict)
    featured = extract_features(enriched)
    ruled = apply_rules(featured)
    scored = scorer.score_transaction(ruled)

    explanation_data = {}
    if scored["is_anomaly_predicted"]:
        explanation_data = explainer.explain(scored)

    log = TransactionLog(
        transaction_id=tx_dict["transaction_id"],
        customer_id=tx_dict["customer_id"],
        amount=tx_dict["amount"],
        anomaly_score=scored["anomaly_score"],
        is_anomaly_predicted=scored["is_anomaly_predicted"],
        raw_features=featured["features"],
    )
    db.add(log)

    if scored["is_anomaly_predicted"]:
        alert = AlertRecord(
            transaction_id=tx_dict["transaction_id"],
            customer_id=tx_dict["customer_id"],
            account_id=tx_dict["account_id"],
            amount=tx_dict["amount"],
            currency=tx_dict["currency"],
            location_country=tx_dict["location_country"],
            location_city=tx_dict["location_city"],
            is_foreign=tx_dict["is_foreign"],
            transaction_type=tx_dict["transaction_type"],
            merchant_name=tx_dict.get("merchant_name"),
            if_score=scored["if_score"],
            lstm_score=scored["lstm_score"],
            anomaly_score=scored["anomaly_score"],
            is_anomaly_predicted=True,
            rule_triggered=scored.get("rule_triggered", False),
            triggered_rules=scored.get("triggered_rules", []),
            rule_severity=scored.get("rule_severity"),
            explanation=explanation_data.get("explanation"),
            shap_values=explanation_data.get("shap_values"),
            top_factors=explanation_data.get("top_factors"),
            model_version=scored["model_version"],
        )
        db.add(alert)

    db.commit()

    return {
        "transaction_id": tx_dict["transaction_id"],
        "customer_id": tx_dict["customer_id"],
        "amount": tx_dict["amount"],
        "anomaly_score": scored["anomaly_score"],
        "is_anomaly": scored["is_anomaly_predicted"],
        "if_score": scored["if_score"],
        "lstm_score": scored["lstm_score"],
        "rule_triggered": scored.get("rule_triggered", False),
        "triggered_rules": scored.get("triggered_rules", []),
        "rule_severity": scored.get("rule_severity"),
        "explanation": explanation_data.get("explanation"),
        "top_factors": explanation_data.get("top_factors"),
        "model_version": scored["model_version"],
    }


@router.get("/history/{customer_id}")
def get_customer_history(
    customer_id: str,
    limit: int = 20,
    db: Session = Depends(get_db),
):
    logs = db.query(TransactionLog).filter(
        TransactionLog.customer_id == customer_id
    ).order_by(
        TransactionLog.created_at.desc()
    ).limit(limit).all()

    if not logs:
        raise HTTPException(status_code=404, detail="Müşteri bulunamadı")

    return {
        "customer_id": customer_id,
        "total": len(logs),
        "transactions": [
            {
                "transaction_id": l.transaction_id,
                "amount": l.amount,
                "anomaly_score": l.anomaly_score,
                "is_anomaly": l.is_anomaly_predicted,
                "created_at": l.created_at,
            }
            for l in logs
        ],
    }