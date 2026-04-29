import json
import os
import pickle
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from mock_boa import core_banking, boa_card, airapi
from stream_processing.enrichment import enrich_transaction
from stream_processing.feature_engineering import extract_features
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)
logger = logging.getLogger(__name__)

MODEL_DIR = "ml/models"
MODEL_PATH = os.path.join(MODEL_DIR, "isolation_forest.pkl")
SCALER_PATH = os.path.join(MODEL_DIR, "scaler.pkl")


def generate_training_data(n_samples: int = 5000):
    logger.info(f"{n_samples} işlem üretiliyor...")
    transactions = []

    core_batch = core_banking.generate_batch(
        size=n_samples // 3, anomaly_rate=0.05
    )
    card_batch = boa_card.generate_batch(
        size=n_samples // 3, anomaly_rate=0.05
    )
    ob_batch = airapi.generate_batch(
        size=n_samples // 3, anomaly_rate=0.05
    )

    for tx in core_batch + card_batch:
        enriched = enrich_transaction(tx.model_dump())
        featured = extract_features(enriched)
        transactions.append(featured)

    for ev in ob_batch:
        enriched = enrich_transaction(ev.model_dump())
        featured = extract_features(enriched)
        transactions.append(featured)

    return transactions


def train():
    os.makedirs(MODEL_DIR, exist_ok=True)

    transactions = generate_training_data(n_samples=6000)

    X = np.array([tx["features"] for tx in transactions])
    labels = np.array([1 if tx.get("is_anomaly") else 0 for tx in transactions])

    logger.info(f"Toplam: {len(X)} işlem | Anomaly: {labels.sum()} ({labels.mean()*100:.1f}%)")

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    model = IsolationForest(
        n_estimators=200,
        max_samples="auto",
        contamination=0.05,
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_scaled)

    with open(MODEL_PATH, "wb") as f:
        pickle.dump(model, f)
    with open(SCALER_PATH, "wb") as f:
        pickle.dump(scaler, f)

    predictions = model.predict(X_scaled)
    anomaly_preds = (predictions == -1).astype(int)

    true_pos = int(((anomaly_preds == 1) & (labels == 1)).sum())
    false_pos = int(((anomaly_preds == 1) & (labels == 0)).sum())
    false_neg = int(((anomaly_preds == 0) & (labels == 1)).sum())

    precision = true_pos / (true_pos + false_pos) if (true_pos + false_pos) > 0 else 0
    recall = true_pos / (true_pos + false_neg) if (true_pos + false_neg) > 0 else 0

    logger.info(f"Model eğitildi → {MODEL_PATH}")
    logger.info(f"Precision: {precision:.3f} | Recall: {recall:.3f}")
    logger.info(f"TP: {true_pos} | FP: {false_pos} | FN: {false_neg}")

    return model, scaler


if __name__ == "__main__":
    train()