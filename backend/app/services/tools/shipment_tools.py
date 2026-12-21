import re

from langchain_core.tools import tool
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.db.database import AsyncSessionLocal
from app.models.shipment import Shipment, ShipmentStatus
from app.models.booking import Booking, BookingStatus
from app.models.customer import Customer

from app.services.tools.identity import matches_owner

VERIFICATION_FAILED = (
    "Verification failed. The provided information does not match the owner of this shipment."
)


def clean_tracking_number(value: str) -> str:
    return re.sub(r"[^A-Z0-9-]", "", value.upper())

@tool
async def get_shipment_status(tracking_number: str) -> str:
    """
    Retrieve the current status, destination, and estimated delivery date of a shipment.
    
    Use this tool when the user asks about the status, location, or delivery date of their shipment.
    Requires the exact tracking number (e.g., 'SHP-12345').
    
    Args:
        tracking_number: The unique tracking number of the shipment.
        
    Returns:
        A message instructing you to verify the user's identity first.
    """
    tracking_number = clean_tracking_number(tracking_number)
    try:
        async with AsyncSessionLocal()() as session:
            # Check Shipment (SHP-...)
            result = await session.execute(
                select(Shipment.id).where(Shipment.tracking_number == tracking_number)
            )
            found = result.scalar_one_or_none()
            
            # Check Booking (SH-...) if not found
            if not found:
                b_result = await session.execute(
                    select(Booking.id).where(Booking.reference == tracking_number)
                )
                found = b_result.scalar_one_or_none()

            if not found:
                return f"Could not find any shipment with tracking number: {tracking_number}. Tell the user the shipment does not exist."
                
            return (
                f"Shipment {tracking_number} exists and is secured. DO NOT hallucinate details. "
                f"You MUST ask the user to provide the email address or full phone number on the shipment. "
                f"Once they provide it, use the 'verify_and_get_shipment' tool to get the real details."
            )
    except Exception as e:
        return f"An error occurred: {str(e)}"

@tool
async def verify_and_get_shipment(tracking_number: str, verification_value: str) -> str:
    """
    Verify the user's identity and retrieve their shipment details.
    
    Use this tool AFTER asking the user for their email or full phone number.
    
    Args:
        tracking_number: The exact tracking number (e.g., 'SHP-12345').
        verification_value: The email or full phone number the user provided.
        
    Returns:
        The shipment details if verification succeeds, or an error if it fails.
    """
    tracking_number = clean_tracking_number(tracking_number)
    try:
        async with AsyncSessionLocal()() as session:
            # Try Shipment first
            result = await session.execute(
                select(Shipment).options(selectinload(Shipment.customer)).where(Shipment.tracking_number == tracking_number)
            )
            shipment = result.scalar_one_or_none()
            
            customer_email = None
            customer_phone = None
            est_delivery = "Unknown"
            status_val = "Unknown"
            destination = "Unknown"
            
            if shipment:
                if not shipment.customer:
                    return "Shipment has no owner. Cannot verify."
                customer_email = shipment.customer.email
                customer_phone = shipment.customer.phone
                est_delivery = shipment.estimated_delivery.strftime("%Y-%m-%d") if shipment.estimated_delivery else "Unknown"
                status_val = shipment.status.value
                destination = shipment.destination
            else:
                # Try Booking
                b_result = await session.execute(
                    select(Booking).where(Booking.reference == tracking_number)
                )
                booking = b_result.scalar_one_or_none()
                if not booking:
                    return f"Could not find any shipment with tracking number: {tracking_number}."
                    
                customer_email = booking.sender_email
                customer_phone = booking.sender_phone
                est_delivery = "Unknown (Booking in progress)"
                status_val = booking.status.value
                destination = booking.delivery_address

            if not matches_owner(verification_value, customer_email, customer_phone):
                return VERIFICATION_FAILED

            return (
                f"Verification Successful!\n"
                f"Shipment {tracking_number} Details:\n"
                f"- Status: {status_val}\n"
                f"- Destination: {destination}\n"
                f"- Estimated Delivery: {est_delivery}"
            )
    except Exception as e:
        return f"An error occurred while verifying the shipment: {str(e)}."

@tool
async def cancel_shipment(tracking_number: str, verification_value: str) -> str:
    """
    Cancel an active shipment based on its tracking number.
    
    Use this tool ONLY when the user explicitly requests to cancel their shipment.
    Requires the exact tracking number and the owner's email or full phone number, so ask the
    user for one of them first. If the shipment is already 'Canceled' or 'Delivered', 
    it cannot be canceled again.
    
    Args:
        tracking_number: The unique tracking number of the shipment to cancel.
        verification_value: The email or full phone number the user provided.
        
    Returns:
        A success message if canceled, a business logic message if it cannot be canceled, 
        or an error message if the shipment was not found.
    """
    tracking_number = clean_tracking_number(tracking_number)
    try:
        async with AsyncSessionLocal()() as session:
            result = await session.execute(
                select(Shipment).options(selectinload(Shipment.customer)).where(Shipment.tracking_number == tracking_number)
            )
            shipment = result.scalar_one_or_none()
            
            if not shipment:
                return f"Could not find any shipment with tracking number: {tracking_number}. Please ask the user to verify the tracking number."
                
            owner = shipment.customer
            if not owner or not matches_owner(verification_value, owner.email, owner.phone):
                return VERIFICATION_FAILED

            if shipment.status == ShipmentStatus.DELIVERED:
                return f"Shipment {tracking_number} has already been delivered and cannot be canceled."
                
            if shipment.status == ShipmentStatus.CANCELED:
                return f"Shipment {tracking_number} is already canceled."
                
            # Perform cancellation
            shipment.status = ShipmentStatus.CANCELED
            await session.commit()
            
            return f"Success! Shipment {tracking_number} has been successfully canceled."
            
    except Exception as e:
        return f"An error occurred while trying to cancel the shipment: {str(e)}. Please inform the user that we are experiencing technical difficulties."
