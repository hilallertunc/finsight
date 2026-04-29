from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.routers import alerts, transactions, explain
from api.db.session import init_db
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="FinSight API",
    description="Gerçek zamanlı bankacılık anomaly detection sistemi",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(transactions.router)
app.include_router(alerts.router)
app.include_router(explain.router)


@app.on_event("startup")
def startup():
    init_db()
    logger.info("FinSight API başlatıldı.")


@app.get("/")
def root():
    return {
        "service": "FinSight",
        "version": "1.0.0",
        "status": "running",
    }


@app.get("/health")
def health():
    return {"status": "ok"}