# FinSight — Real-Time Banking Anomaly Detection Engine

[![Python](https://img.shields.io/badge/Python-3.12-blue)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-green)](https://fastapi.tiangolo.com)
[![Kafka](https://img.shields.io/badge/Apache_Kafka-7.6-black)](https://kafka.apache.org)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.3-red)](https://pytorch.org)
[![License](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

A production-grade, real-time anomaly detection system built on a simulated BOA fintech ecosystem. FinSight processes banking transactions through a multi-layer ML pipeline — combining Isolation Forest, LSTM sequence modeling, and SHAP-based explainability — to detect fraud and anomalous behavior at scale.

---

## Architecture

```
Mock BOA APIs → Apache Kafka → Stream Processing → ML Inference → FastAPI → PostgreSQL
     ↓               ↓               ↓                  ↓            ↓
Core Banking    3 Topics        Enrichment         Isolation      REST API
BOACard         Raw Events      Feature Eng.       Forest +       + Swagger
Airapi          Streaming       Rule Engine        LSTM           + SHAP
```

---

## Key Features

- **Real-time streaming** — Kafka-based event pipeline processing 120+ transactions/2s
- **Dual ML models** — Isolation Forest (unsupervised) + LSTM (sequence anomaly detection)
- **Explainable AI** — SHAP values for every anomaly decision, regulatory compliant
- **Rule engine** — Pre-ML rule-based filtering for high-confidence anomalies
- **REST API** — FastAPI with auto-generated Swagger documentation
- **Mock BOA ecosystem** — Simulates Core Banking, BOACard, and Airapi platforms

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Streaming | Apache Kafka, kafka-python-ng |
| ML Models | Scikit-learn (Isolation Forest), PyTorch (LSTM) |
| Explainability | SHAP (TreeExplainer) |
| API | FastAPI, Uvicorn, Pydantic |
| Database | PostgreSQL, SQLAlchemy |
| Data Generation | Faker, custom BOA simulators |
| Testing | Pytest (15 tests) |
| Infrastructure | Docker Compose |

---

## Project Structure

```
finsight/
├── mock_boa/                # BOA ecosystem simulators
│   ├── core_banking.py      # Transaction generator
│   ├── boa_card.py          # Card transaction generator
│   ├── airapi.py            # Open banking event generator
│   └── schemas.py           # Pydantic models
├── ingestion/               # Kafka producer
├── stream_processing/       # Enrichment, feature engineering, rule engine
├── ml/
│   ├── train/               # Model training scripts
│   └── inference/           # Scorer + SHAP explainer
├── api/                     # FastAPI application
│   ├── routers/             # alerts, transactions, explain endpoints
│   └── db/                  # SQLAlchemy models + session
└── tests/                   # 15 unit tests
```

---

## Quick Start

### Prerequisites
- Python 3.12+
- Docker Desktop

### Installation

```bash
git clone https://github.com/hilallertunc/finsight.git
cd finsight

python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

### Start Infrastructure

```bash
docker-compose up -d
```

### Train Models

```bash
python -m ml.train.isolation_forest
python -m ml.train.lstm_detector
```

### Start Producer

```bash
python -m ingestion.producer
```

### Start API

```bash
uvicorn api.main:app --reload --port 8000
```

API documentation: http://localhost:8000/docs

---

## API Endpoints

### Analyze Transaction
```http
POST /transactions/analyze
```
```json
{
  "account_id": "ACC-0001",
  "customer_id": "CUS-0001",
  "amount": 75000,
  "transaction_type": "transfer",
  "location_country": "Russia",
  "is_foreign": true
}
```

**Response:**
```json
{
  "anomaly_score": 0.5,
  "is_anomaly": true,
  "triggered_rules": ["high_amount", "foreign_high_risk_country"],
  "rule_severity": "critical",
  "explanation": "Bu işlem anomaly olarak işaretlendi. En etkili faktörler: Yabancı ülke, Ortalamaya göre tutar"
}
```

### Get Alerts
```http
GET /alerts/?limit=50&severity=critical
```

### Alert Statistics
```http
GET /alerts/stats?hours=24
```

### SHAP Explanation
```http
GET /explain/{alert_id}
```

---

## ML Pipeline

### 1. Isolation Forest
- Unsupervised anomaly detection on 14 engineered features
- No labeled data required
- Trained on 6,000 simulated transactions

### 2. LSTM Sequence Detector
- Detects anomalies in transaction sequences per customer
- Sequence length: 10 transactions
- Reconstruction error as anomaly signal

### 3. Ensemble Scoring
```
Final Score = 0.5 × IF_Score + 0.5 × LSTM_Score
Anomaly threshold: 0.4
```

### 4. SHAP Explainability
Every flagged transaction includes human-readable explanation with top 3 contributing factors — enabling regulatory compliance and customer communication.

---

## Running Tests

```bash
python -m pytest tests/ -v
# 15 passed
```

---

## License

MIT