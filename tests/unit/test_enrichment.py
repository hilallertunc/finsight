import pytest
from stream_processing.enrichment import enrich_transaction
from stream_processing.feature_engineering import extract_features
from stream_processing.rule_engine import apply_rules


def make_base_tx(**kwargs):
    base = {
        "transaction_id": "TEST-001",
        "account_id": "ACC-0001",
        "customer_id": "CUS-0001",
        "amount": 1000.0,
        "currency": "TRY",
        "transaction_type": "purchase",
        "merchant_name": "Migros",
        "merchant_category": "grocery",
        "location_city": "Istanbul",
        "location_country": "Turkey",
        "is_foreign": False,
        "device_type": "mobile",
        "timestamp": "2026-01-15T14:30:00",
        "is_anomaly": False,
        "anomaly_reason": None,
        "status": "completed",
    }
    base.update(kwargs)
    return base


def test_enrich_adds_risk_score():
    tx = make_base_tx()
    enriched = enrich_transaction(tx)
    assert "rule_based_risk_score" in enriched
    assert 0.0 <= enriched["rule_based_risk_score"] <= 1.0


def test_enrich_foreign_increases_risk():
    normal = make_base_tx(is_foreign=False)
    foreign = make_base_tx(is_foreign=True)
    enriched_normal = enrich_transaction(normal)
    enriched_foreign = enrich_transaction(foreign)
    assert enriched_foreign["rule_based_risk_score"] > enriched_normal["rule_based_risk_score"]


def test_enrich_night_transaction():
    tx = make_base_tx(timestamp="2026-01-15T02:30:00")
    enriched = enrich_transaction(tx)
    assert enriched["is_night_transaction"] == True


def test_enrich_normal_hour():
    tx = make_base_tx(timestamp="2026-01-15T14:30:00")
    enriched = enrich_transaction(tx)
    assert enriched["is_night_transaction"] == False


def test_feature_vector_length():
    tx = make_base_tx()
    enriched = enrich_transaction(tx)
    featured = extract_features(enriched)
    assert len(featured["features"]) == 14


def test_feature_values_are_numeric():
    tx = make_base_tx()
    enriched = enrich_transaction(tx)
    featured = extract_features(enriched)
    for val in featured["features"]:
        assert isinstance(val, (int, float))


def test_rule_engine_high_amount():
    tx = make_base_tx(amount=60000)
    enriched = enrich_transaction(tx)
    featured = extract_features(enriched)
    ruled = apply_rules(featured)
    assert ruled["rule_triggered"] == True
    assert "high_amount" in ruled["triggered_rules"]


def test_rule_engine_normal_amount():
    tx = make_base_tx(amount=500)
    enriched = enrich_transaction(tx)
    featured = extract_features(enriched)
    ruled = apply_rules(featured)
    assert "high_amount" not in ruled["triggered_rules"]


def test_rule_engine_foreign_risk_country():
    tx = make_base_tx(
        is_foreign=True,
        location_country="Russia"
    )
    enriched = enrich_transaction(tx)
    featured = extract_features(enriched)
    ruled = apply_rules(featured)
    assert "foreign_high_risk_country" in ruled["triggered_rules"]
    assert ruled["rule_severity"] in ["high", "critical"]