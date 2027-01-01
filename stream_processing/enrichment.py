import json
import random
from datetime import datetime
from kafka import KafkaConsumer, KafkaProducer
from ingestion.config import settings
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)
logger = logging.getLogger(__name__)

CUSTOMER_PROFILES = {
    f"CUS-{i:04d}": {
        "customer_id": f"CUS-{i:04d}",
        "age": random.randint(18, 75),
        "city": random.choice(["Istanbul", "Ankara", "Izmir", "Bursa", "Antalya"]),
        "avg_monthly_spend": round(random.uniform(500, 15000), 2),
        "account_age_months": random.randint(1, 240),
        "risk_tier": random.choice(["low", "medium", "high"]),
    }
    for i in range(1, settings.num_customers + 1)
}


def enrich_transaction(tx: dict) -> dict:
    customer_id = tx.get("customer_id", "")
    profile = CUSTOMER_PROFILES.get(customer_id, {})

    timestamp_str = tx.get("timestamp", "")
    try:
        ts = datetime.fromisoformat(timestamp_str)
        hour = ts.hour
        is_night = hour < 6 or hour >= 23
        day_of_week = ts.weekday()
        is_weekend = day_of_week >= 5
    except Exception:
        hour = 12
        is_night = False
        is_weekend = False

    amount = float(tx.get("amount") or 0)
    avg_spend = profile.get("avg_monthly_spend", 5000)
    amount_ratio = round(amount / avg_spend, 4) if avg_spend > 0 else 0

    risk_score = 0.0
    if tx.get("is_foreign"):
        risk_score += 0.3
    if is_night:
        risk_score += 0.2
    if amount_ratio > 5:
        risk_score += 0.3
    if profile.get("risk_tier") == "high":
        risk_score += 0.2

    enriched = {
        **tx,
        "customer_age": profile.get("age"),
        "customer_city": profile.get("city"),
        "customer_avg_spend": avg_spend,
        "account_age_months": profile.get("account_age_months"),
        "customer_risk_tier": profile.get("risk_tier"),
        "transaction_hour": hour,
        "is_night_transaction": is_night,
        "is_weekend": is_weekend,
        "amount_to_avg_ratio": amount_ratio,
        "rule_based_risk_score": round(min(risk_score, 1.0), 4),
        "enriched_at": datetime.utcnow().isoformat(),
    }
    return enriched


def run():
    consumer = KafkaConsumer(
        "transactions.raw",
        "card.transactions.raw",
        "openbanking.events.raw",
        bootstrap_servers=settings.kafka_bootstrap_servers,
        value_deserializer=lambda m: json.loads(m.decode("utf-8")),
        group_id="enrichment-service",
        auto_offset_reset="latest",
    )

    producer = KafkaProducer(
        bootstrap_servers=settings.kafka_bootstrap_servers,
        value_serializer=lambda v: json.dumps(v, default=str).encode("utf-8"),
    )

    logger.info("Enrichment servisi başlatıldı...")

    for message in consumer:
        try:
            tx = message.value
            enriched = enrich_transaction(tx)
            producer.send("transactions.enriched", value=enriched)
        except Exception as e:
            logger.error(f"Enrichment hatası: {e}")

    producer.close()
    consumer.close()


if __name__ == "__main__":
    run()