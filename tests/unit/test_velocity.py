from datetime import datetime, timedelta

import pytest

from stream_processing import velocity
from stream_processing.velocity import check_velocity

START = datetime(2026, 1, 15, 14, 0, 0)


@pytest.fixture(autouse=True)
def clean_state():
    
    velocity.recent.clear()


def test_three_transactions_are_not_suspicious():
    for i in range(3):
        result = check_velocity("CUS-0001", START + timedelta(minutes=i))
    assert result is False


def test_fourth_transaction_is_suspicious():
    for i in range(4):
        result = check_velocity("CUS-0001", START + timedelta(minutes=i))
    assert result is True


def test_spread_out_transactions_are_not_suspicious():
    
    for i in range(4):
        result = check_velocity("CUS-0001", START + timedelta(minutes=2 * i))
    assert result is False


def test_customers_do_not_mix():
    
    for i in range(2):
        a = check_velocity("CUS-0001", START + timedelta(minutes=i))
        b = check_velocity("CUS-0002", START + timedelta(minutes=i))
    assert a is False
    assert b is False


def test_missing_amount_does_not_crash():
    from stream_processing.rule_engine import apply_rules
    result = apply_rules({"customer_id": "CUS-0001", "amount": None,
                          "timestamp": START.isoformat()})
    assert result["rule_triggered"] is False


def test_events_without_money_are_not_counted():
    from stream_processing.rule_engine import apply_rules
    for i in range(5):
        result = apply_rules({"customer_id": "CUS-0001", "amount": None,
                              "timestamp": (START + timedelta(minutes=i)).isoformat()})
    assert "high_velocity" not in result["triggered_rules"]