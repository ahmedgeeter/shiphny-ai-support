"""API routes"""

from app.api.analytics import router as analytics_router
from app.api.bookings import router as bookings_router
from app.api.chat import router as chat_router
from app.api.customers import router as customers_router

__all__ = ["analytics_router", "bookings_router", "chat_router", "customers_router"]
