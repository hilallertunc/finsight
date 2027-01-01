import json
import logging

from kafka import KafkaConsumer, KafkaProducer

from ingestion.config import settings
from stream_processing.feature_engineering import extract_features
from stream_processing.rule_engine import apply_rules

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)
logger = logging.getLogger(__name__)

INPUT_TOPIC = "transactions.enriched"
OUTPUT_TOPIC = "alerts.output"
REVIEW_TOPIC = "alerts.review"
GROUP_ID = "scoring-service"


def score(tx: dict, scorer) -> dict:
   
    featured = extract_features(tx)
    ruled = apply_rules(featured)
    return scorer.score_transaction(ruled)


def decide(scored: dict):
    
    if scored.get("rule_triggered", False):
        return "alert"
    if scored.get("is_anomaly_predicted", False):
        return "review"
    return None


def to_alert(scored: dict, decision: str) -> dict:

    return {
        "decision": decision,
        "transaction_id": scored.get("transaction_id") or scored.get("event_id"),
        "customer_id": scored.get("customer_id"),
        "amount": scored.get("amount"),
        "timestamp": scored.get("timestamp"),
        "triggered_rules": scored.get("triggered_rules", []),
        "rule_severity": scored.get("rule_severity"),
        "anomaly_score": scored.get("anomaly_score"),
        "is_anomaly_predicted": scored.get("is_anomaly_predicted", False),
        "model_version": scored.get("model_version"),
        
        "true_label": scored.get("is_anomaly"),
    }


def run():
    
    from ml.inference.scorer import AnomalyScorer
    scorer = AnomalyScorer()

    consumer = KafkaConsumer(
        INPUT_TOPIC,
        bootstrap_servers=settings.kafka_bootstrap_servers,
        value_deserializer=lambda m: json.loads(m.decode("utf-8")),
        group_id=GROUP_ID,
        auto_offset_reset="earliest",
    )
    producer = KafkaProducer(
        bootstrap_servers=settings.kafka_bootstrap_servers,
        value_serializer=lambda v: json.dumps(v, default=str).encode("utf-8"),
    )

    logger.info("Skorlama servisi başlatıldı...")
    processed = 0
    alerts = 0
    reviews = 0

    for message in consumer:
        try:
            scored = score(message.value, scorer)
            processed += 1
            decision = decide(scored)
            if decision == "alert":
                producer.send(OUTPUT_TOPIC, value=to_alert(scored, decision))
                alerts += 1
            elif decision == "review":
                producer.send(REVIEW_TOPIC, value=to_alert(scored, decision))
                reviews += 1
            if processed % 100 == 0:
                logger.info(f"İşlenen: {processed} | Alarm: {alerts} | İnceleme: {reviews}")
        except Exception as e:
            logger.error(f"Skorlama hatası: {e}")

    producer.close()
    consumer.close()


if __name__ == "__main__":
    run()