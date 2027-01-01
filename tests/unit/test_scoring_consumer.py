from stream_processing.scoring_consumer import is_alert, score, to_alert


class FakeScorer:
    # gerçek model yerine: her işleme sabit bir skor verir
    def __init__(self, predicted):
        self.predicted = predicted

    def score_transaction(self, tx):
        return {**tx, "anomaly_score": 0.9 if self.predicted else 0.1,
                "is_anomaly_predicted": self.predicted, "model_version": "test"}


def make_enriched_tx(amount=100.0):
    return {
        "transaction_id": "TX-1",
        "customer_id": "CUS-0001",
        "amount": amount,
        "timestamp": "2026-01-15 14:30:00",
        "transaction_type": "purchase",
        "transaction_hour": 14,
    }


def test_normal_transaction_is_not_alert():
    scored = score(make_enriched_tx(), FakeScorer(predicted=False))
    assert is_alert(scored) is False


def test_rule_alone_creates_alert():
    scored = score(make_enriched_tx(amount=75000), FakeScorer(predicted=False))
    assert is_alert(scored) is True
    assert "high_amount" in scored["triggered_rules"]


def test_model_alone_creates_alert():
    scored = score(make_enriched_tx(), FakeScorer(predicted=True))
    assert is_alert(scored) is True


def test_alert_has_no_feature_list():
    scored = score(make_enriched_tx(amount=75000), FakeScorer(predicted=False))
    alert = to_alert(scored)
    assert alert["transaction_id"] == "TX-1"
    assert "features" not in alert