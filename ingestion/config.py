from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    kafka_bootstrap_servers: str = "localhost:9092"
    postgres_url: str = "postgresql+psycopg2://finsight:finsight123@127.0.0.1:5432/finsight_db"
    env: str = "development"

    kafka_topics: List[str] = [
        "transactions.raw",
        "card.transactions.raw",
        "openbanking.events.raw",
        "alerts.output",
    ]

    core_banking_batch_size: int = 50
    card_batch_size: int = 50
    openbanking_batch_size: int = 20
    anomaly_rate: float = 0.05
    producer_interval_seconds: float = 2.0

    class Config:
        env_file = ".env"


settings = Settings()