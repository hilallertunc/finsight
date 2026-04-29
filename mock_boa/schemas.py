from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum
from typing import Optional
import uuid


class TransactionType(str, Enum):
    PURCHASE = "purchase"
    WITHDRAWAL = "withdrawal"
    TRANSFER = "transfer"
    REFUND = "refund"
    BILL_PAYMENT = "bill_payment"


class TransactionStatus(str, Enum):
    COMPLETED = "completed"
    PENDING = "pending"
    FAILED = "failed"


class Transaction(BaseModel):
    transaction_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    account_id: str
    customer_id: str
    amount: float
    currency: str = "TRY"
    transaction_type: TransactionType
    status: TransactionStatus
    merchant_name: Optional[str] = None
    merchant_category: Optional[str] = None
    location_city: str
    location_country: str
    is_foreign: bool = False
    device_type: Optional[str] = None
    ip_address: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    is_anomaly: bool = False
    anomaly_reason: Optional[str] = None


class CardTransaction(BaseModel):
    transaction_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    card_id: str
    account_id: str
    customer_id: str
    amount: float
    currency: str = "TRY"
    merchant_name: str
    merchant_category: str
    location_city: str
    location_country: str
    is_foreign: bool = False
    is_contactless: bool = False
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    is_anomaly: bool = False
    anomaly_reason: Optional[str] = None


class OpenBankingEvent(BaseModel):
    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    customer_id: str
    account_id: str
    event_type: str
    amount: Optional[float] = None
    third_party_name: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    is_anomaly: bool = False
    anomaly_reason: Optional[str] = None