from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import AliasChoices, BaseModel, Field

from app.models.payment import CurrencyEnum, PaymentStatus


class PaymentCreate(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    currency: CurrencyEnum
    description: str | None = None
    metadata: dict[str, Any] | None = None
    webhook_url: str | None = None


class PaymentResponse(BaseModel):
    payment_id: UUID = Field(validation_alias=AliasChoices("payment_id", "id"))
    status: PaymentStatus
    created_at: datetime

    model_config = {"from_attributes": True}


class PaymentDetail(BaseModel):
    id: UUID
    amount: Decimal
    currency: CurrencyEnum
    description: str | None
    metadata_: dict[str, Any] | None = Field(
        default=None,
        validation_alias=AliasChoices("metadata_", "metadata"),
        serialization_alias="metadata",
    )
    status: PaymentStatus
    idempotency_key: str
    webhook_url: str | None
    created_at: datetime
    processed_at: datetime | None

    model_config = {"from_attributes": True}
