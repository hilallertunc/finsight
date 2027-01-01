import json
from collections import Counter

from kafka import KafkaConsumer


def summarize(messages):
    
    total = Counter()
    correct = Counter()
    rules = Counter()
    for m in messages:
        decision = m.get("decision", "alert")
        total[decision] += 1
        if m.get("true_label"):
            correct[decision] += 1
        for r in m.get("triggered_rules", []):
            rules[r] += 1
    return total, correct, rules


def read_messages():
  
    consumer = KafkaConsumer(
        "alerts.output",
        "alerts.review",
        bootstrap_servers="localhost:9092",
        value_deserializer=lambda m: json.loads(m.decode("utf-8")),
        auto_offset_reset="earliest",
        group_id=None,
        consumer_timeout_ms=5000,
    )
    messages = [message.value for message in consumer]
    consumer.close()
    return messages


if __name__ == "__main__":
    total, correct, rules = summarize(read_messages())

    print("Karar türüne göre (adet / doğru / precision):")
    for decision, count in total.most_common():
        print(f"  {decision}: {count} / {correct[decision]} / %{100 * correct[decision] / count:.1f}")
    print("\nHangi kural kaç kez çalıştı:")
    for name, count in rules.most_common():
        print(f"  {name}: {count}")