import numpy as np
from datetime import datetime


MERCHANT_CATEGORY_MAP = {
    "grocery": 0,
    "electronics": 1,
    "restaurant": 2,
    "fuel": 3,
    "clothing": 4,
    "jewelry": 5,
    "unknown": 6,
}

DEVICE_TYPE_MAP = {
    "mobile": 0,
    "web": 1,
    "atm": 2,
}

RISK_TIER_MAP = {
    "low": 0,
    "medium": 1,
    "high": 2,
}

TRANSACTION_TYPE_MAP = {
    "purchase": 0,
    "withdrawal": 1,
    "transfer": 2,
    "refund": 3,
    "bill_payment": 4,
}


def extract_features(tx: dict) -> dict:
    amount = float(tx.get("amount") or 0)
    amount_log = float(np.log1p(amount))
    amount_ratio = float(tx.get("amount_to_avg_ratio", 0))

    is_foreign = int(tx.get("is_foreign", False))
    is_night = int(tx.get("is_night_transaction", False))
    is_weekend = int(tx.get("is_weekend", False))

    hour = int(tx.get("transaction_hour", 12))
    hour_sin = float(np.sin(2 * np.pi * hour / 24))
    hour_cos = float(np.cos(2 * np.pi * hour / 24))

    merchant_cat = MERCHANT_CATEGORY_MAP.get(
        tx.get("merchant_category", "unknown"), 6
    )
    device_type = DEVICE_TYPE_MAP.get(
        tx.get("device_type", "web"), 1
    )
    risk_tier = RISK_TIER_MAP.get(
        tx.get("customer_risk_tier", "low"), 0
    )
    tx_type = TRANSACTION_TYPE_MAP.get(
        tx.get("transaction_type", "purchase"), 0
    )

    account_age = float(tx.get("account_age_months", 12))
    account_age_norm = float(np.log1p(account_age))

    customer_age = float(tx.get("customer_age", 35))
    customer_age_norm = (customer_age - 18) / (75 - 18)

    rule_risk = float(tx.get("rule_based_risk_score", 0.0))

    feature_vector = [
        amount_log,
        amount_ratio,
        is_foreign,
        is_night,
        is_weekend,
        hour_sin,
        hour_cos,
        merchant_cat / 6.0,
        device_type / 2.0,
        risk_tier / 2.0,
        tx_type / 4.0,
        account_age_norm,
        customer_age_norm,
        rule_risk,
    ]

    return {
        **tx,
        "features": feature_vector,
        "feature_names": [
            "amount_log",
            "amount_ratio",
            "is_foreign",
            "is_night",
            "is_weekend",
            "hour_sin",
            "hour_cos",
            "merchant_cat_norm",
            "device_type_norm",
            "risk_tier_norm",
            "tx_type_norm",
            "account_age_norm",
            "customer_age_norm",
            "rule_risk_score",
        ],
        "features_extracted_at": datetime.utcnow().isoformat(),
    }