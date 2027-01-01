import random
from faker import Faker
from datetime import datetime
from mock_boa.schemas import OpenBankingEvent
from ingestion.config import settings

fake = Faker("tr_TR")

THIRD_PARTY_APPS = [
    "MoneyDashboard", "Fintastic", "BudgetBee",
    "PayFlow", "WealthPilot", "QuickPay", "OpenLedger"
]

SUSPICIOUS_APPS = [
    "UnknownApp", "ShadowPay", "DarkFlow"
]

EVENT_TYPES = [
    "account_access",
    "balance_inquiry",
    "payment_initiation",
    "data_sharing_consent",
    "transaction_history_pull",
]

CUSTOMER_POOL = [
    {
        "customer_id": f"CUS-{i:04d}",
        "account_id": f"ACC-{i:04d}"
    }
        for i in range(1, settings.num_customers + 1)
]


def _random_customer():
    return random.choice(CUSTOMER_POOL)


def generate_normal_event() -> OpenBankingEvent:
    customer = _random_customer()

    return OpenBankingEvent(
        customer_id=customer["customer_id"],
        account_id=customer["account_id"],
        event_type=random.choice(EVENT_TYPES),
        amount=round(random.uniform(10, 5000), 2) if random.random() > 0.5 else None,
        third_party_name=random.choice(THIRD_PARTY_APPS),
        timestamp=datetime.utcnow(),
        is_anomaly=False,
    )


def generate_anomaly_event() -> OpenBankingEvent:
    customer = _random_customer()
    anomaly_type = random.choice([
        "unauthorized_access",
        "midnight_large_payment",
        "suspicious_app",
        "mass_data_pull",
    ])

    base = {
        "customer_id": customer["customer_id"],
        "account_id": customer["account_id"],
        "is_anomaly": True,
    }

    if anomaly_type == "unauthorized_access":
        return OpenBankingEvent(
            **base,
            event_type="account_access",
            amount=None,
            third_party_name=random.choice(SUSPICIOUS_APPS),
            timestamp=datetime.utcnow(),
            anomaly_reason="İzinsiz hesap erişim denemesi",
        )

    elif anomaly_type == "midnight_large_payment":
        midnight = datetime.utcnow().replace(
            hour=random.randint(0, 4),
            minute=random.randint(0, 59)
        )
        return OpenBankingEvent(
            **base,
            event_type="payment_initiation",
            amount=round(random.uniform(20000, 100000), 2),
            third_party_name=random.choice(THIRD_PARTY_APPS),
            timestamp=midnight,
            anomaly_reason="Gece yarısı büyük tutarlı ödeme başlatma",
        )

    elif anomaly_type == "suspicious_app":
        return OpenBankingEvent(
            **base,
            event_type="data_sharing_consent",
            amount=None,
            third_party_name=random.choice(SUSPICIOUS_APPS),
            timestamp=datetime.utcnow(),
            anomaly_reason="Şüpheli üçüncü taraf uygulama erişimi",
        )

    else:
        return OpenBankingEvent(
            **base,
            event_type="transaction_history_pull",
            amount=None,
            third_party_name=random.choice(SUSPICIOUS_APPS),
            timestamp=datetime.utcnow(),
            anomaly_reason="Toplu müşteri verisi çekme girişimi",
        )


def generate_batch(size: int = 100, anomaly_rate: float = 0.05):
    events = []
    for _ in range(size):
        if random.random() < anomaly_rate:
            events.append(generate_anomaly_event())
        else:
            events.append(generate_normal_event())
    return events