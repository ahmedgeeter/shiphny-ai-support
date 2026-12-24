"""Keeps the seeded admin account off the password that older versions published."""

import os
import secrets

from app.core.security import get_password_hash, verify_password
from app.db.database import AsyncSessionLocal
from app.models.customer import Customer
from sqlalchemy.future import select

ADMIN_EMAIL = "admin@shiphny.com"
# Early versions of seed_data.py created the admin with this password.
PUBLISHED_PASSWORD = "admin123"


async def secure_admin_account() -> bool:
    """Apply ADMIN_PASSWORD, or replace the published password with a random one.

    Returns True when the password was changed. After a random replacement, set
    ADMIN_PASSWORD and restart to get back in.
    """
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Customer).where(Customer.email == ADMIN_EMAIL))
        admin = result.scalars().first()
        if admin is None or not admin.hashed_password:
            return False

        wanted = os.getenv("ADMIN_PASSWORD")
        if wanted:
            if verify_password(wanted, admin.hashed_password):
                return False
        elif verify_password(PUBLISHED_PASSWORD, admin.hashed_password):
            wanted = secrets.token_urlsafe(24)
        else:
            return False

        admin.hashed_password = get_password_hash(wanted)
        await db.commit()
        return True
