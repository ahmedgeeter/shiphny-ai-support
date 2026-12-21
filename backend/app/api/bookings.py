"""
Bookings API - Real-time shipment bookings
Security: each booking is scoped to its customer_id.
The AI only ever sees bookings belonging to the requesting customer.
"""

import secrets
import string
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user
from app.api.rate_limit import check_rate
from app.db.database import get_db
from app.models.booking import Booking, BookingStatus, _mask_phone
from app.models.customer import Customer

router = APIRouter(prefix="/api/bookings", tags=["bookings"])


# ── Request / Response ────────────────────────────────────────────────────────

class BookingRequest(BaseModel):
    sender_name:      str = Field(..., min_length=2, max_length=100)
    sender_phone:     str = Field(..., min_length=8, max_length=20)
    sender_email:     str | None = Field(None, max_length=120, description="Email for identity verification")
    pickup_address:   str = Field(..., min_length=5, max_length=300)
    delivery_address: str = Field(..., min_length=5, max_length=300)
    service_type:     str = Field(..., min_length=1, max_length=100)
    weight_kg:        float | None = Field(None, ge=0.1, le=1000)
    notes:            str | None   = Field(None, max_length=500)

    @field_validator("sender_phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        digits = "".join(c for c in v if c.isdigit())
        if len(digits) < 8:
            raise ValueError("رقم الهاتف يجب أن يكون 8 أرقام على الأقل")
        return v.strip()

    @field_validator("sender_name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 2:
            raise ValueError("الاسم يجب أن يكون حرفين على الأقل")
        return v


class BookingResponse(BaseModel):
    reference:        str
    sender_name:      str
    sender_phone:     str       # masked in list; full in own-booking lookup
    sender_email:     str | None = None
    pickup_address:   str
    delivery_address: str
    service_type:     str
    weight_kg:        float | None
    notes:            str | None
    status:           str
    created_at:       datetime


# ── Helpers ───────────────────────────────────────────────────────────────────

def _generate_ref() -> str:
    digits = "".join(secrets.choice(string.digits) for _ in range(8))
    return f"SH-{digits}"

def _to_response(b: Booking, mask: bool = True) -> BookingResponse:
    return BookingResponse(
        reference        = b.reference,
        sender_name      = b.sender_name,
        sender_phone     = _mask_phone(b.sender_phone) if mask else b.sender_phone,
        sender_email     = b.sender_email if not mask else None,
        pickup_address   = b.pickup_address,
        delivery_address = b.delivery_address,
        service_type     = b.service_type,
        weight_kg        = b.weight_kg,
        notes            = b.notes,
        status           = b.status.value,
        created_at       = b.created_at,
    )


# ── Routes ────────────────────────────────────────────────────────────────────

@router.post("", response_model=BookingResponse, status_code=201)
async def create_booking(
    data: BookingRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: Customer = Depends(get_current_active_user),
) -> BookingResponse:
    """Create a new shipment booking (scoped to current_user)."""
    check_rate(request)

    for _ in range(10):
        ref = _generate_ref()
        existing = await db.execute(select(Booking).where(Booking.reference == ref))
        if not existing.scalar_one_or_none():
            break

    booking = Booking(
        reference        = ref,
        customer_id      = current_user.id,
        sender_name      = data.sender_name,
        sender_phone     = data.sender_phone,
        sender_email     = data.sender_email.strip().lower() if data.sender_email else None,
        pickup_address   = data.pickup_address,
        delivery_address = data.delivery_address,
        service_type     = data.service_type,
        weight_kg        = data.weight_kg,
        notes            = data.notes,
        status           = BookingStatus.PENDING,
    )
    db.add(booking)
    await db.commit()
    await db.refresh(booking)

    # Return full phone to the owner immediately after creation
    return _to_response(booking, mask=False)


@router.get("/my", response_model=list[BookingResponse])
async def list_my_bookings(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: Customer = Depends(get_current_active_user),
) -> list[BookingResponse]:
    """List bookings belonging to the authenticated customer."""
    check_rate(request)
    result = await db.execute(
        select(Booking)
        .where(Booking.customer_id == current_user.id)
        .order_by(desc(Booking.created_at))
        .limit(20)
    )
    return [_to_response(b, mask=False) for b in result.scalars().all()]


@router.get("/{reference}", response_model=BookingResponse)
async def get_booking(
    reference: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: Customer = Depends(get_current_active_user),
) -> BookingResponse:
    """
    Get a booking by reference.
    Returns 404 if the booking does not belong to current_user (prevents enumeration).
    """
    check_rate(request)
    result = await db.execute(
        select(Booking).where(Booking.reference == reference.upper())
    )
    booking = result.scalar_one_or_none()
    # Same answer for a missing booking and for somebody else's
    if not booking or booking.customer_id != current_user.id:
        raise HTTPException(status_code=404, detail="Booking not found")

    return _to_response(booking, mask=False)
