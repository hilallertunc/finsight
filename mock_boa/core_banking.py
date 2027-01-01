import random
from faker import Faker
from datetime import datetime, timedelta
from mock_boa.schemas import Transaction, TransactionType, TransactionStatus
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
    "restaurant": ["McDonald's", "Burger King", "Starbucks", "Domino's"],
    "fuel": ["Shell", "BP", "Petrol Ofisi", "Opet"],
    "clothing": ["LC Waikiki", "Zara", "H&M", "Koton"],
}

CUSTOMER_POOL = [
    {"customer_id": f"CUS-{i:04d}", "account_id": f"ACC-{i:04d}"}
        for i in range(1, settings.num_customers + 1)
]


def _random_customer():
    return random.choice(CUSTOMER_POOL)


def _random_merchant():
    category = random.choice(list(MERCHANTS.keys()))
    name = random.choice(MERCHANTS[category])
    return name, category


def generate_normal_transaction() -> Transaction:
    customer = _random_customer()
    merchant_name, merchant_category = _random_merchant()

    return Transaction(
        account_id=customer["account_id"],
        customer_id=customer["customer_id"],
        amount=round(random.uniform(10, 2000), 2),
        transaction_type=random.choice(list(TransactionType)),
        status=TransactionStatus.COMPLETED,
        merchant_name=merchant_name,
        merchant_category=merchant_category,
        location_city=random.choice(TURKISH_CITIES),
        location_country="Turkey",
        is_foreign=False,
        device_type=random.choice(["mobile", "web", "atm"]),
        ip_address=fake.ipv4(),
                timestamp=datetime.utcnow() - timedelta(seconds=random.randint(0, 86399)),
        is_anomaly=False,
    )


def generate_anomaly_transaction() -> Transaction:
    customer = _random_customer()
    anomaly_type = random.choice([
        "high_amount",
        "foreign_country",
        "midnight_transfer",
    ])

    base = {
        "account_id": customer["account_id"],
        "customer_id": customer["customer_id"],
        "transaction_type": TransactionType.TRANSFER,
        "status": TransactionStatus.COMPLETED,
        "device_type": "web",
        "ip_address": fake.ipv4(),
        "is_anomaly": True,
    }

    if anomaly_type == "high_amount":
        return Transaction(
            **base,
            amount=round(random.uniform(50000, 200000), 2),
            location_city="Istanbul",
            location_country="Turkey",
            is_foreign=False,
            timestamp=datetime.utcnow(),
            anomaly_reason="Olağandışı yüksek tutar",
        )

    elif anomaly_type == "foreign_country":
        return Transaction(
            **base,
            amount=round(random.uniform(1000, 10000), 2),
            location_city="Unknown",
            location_country=random.choice(FOREIGN_COUNTRIES),
            is_foreign=True,
            timestamp=datetime.utcnow(),
            anomaly_reason="Yüksek riskli yabancı ülke işlemi",
        )

    elif anomaly_type == "midnight_transfer":
        midnight = datetime.utcnow().replace(
            hour=random.randint(0, 4),
            minute=random.randint(0, 59)
        )
        return Transaction(
            **base,
            amount=round(random.uniform(5000, 30000), 2),
            location_city=random.choice(TURKISH_CITIES),
            location_country="Turkey",
            is_foreign=False,
            timestamp=midnight,
            anomaly_reason="Gece yarısı yüksek tutarlı transfer",
        )

    else:
        return Transaction(
            **base,
            amount=round(random.uniform(500, 5000), 2),
            location_city=random.choice(TURKISH_CITIES),
            location_country="Turkey",
            is_foreign=False,
            timestamp=datetime.utcnow(),
            anomaly_reason="Kısa sürede ardışık işlem",
        )

def generate_rapid_burst():
    
    customer = _random_customer()
    count = random.randint(5, 8)
    start = datetime.utcnow() - timedelta(minutes=5)

    burst = []
    for _ in range(count):
        
        seconds = random.randint(0, 299)
        burst.append(Transaction(
            account_id=customer["account_id"],
            customer_id=customer["customer_id"],
            amount=round(random.uniform(500, 5000), 2),
            transaction_type=TransactionType.TRANSFER,
            status=TransactionStatus.COMPLETED,
            device_type="web",
            ip_address=fake.ipv4(),
            location_city=random.choice(TURKISH_CITIES),
            location_country="Turkey",
            timestamp=start + timedelta(seconds=seconds),
            is_anomaly=True,
            anomaly_reason="Kısa sürede ardışık işlem",
        ))

    # işlemleri zamana göre sırala
    return sorted(burst, key=lambda tx: tx.timestamp)
def generate_batch(size: int = 100, anomaly_rate: float = 0.05):
    transactions = []
    for _ in range(size):
        if random.random() < anomaly_rate:
            transactions.append(generate_anomaly_transaction())
        else:
            transactions.append(generate_normal_transaction())
    return transactions