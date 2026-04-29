import os
import pickle
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset
from mock_boa import core_banking, boa_card
from stream_processing.enrichment import enrich_transaction
from stream_processing.feature_engineering import extract_features
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)
logger = logging.getLogger(__name__)

MODEL_DIR = "ml/models"
LSTM_PATH = os.path.join(MODEL_DIR, "lstm_detector.pt")
SEQ_LEN = 10
INPUT_SIZE = 14
HIDDEN_SIZE = 64
NUM_LAYERS = 2
EPOCHS = 10
BATCH_SIZE = 64
LEARNING_RATE = 0.001


class LSTMAnomalyDetector(nn.Module):
    def __init__(self, input_size, hidden_size, num_layers):
        super().__init__()
        self.lstm = nn.LSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=0.2,
        )
        self.fc = nn.Linear(hidden_size, input_size)

    def forward(self, x):
        out, _ = self.lstm(x)
        out = self.fc(out[:, -1, :])
        return out


def generate_sequences(n_customers: int = 100, seq_per_customer: int = 50):
    sequences = []
    labels = []

    for _ in range(n_customers):
        txs = core_banking.generate_batch(
            size=seq_per_customer + SEQ_LEN,
            anomaly_rate=0.05
        )
        features = []
        tx_labels = []
        for tx in txs:
            enriched = enrich_transaction(tx.model_dump())
            featured = extract_features(enriched)
            features.append(featured["features"])
            tx_labels.append(1 if tx.is_anomaly else 0)

        for i in range(len(features) - SEQ_LEN):
            seq = features[i:i + SEQ_LEN]
            label = tx_labels[i + SEQ_LEN]
            sequences.append(seq)
            labels.append(label)

    return np.array(sequences, dtype=np.float32), np.array(labels, dtype=np.float32)


def train():
    os.makedirs(MODEL_DIR, exist_ok=True)
    logger.info("LSTM için sekans verisi üretiliyor...")

    X, y = generate_sequences(n_customers=100, seq_per_customer=50)
    logger.info(f"Sekans sayısı: {len(X)} | Anomaly: {int(y.sum())} ({y.mean()*100:.1f}%)")

    X_tensor = torch.FloatTensor(X)
    y_tensor = torch.FloatTensor(y)

    dataset = TensorDataset(X_tensor, y_tensor)
    loader = DataLoader(dataset, batch_size=BATCH_SIZE, shuffle=True)

    model = LSTMAnomalyDetector(INPUT_SIZE, HIDDEN_SIZE, NUM_LAYERS)
    criterion = nn.MSELoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=LEARNING_RATE)

    logger.info("Eğitim başlıyor...")
    for epoch in range(EPOCHS):
        total_loss = 0
        for batch_X, _ in loader:
            optimizer.zero_grad()
            output = model(batch_X)
            target = batch_X[:, -1, :]
            loss = criterion(output, target)
            loss.backward()
            optimizer.step()
            total_loss += loss.item()

        avg_loss = total_loss / len(loader)
        logger.info(f"Epoch {epoch+1}/{EPOCHS} | Loss: {avg_loss:.6f}")

    torch.save(model.state_dict(), LSTM_PATH)
    logger.info(f"LSTM modeli kaydedildi → {LSTM_PATH}")

    return model


if __name__ == "__main__":
    train()