import pytest
import numpy as np
from ml.inference.scorer import AnomalyScorer
from stream_processing.enrichment import enrich_transaction
from stream_processing.feature_engineering import extract_features
from stream_processing.rule_engine import apply_rules


def make_featured_tx(amount=1000.0, is_foreign=False, country="Turkey", customer_id="CUS-0001"):
    tx = {
        "transaction_id": "TEST-001",
        "account_id": "ACC-0001",
        "customer_id": customer_id,
        "amount": amount,
        "currency": "TRY",
        "transaction_type": "purchase",
        "merchant_name": "Migros",
        "merchant_category": "grocery",
        "location_city": "Istanbul",
        "location_country": country,
        "is_foreign": is_foreign,
        "device_type": "mobile",
        "timestamp": "2026-01-15T14:30:00",
        "is_anomaly": False,
        "anomaly_reason": None,
        "status": "completed",
    }
    enriched = enrich_transaction(tx)
    featured = extract_features(enriched)
    ruled = apply_rules(featured)
    return ruled


@pytest.fixture(scope="module")
def scorer():
    return AnomalyScorer()


def test_scorer_loads(scorer):
    assert scorer.if_model is not None
    assert scorer.lstm_model is not None
    assert scorer.scaler is not None


def test_scorer_returns_required_fields(scorer):
    tx = make_featured_tx()
    result = scorer.score_transaction(tx)
    assert "anomaly_score" in result
    assert "is_anomaly_predicted" in result
    assert "if_score" in result
    assert "lstm_score" in result
    assert "model_version" in result


def test_scorer_normal_transaction(scorer):
    tx = make_featured_tx(amount=500)
    result = scorer.score_transaction(tx)
    assert result["anomaly_score"] >= 0.0
    assert result["anomaly_score"] <= 1.0
    assert isinstance(result["is_anomaly_predicted"], bool)


def test_scorer_high_amount_flagged(scorer):
    tx = make_featured_tx(amount=100000, is_foreign=True, country="Russia")
    result = scorer.score_transaction(tx)
    assert result["if_score"] == 1.0
    assert result["is_anomaly_predicted"] == True


def test_scorer_score_range(scorer):
    for amount in [100, 1000, 10000, 100000]:
        tx = make_featured_tx(amount=amount)
        result = scorer.score_transaction(tx)
        assert 0.0 <= result["anomaly_score"] <= 1.0


def test_scorer_model_version(scorer):
    tx = make_featured_tx()
    result = scorer.score_transaction(tx)
    assert result["model_version"] == "1.0.0"