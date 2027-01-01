import json
from collections import Counter

from kafka import KafkaConsumer


def summarize(alerts):
    # alarmların nedenini say: kural mı, model mi, ikisi mi?
    reasons = Counter()
    rules = Counter()
    for a in alerts:
        rule = bool(a.get("triggered_rules"))
        model = bool(a.get("is_anomaly_predicted"))
        if rule and model:
            reasons["kural + model"] += 1
        elif rule:
            reasons["sadece kural"] += 1
        elif model:
            reasons["sadece model"] += 1
        for r in a.get("triggered_rules", []):
            rules[r] += 1
    return reasons, rules


def read_alerts():
    # alerts.output topic'ini baştan sona oku, 5 sn yeni mesaj gelmezse dur
    consumer = KafkaConsumer(
        "alerts.output",
        bootstrap_servers="localhost:9092",
        value_deserializer=lambda m: json.loads(m.decode("utf-8")),
        auto_offset_reset="earliest",
        group_id=None,
        consumer_timeout_ms=5000,
    )
    alerts = [message.value for message in consumer]
    consumer.close()
    return alerts


if __name__ == "__main__":
    alerts = read_alerts()
    reasons, rules = summarize(alerts)

    print("Toplam alarm:", len(alerts))
    print("\nAlarmın kaynağı:")
    for name, count in reasons.most_common():
        print(f"  {name}: {count} (%{100 * count / len(alerts):.1f})")
    print("\nHangi kural kaç kez çalıştı:")
    for name, count in rules.most_common():
        print(f"  {name}: {count}")