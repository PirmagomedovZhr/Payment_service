from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthDep, get_db
from app.schemas.payment import PaymentCreate, PaymentDetail, PaymentResponse
from app.services.payment_service import create_payment, get_payment

router = APIRouter(prefix="/api/v1", tags=["payments"])


@router.post(
    "/payments",
    response_model=PaymentResponse,
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[AuthDep],
)
async def create_payment_endpoint(
    body: PaymentCreate,
    idempotency_key: str = Header(..., alias="Idempotency-Key"),
    db: AsyncSession = Depends(get_db),
):
    payment = await create_payment(db, body, idempotency_key)
    return payment


@router.get(
    "/payments/{payment_id}",
    response_model=PaymentDetail,
    dependencies=[AuthDep],
)
async def get_payment_endpoint(
    payment_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    payment = await get_payment(db, payment_id)
    if payment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment not found",
        )
    return payment
