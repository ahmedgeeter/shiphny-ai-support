"""Public tracking: a shipment is shown only to someone who knows its owner's contact details."""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.rate_limit import check_rate
from app.db.database import get_db
from app.models.booking import Booking
from app.models.shipment import Shipment
from app.services.tools.identity import matches_owner
from app.services.tools.shipment_tools import clean_tracking_number

router = APIRouter(prefix="/api/tracking", tags=["tracking"])


class TrackingRequest(BaseModel):
    tracking_number: str = Field(..., min_length=4, max_length=50)
    contact: str = Field(
        ..., min_length=5, max_length=120, description="Email or full phone number on the shipment"
    )


class TrackingResponse(BaseModel):
    tracking_number: str
    status: str
    destination: str
    estimated_delivery: datetime | None
    created_at: datetime


@router.post("", response_model=TrackingResponse)
async def track(
    data: TrackingRequest, request: Request, db: AsyncSession = Depends(get_db)
) -> TrackingResponse:
    check_rate(request)
    number = clean_tracking_number(data.tracking_number)

    shipment = (
        await db.execute(
            select(Shipment)
            .options(selectinload(Shipment.customer))
            .where(Shipment.tracking_number == number)
        )
    ).scalar_one_or_none()
    if shipment and matches_owner(data.contact, shipment.customer.email, shipment.customer.phone):
        return TrackingResponse(
            tracking_number=number,
            status=shipment.status.value.lower(),
            destination=shipment.destination,
            estimated_delivery=shipment.estimated_delivery,
            created_at=shipment.created_at,
        )

    booking = (
        await db.execute(select(Booking).where(Booking.reference == number))
    ).scalar_one_or_none()
    if booking and matches_owner(data.contact, booking.sender_email, booking.sender_phone):
        return TrackingResponse(
            tracking_number=number,
            status=booking.status.value,
            destination=booking.delivery_address,
            estimated_delivery=None,
            created_at=booking.created_at,
        )

    # One answer for both cases, so this does not reveal which numbers exist.
    raise HTTPException(status_code=404, detail="No shipment matches these details")
