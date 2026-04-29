from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc, func
from api.db.session import get_db
from api.db.models import AlertRecord
from typing import Optional
from datetime import datetime, timedelta

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("/")
def get_alerts(
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0),
    severity: Optional[str] = Query(default=None),
    customer_id: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(AlertRecord).filter(
        AlertRecord.is_anomaly_predicted == True
    )

    if severity:
        query = query.filter(AlertRecord.rule_severity == severity)

    if customer_id:
        query = query.filter(AlertRecord.customer_id == customer_id)

    total = query.count()
    alerts = query.order_by(desc(AlertRecord.created_at)).offset(offset).limit(limit).all()

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "alerts": [
            {
                "id": a.id,
                "transaction_id": a.transaction_id,
                "customer_id": a.customer_id,
                "amount": a.amount,
                "anomaly_score": a.anomaly_score,
                "rule_severity": a.rule_severity,
                "explanation": a.explanation,
                "created_at": a.created_at,
            }
            for a in alerts
        ],
    }


@router.get("/stats")
def get_alert_stats(
    hours: int = Query(default=24),
    db: Session = Depends(get_db),
):
    since = datetime.utcnow() - timedelta(hours=hours)

    total_alerts = db.query(AlertRecord).filter(
        AlertRecord.is_anomaly_predicted == True,
        AlertRecord.created_at >= since,
    ).count()

    total_transactions = db.query(AlertRecord).filter(
        AlertRecord.created_at >= since,
    ).count()

    critical = db.query(AlertRecord).filter(
        AlertRecord.rule_severity == "critical",
        AlertRecord.created_at >= since,
    ).count()

    high = db.query(AlertRecord).filter(
        AlertRecord.rule_severity == "high",
        AlertRecord.created_at >= since,
    ).count()

    avg_score = db.query(func.avg(AlertRecord.anomaly_score)).filter(
        AlertRecord.created_at >= since,
    ).scalar() or 0.0

    return {
        "period_hours": hours,
        "total_transactions": total_transactions,
        "total_alerts": total_alerts,
        "alert_rate": round(total_alerts / total_transactions, 4) if total_transactions > 0 else 0,
        "critical_alerts": critical,
        "high_alerts": high,
        "avg_anomaly_score": round(float(avg_score), 4),
    }


@router.get("/{alert_id}")
def get_alert_detail(
    alert_id: str,
    db: Session = Depends(get_db),
):
    alert = db.query(AlertRecord).filter(AlertRecord.id == alert_id).first()

    if not alert:
        raise HTTPException(status_code=404, detail="Alert bulunamadı")

    return {
        "id": alert.id,
        "transaction_id": alert.transaction_id,
        "customer_id": alert.customer_id,
        "amount": alert.amount,
        "currency": alert.currency,
        "location_country": alert.location_country,
        "is_foreign": alert.is_foreign,
        "if_score": alert.if_score,
        "lstm_score": alert.lstm_score,
        "anomaly_score": alert.anomaly_score,
        "rule_triggered": alert.rule_triggered,
        "triggered_rules": alert.triggered_rules,
        "rule_severity": alert.rule_severity,
        "explanation": alert.explanation,
        "top_factors": alert.top_factors,
        "model_version": alert.model_version,
        "created_at": alert.created_at,
    }