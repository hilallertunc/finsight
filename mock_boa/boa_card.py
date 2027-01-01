import random
from faker import Faker
from datetime import datetime
from mock_boa.schemas import CardTransaction
from ingestion.config import settings

fake = Faker("tr_TR")

TURKISH_CITIES = [
    "Istanbul", "Ankara", "Izmir", "Bursa", "Antalya",
    "Adana", "Konya", "Gaziantep", "Mersin", "Kayseri"
]

FOREIGN_COUNTRIES = [
    "Russia", "Nigeria", "Romania", "Ukraine", "Belarus"
]

MERCHANTS = {
    "grocery": ["Migros", "CarrefourSA", "BIM", "A101", "Şok"],
    "electronics": ["MediaMarkt", "Teknosa", "Vatan Bilgisayar"],
    "restaurant": ["McDonald's", "Burger King", "Starbucks"],
    "fuel": ["Shell", "BP", "Petrol Ofisi", "Opet"],
    "clothing": ["LC Waikiki", "Zara", "H&M", "Koton"],
    "jewelry": ["Atasay", "Altınyıldız", "Mavi"],
}

CARD_POOL = [
    {
        "card_id": f"CRD-{i:04d}",
        "account_id": f"ACC-{i:04d}",
        "customer_id": f"CUS-{i:04d}"
    }
        for i in range(1, settings.num_customers + 1)
]


def _random_card():
    return random.choice(CARD_POOL)


def _random_merchant():
    category = random.choice(list(MERCHANTS.keys()))
    name = random.choice(MERCHANTS[category])
    return name, category


def generate_normal_card_transaction() -> CardTransaction:
    card = _random_card()
    merchant_name, merchant_category = _random_merchant()

    return CardTransaction(
        card_id=card["card_id"],
        account_id=card["account_id"],
        customer_id=card["customer_id"],
        amount=round(random.uniform(10, 3000), 2),
        merchant_name=merchant_name,
        merchant_category=merchant_category,
        location_city=random.choice(TURKISH_CITIES),
        location_country="Turkey",
        is_foreign=False,
        is_contactless=random.choice([True, False]),
        timestamp=datetime.utcnow(),
        is_anomaly=False,
    )


def generate_anomaly_card_transaction() -> CardTransaction:
    card = _random_card()
    anomaly_type = random.choice([
        "card_cloning",
        "foreign_high_amount",
        "jewelry_spike",
        "multiple_countries",
    ])

    base = {
        "card_id": card["card_id"],
        "account_id": card["account_id"],
        "customer_id": card["customer_id"],
        "is_anomaly": True,
    }

    if anomaly_type == "card_cloning":
        return CardTransaction(
            **base,
            amount=round(random.uniform(100, 500), 2),
            merchant_name="Unknown POS",
            merchant_category="unknown",
            location_city="Unknown",
            location_country=random.choice(FOREIGN_COUNTRIES),
            is_foreign=True,
            is_contactless=False,
            timestamp=datetime.utcnow(),
            anomaly_reason="Kart kopyalama şüphesi — bilinmeyen POS",
        )

    elif anomaly_type == "foreign_high_amount":
        return CardTransaction(
            **base,
            amount=round(random.uniform(10000, 50000), 2),
            merchant_name="Foreign Merchant",
            merchant_category="electronics",
            location_city="Unknown",
            location_country=random.choice(FOREIGN_COUNTRIES),
            is_foreign=True,
            is_contactless=False,
            timestamp=datetime.utcnow(),
            anomaly_reason="Yurt dışı yüksek tutarlı kart işlemi",
        )

    elif anomaly_type == "jewelry_spike":
        return CardTransaction(
            **base,
            amount=round(random.uniform(20000, 80000), 2),
            merchant_name=random.choice(["Atasay", "Altınyıldız"]),
            merchant_category="jewelry",
            location_city=random.choice(TURKISH_CITIES),
            location_country="Turkey",
            is_foreign=False,
            is_contactless=False,
            timestamp=datetime.utcnow(),
            anomaly_reason="Kuyumcuda olağandışı yüksek harcama",
        )

    else:
        return CardTransaction(
            **base,
            amount=round(random.uniform(500, 3000), 2),
            merchant_name="Border Shop",
            merchant_category="grocery",
            location_city="Unknown",
            location_country=random.choice(FOREIGN_COUNTRIES),
            is_foreign=True,
            is_contactless=True,
            timestamp=datetime.utcnow(),
            anomaly_reason="Kısa sürede birden fazla ülkede işlem",
        )


def generate_batch(size: int = 100, anomaly_rate: float = 0.05):
    transactions = []
    for _ in range(size):
        if random.random() < anomaly_rate:
            transactions.append(generate_anomaly_card_transaction())
        else:
            transactions.append(generate_normal_card_transaction())
    return transactions