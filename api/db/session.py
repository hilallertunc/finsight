from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from api.db.models import Base
from ingestion.config import settings
import logging

logger = logging.getLogger(__name__)

engine = create_engine(
    settings.postgres_url,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


def init_db():
    Base.metadata.create_all(bind=engine)
    logger.info("Veritabanı tabloları oluşturuldu.")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()