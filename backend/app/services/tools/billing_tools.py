import logging

from langchain_core.tools import tool
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.db.database import AsyncSessionLocal
from app.models.customer import Customer
from app.models.invoice import InvoiceStatus
from app.services.tools.errors import TOOL_ERROR
from app.services.tools.identity import matches_phone

logger = logging.getLogger(__name__)

@tool
async def get_billing_info(email: str, phone: str) -> str:
    """
    Retrieve the billing information and outstanding invoices for a customer.
    
    Use this tool when a user asks about their wallet balance, payment dues, or unpaid invoices.
    Requires the email address and the full phone number on the account; both must match.
    
    Args:
        email: The email address of the customer.
        phone: The full phone number of the customer.
        
    Returns:
        A formatted string detailing the customer's wallet balance and a summary of any 'Unpaid' 
        invoices (including the amount and due date), or a message indicating that the customer 
        was not found.
    """
    try:
        async with AsyncSessionLocal() as session:
            # Query the customer and eagerly load their invoices
            result = await session.execute(
                select(Customer)
                .options(selectinload(Customer.invoices))
                .where(func.lower(Customer.email) == email.strip().lower())
            )
            customer = result.scalar_one_or_none()
            
            # One message for both cases, so the tool does not reveal which emails exist.
            if not customer or not matches_phone(phone, customer.phone):
                return "No account matches that email and phone number. Please ask the user to check both."
            
            # Filter unpaid invoices
            unpaid_invoices = [inv for inv in customer.invoices if inv.status == InvoiceStatus.UNPAID]
            
            summary = (
                f"Billing Information for {customer.full_name}:\n"
                f"- Wallet Balance: {customer.wallet_balance:.2f} EGP\n"
            )
            
            if unpaid_invoices:
                summary += f"- Unpaid Invoices ({len(unpaid_invoices)}):\n"
                for inv in unpaid_invoices:
                    due = inv.due_date.strftime("%Y-%m-%d") if inv.due_date else "Unknown"
                    summary += f"  * Invoice {inv.id}: {inv.amount:.2f} EGP (Due: {due})\n"
            else:
                summary += "- Unpaid Invoices: None\n"
                
            return summary
            
    except Exception:
        logger.exception("Tool failed")
        return TOOL_ERROR
