from mock_boa import core_banking
from stream_processing.enrichment import enrich_transaction
from stream_processing.feature_engineering import extract_features
from stream_processing.rule_engine import apply_rules
from ml.inference.scorer import AnomalyScorer
from ml.inference.explainer import AnomalyExplainer

# Scorer ve Explainer yükle
scorer = AnomalyScorer()
explainer = AnomalyExplainer()

print("=" * 50)
print("NORMAL İŞLEM TESTİ")
print("=" * 50)

normal_tx = core_banking.generate_normal_transaction()
enriched = enrich_transaction(normal_tx.model_dump())
featured = extract_features(enriched)
ruled = apply_rules(featured)

# Sequence doldurmak için 10 işlem gönder
for _ in range(10):
    dummy = core_banking.generate_normal_transaction()
    e = enrich_transaction(dummy.model_dump())
    f = extract_features(e)
    f["customer_id"] = featured["customer_id"]
    scorer.score_transaction(f)

result = scorer.score_transaction(ruled)
print(f"Tutar        : {normal_tx.amount}")
print(f"IF skoru     : {result['if_score']}")
print(f"LSTM skoru   : {result['lstm_score']}")
print(f"Final skor   : {result['anomaly_score']}")
print(f"Anomaly mi?  : {result['is_anomaly_predicted']}")

print()
print("=" * 50)
print("ANOMALY İŞLEM TESTİ")
print("=" * 50)

anomaly_tx = core_banking.generate_anomaly_transaction()
enriched2 = enrich_transaction(anomaly_tx.model_dump())
featured2 = extract_features(enriched2)
ruled2 = apply_rules(featured2)
result2 = scorer.score_transaction(ruled2)

print(f"Tutar        : {anomaly_tx.amount}")
print(f"Neden        : {anomaly_tx.anomaly_reason}")
print(f"IF skoru     : {result2['if_score']}")
print(f"LSTM skoru   : {result2['lstm_score']}")
print(f"Final skor   : {result2['anomaly_score']}")
print(f"Anomaly mi?  : {result2['is_anomaly_predicted']}")

if result2["is_anomaly_predicted"]:
    print()
    print("=" * 50)
    print("SHAP AÇIKLAMASI")
    print("=" * 50)
    explained = explainer.explain(result2)
    print(f"Açıklama: {explained['explanation']}")
    print("\nEn etkili 3 faktör:")
    for f in explained["top_factors"]:
        print(f"  {f['label']}: {f['shap_value']} ({f['direction']})")