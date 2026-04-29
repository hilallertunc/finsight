import os
import pickle
import numpy as np
import torch
from ml.train.lstm_detector import LSTMAnomalyDetector, SEQ_LEN, INPUT_SIZE, HIDDEN_SIZE, NUM_LAYERS
import logging

logger = logging.getLogger(__name__)

MODEL_DIR = "ml/models"
MODEL_PATH = os.path.join(MODEL_DIR, "isolation_forest.pkl")
SCALER_PATH = os.path.join(MODEL_DIR, "scaler.pkl")
LSTM_PATH = os.path.join(MODEL_DIR, "lstm_detector.pt")

IF_WEIGHT = 0.5
LSTM_WEIGHT = 0.5
LSTM_THRESHOLD = 5.0


class AnomalyScorer:
    def __init__(self):
        with open(MODEL_PATH, "rb") as f:
            self.if_model = pickle.load(f)
        with open(SCALER_PATH, "rb") as f:
            self.scaler = pickle.load(f)

        self.lstm_model = LSTMAnomalyDetector(INPUT_SIZE, HIDDEN_SIZE, NUM_LAYERS)
        self.lstm_model.load_state_dict(torch.load(LSTM_PATH, map_location="cpu"))
        self.lstm_model.eval()

        self.sequence_buffer = {}
        logger.info("AnomalyScorer yüklendi.")

    def score_transaction(self, tx: dict) -> dict:
        features = np.array(tx["features"], dtype=np.float32)

        features_scaled = self.scaler.transform(features.reshape(1, -1))
        if_pred = self.if_model.predict(features_scaled)[0]
        if_score = 1.0 if if_pred == -1 else 0.0

        customer_id = tx.get("customer_id", "unknown")
        if customer_id not in self.sequence_buffer:
            self.sequence_buffer[customer_id] = []

        self.sequence_buffer[customer_id].append(features.tolist())

        if len(self.sequence_buffer[customer_id]) > SEQ_LEN:
            self.sequence_buffer[customer_id].pop(0)

        lstm_score = 0.0
        if len(self.sequence_buffer[customer_id]) == SEQ_LEN:
            seq = torch.FloatTensor(
                [self.sequence_buffer[customer_id]]
            )
            with torch.no_grad():
                output = self.lstm_model(seq)
                target = seq[:, -1, :]
                reconstruction_error = float(
                    torch.mean((output - target) ** 2).item()
                )
            lstm_score = min(reconstruction_error / LSTM_THRESHOLD, 1.0)

        final_score = round(
            IF_WEIGHT * if_score + LSTM_WEIGHT * lstm_score, 4
        )

        is_anomaly = final_score >= 0.4

        return {
            **tx,
            "if_score": if_score,
            "lstm_score": lstm_score,
            "anomaly_score": final_score,
            "is_anomaly_predicted": is_anomaly,
            "model_version": "1.0.0",
        }