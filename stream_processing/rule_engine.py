from datetime import datetime
from typing import Optional


RULES = [
    {
        "name": "high_amount",
        "description": "Olağandışı yüksek tutar",
        "threshold": 50000,
        "severity": "critical",
    },
    {
        "name": "foreign_high_risk_country",
        "description": "Yüksek riskli yabancı ülke işlemi",
        "countries": ["Russia", "Nigeria", "Romania", "Ukraine", "Belarus"],
        "severity": "high",
    },
    {
        "name": "night_large_transfer",
        "description": "Gece yarısı büyük transfer",
        "amount_threshold": 10000,
        "hours": list(range(0, 5)),
        "severity": "high",
    },
    {
        "name": "suspicious_merchant",
        "description": "Bilinmeyen veya şüpheli POS",
        "merchants": ["Unknown POS", "Foreign Merchant", "Border Shop"],
        "severity": "medium",
    },
    {
        "name": "jewelry_spike",
        "description": "Kuyumcuda olağandışı harcama",
        "category": "jewelry",
        "amount_threshold": 15000,
        "severity": "medium",
    },
]


def apply_rules(tx: dict) -> dict:
    triggered_rules = []
    max_severity = None
    severity_order = {"critical": 3, "high": 2, "medium": 1, "low": 0}

    amount = float(tx.get("amount", 0))
    hour = int(tx.get("transaction_hour", 12))
    is_foreign = bool(tx.get("is_foreign", False))
    country = tx.get("location_country", "")
    merchant = tx.get("merchant_name", "")
    category = tx.get("merchant_category", "")
    tx_type = tx.get("transaction_type", "")

    for rule in RULES:
        name = rule["name"]

        if name == "high_amount":
            if amount >= rule["threshold"]:
                triggered_rules.append(name)
                _update_severity(max_severity, rule["severity"], severity_order)
                max_severity = rule["severity"]

        elif name == "foreign_high_risk_country":
            if is_foreign and country in rule["countries"]:
                triggered_rules.append(name)
                max_severity = _update_severity(
                    max_severity, rule["severity"], severity_order
                )

        elif name == "night_large_transfer":
            if (
                hour in rule["hours"]
                and amount >= rule["amount_threshold"]
                and tx_type == "transfer"
            ):
                triggered_rules.append(name)
                max_severity = _update_severity(
                    max_severity, rule["severity"], severity_order
                )

        elif name == "suspicious_merchant":
            if merchant in rule["merchants"]:
                triggered_rules.append(name)
                max_severity = _update_severity(
                    max_severity, rule["severity"], severity_order
                )

        elif name == "jewelry_spike":
            if category == rule["category"] and amount >= rule["amount_threshold"]:
                triggered_rules.append(name)
                max_severity = _update_severity(
                    max_severity, rule["severity"], severity_order
                )

    is_rule_flagged = len(triggered_rules) > 0

    return {
        **tx,
        "rule_triggered": is_rule_flagged,
        "triggered_rules": triggered_rules,
        "rule_severity": max_severity,
        "rule_checked_at": datetime.utcnow().isoformat(),
    }


def _update_severity(
    current: Optional[str],
    new: str,
    order: dict,
) -> str:
    if current is None:
        return new
    return new if order.get(new, 0) > order.get(current, 0) else current