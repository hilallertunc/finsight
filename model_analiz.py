import random

from faker import Faker

# aynı veri her seferinde üretilsin
random.seed(42)
Faker.seed(42)

from mock_boa import airapi, boa_card, core_banking
from ml.inference.scorer import AnomalyScorer
from stream_processing.enrichment import enrich_transaction
from stream_processing.feature_engineering import extract_features

scorer = AnomalyScorer()
sources = {"core_banking": core_banking, "boa_card": boa_card, "airapi": airapi}

for name, module in sources.items():
    # sadece NORMAL olaylar üret: model "şüpheli" derse bu kesin yanlış alarm
    events = module.generate_batch(size=2000, anomaly_rate=0)
    flagged = 0
    for event in events:
        tx = event.model_dump()
        tx["timestamp"] = tx["timestamp"].isoformat()
        scored = scorer.score_transaction(extract_features(enrich_transaction(tx)))
        if scored["if_score"] == 1.0:
            flagged += 1
    print(f"{name:13} | normal olay: {len(events)} | model 'şüpheli' dedi: {flagged} (%{100 * flagged / len(events):.1f})")