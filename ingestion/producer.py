import json
import time
import logging
from kafka import KafkaProducer
from kafka.admin import KafkaAdminClient, NewTopic
from kafka.errors import TopicAlreadyExistsError

from ingestion.config import settings
from mock_boa import core_banking, boa_card, airapi

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)
logger = logging.getLogger(__name__)


def create_topics():
    admin = KafkaAdminClient(
        bootstrap_servers=settings.kafka_bootstrap_servers
    )
    topics = [
        NewTopic(name=topic, num_partitions=3, replication_factor=1)
        for topic in settings.kafka_topics
    ]
    try:
        admin.create_topics(topics)
        logger.info("Kafka topic'leri oluşturuldu.")
    except TopicAlreadyExistsError:
        logger.info("Topic'ler zaten mevcut.")
    finally:
        admin.close()


def make_producer() -> KafkaProducer:
    return KafkaProducer(
        bootstrap_servers=settings.kafka_bootstrap_servers,
        value_serializer=lambda v: json.dumps(v, default=str).encode("utf-8"),
        acks="all",
        retries=3,
    )


def send_batch(producer: KafkaProducer):
    core_transactions = core_banking.generate_batch(
        size=settings.core_banking_batch_size,
        anomaly_rate=settings.anomaly_rate,
    )
    for tx in core_transactions:
        producer.send("transactions.raw", value=tx.model_dump())

    card_transactions = boa_card.generate_batch(
        size=settings.card_batch_size,
        anomaly_rate=settings.anomaly_rate,
    )
    for tx in card_transactions:
        producer.send("card.transactions.raw", value=tx.model_dump())

    ob_events = airapi.generate_batch(
        size=settings.openbanking_batch_size,
        anomaly_rate=settings.anomaly_rate,
    )
    for ev in ob_events:
        producer.send("openbanking.events.raw", value=ev.model_dump())

    producer.flush()

    anomaly_count = (
        sum(1 for tx in core_transactions if tx.is_anomaly) +
        sum(1 for tx in card_transactions if tx.is_anomaly) +
        sum(1 for ev in ob_events if ev.is_anomaly)
    )
    total = len(core_transactions) + len(card_transactions) + len(ob_events)
    logger.info(f"Gönderildi: {total} işlem | Anomaly: {anomaly_count}")


def run():
    logger.info("FinSight Producer başlatılıyor...")
    create_topics()
    producer = make_producer()

    try:
        while True:
            send_batch(producer)
            time.sleep(settings.producer_interval_seconds)
    except KeyboardInterrupt:
        logger.info("Producer durduruldu.")
    finally:
        producer.close()


if __name__ == "__main__":
    run()