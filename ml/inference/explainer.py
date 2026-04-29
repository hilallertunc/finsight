import pickle
import numpy as np
import shap
import logging

logger = logging.getLogger(__name__)

SCALER_PATH = "ml/models/scaler.pkl"
MODEL_PATH = "ml/models/isolation_forest.pkl"

FEATURE_NAMES = [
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
]

FEATURE_LABELS = {
    "amount_log": "İşlem tutarı",
    "amount_ratio": "Ortalamaya göre tutar",
    "is_foreign": "Yabancı ülke",
    "is_night": "Gece işlemi",
    "is_weekend": "Hafta sonu",
    "hour_sin": "İşlem saati (sin)",
    "hour_cos": "İşlem saati (cos)",
    "merchant_cat_norm": "Satıcı kategorisi",
    "device_type_norm": "Cihaz tipi",
    "risk_tier_norm": "Müşteri risk seviyesi",
    "tx_type_norm": "İşlem tipi",
    "account_age_norm": "Hesap yaşı",
    "customer_age_norm": "Müşteri yaşı",
    "rule_risk_score": "Kural tabanlı risk",
}


class AnomalyExplainer:
    def __init__(self):
        with open(MODEL_PATH, "rb") as f:
            self.model = pickle.load(f)
        with open(SCALER_PATH, "rb") as f:
            self.scaler = pickle.load(f)

        background = np.zeros((100, len(FEATURE_NAMES)))
        self.explainer = shap.TreeExplainer(self.model)
        logger.info("AnomalyExplainer yüklendi.")

    def explain(self, tx: dict) -> dict:
        features = np.array(tx["features"], dtype=np.float32).reshape(1, -1)
        features_scaled = self.scaler.transform(features)

        shap_values = self.explainer.shap_values(features_scaled)

        if isinstance(shap_values, list):
            values = shap_values[0][0]
        else:
            values = shap_values[0]

        feature_impacts = []
        for name, shap_val in zip(FEATURE_NAMES, values):
            feature_impacts.append({
                "feature": name,
                "label": FEATURE_LABELS.get(name, name),
                "shap_value": round(float(shap_val), 4),
                "direction": "artırıyor" if shap_val > 0 else "azaltıyor",
            })

        feature_impacts.sort(
            key=lambda x: abs(x["shap_value"]), reverse=True
        )
        top_factors = feature_impacts[:3]

        explanation_text = "Bu işlem anomaly olarak işaretlendi. En etkili faktörler: "
        parts = []
        for f in top_factors:
            if abs(f["shap_value"]) > 0.001:
                parts.append(f"{f['label']}")
        explanation_text += ", ".join(parts) if parts else "genel örüntü sapması"

        return {
            **tx,
            "shap_values": feature_impacts,
            "top_factors": top_factors,
            "explanation": explanation_text,
        }