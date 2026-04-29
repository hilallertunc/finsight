from mock_boa import core_banking
from stream_processing.enrichment import enrich_transaction
from stream_processing.feature_engineering import extract_features
from stream_processing.rule_engine import apply_rules

# 1. Anomaly işlem üret
tx = core_banking.generate_anomaly_transaction()
print("--- HAM ISLEM ---")
print(f"Tutar: {tx.amount}")
print(f"Anomaly nedeni: {tx.anomaly_reason}")
print(f"Yabanci ulke: {tx.is_foreign}")

# 2. Enrichment — bağlam ekle
enriched = enrich_transaction(tx.model_dump())
print("\n--- ZENGINLESTIRILMIS ---")
print(f"Risk skoru: {enriched['rule_based_risk_score']}")
print(f"Gece islemi: {enriched['is_night_transaction']}")
print(f"Tutar/Ortalama orani: {enriched['amount_to_avg_ratio']}")

# 3. Feature Engineering — sayıya çevir
featured = extract_features(enriched)
print("\n--- FEATURE VEKTORU ---")
for name, val in zip(featured["feature_names"], featured["features"]):
    print(f"  {name}: {round(val, 4)}")

# 4. Rule Engine — kural kontrolü
ruled = apply_rules(featured)
print("\n--- KURAL MOTORU ---")
print(f"Kural tetiklendi: {ruled['rule_triggered']}")
print(f"Tetiklenen kurallar: {ruled['triggered_rules']}")
print(f"Seviye: {ruled['rule_severity']}")