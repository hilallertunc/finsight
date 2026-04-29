from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from api.db.session import get_db
from api.db.models import AlertRecord

router = APIRouter(prefix="/explain", tags=["explain"])


@router.get("/{alert_id}")
def explain_alert(
    alert_id: str,
    db: Session = Depends(get_db),
):
    alert = db.query(AlertRecord).filter(AlertRecord.id == alert_id).first()

    if not alert:
        raise HTTPException(status_code=404, detail="Alert bulunamadı")

    if not alert.explanation:
        raise HTTPException(status_code=404, detail="Bu alert için açıklama bulunamadı")

    return {
        "alert_id": alert_id,
        "transaction_id": alert.transaction_id,
        "customer_id": alert.customer_id,
        "amount": alert.amount,
        "anomaly_score": alert.anomaly_score,
        "explanation": alert.explanation,
        "top_factors": alert.top_factors,
        "shap_values": alert.shap_values,
        "rule_triggered": alert.rule_triggered,
        "triggered_rules": alert.triggered_rules,
        "rule_severity": alert.rule_severity,
        "model_version": alert.model_version,
        "created_at": alert.created_at,
    }


@router.get("/customer/{customer_id}")
def explain_customer_alerts(
    customer_id: str,
    limit: int = 10,
    db: Session = Depends(get_db),
):
    alerts = db.query(AlertRecord).filter(
        AlertRecord.customer_id == customer_id,
        AlertRecord.is_anomaly_predicted == True,
    ).order_by(
        AlertRecord.created_at.desc()
    ).limit(limit).all()

    if not alerts:
        raise HTTPException(
            status_code=404,
            detail="Bu müşteri için anomaly bulunamadı"
        )

    return {
        "customer_id": customer_id,
        "total_anomalies": len(alerts),
        "alerts": [
            {
                "alert_id": a.id,
                "amount": a.amount,
                "anomaly_score": a.anomaly_score,
                "explanation": a.explanation,
                "top_factors": a.top_factors,
                "rule_severity": a.rule_severity,
                "created_at": a.created_at,
            }
            for a in alerts
        ],
    }