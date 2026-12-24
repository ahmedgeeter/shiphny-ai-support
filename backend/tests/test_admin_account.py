import pytest
from app.core.security import get_password_hash, verify_password
from app.db.admin_account import ADMIN_EMAIL, PUBLISHED_PASSWORD, secure_admin_account
from app.models.customer import Customer, RoleEnum


async def _add_admin(db, password):
    admin = Customer(
        email=ADMIN_EMAIL,
        full_name="Admin",
        role=RoleEnum.ADMIN,
        hashed_password=get_password_hash(password),
    )
    db.add(admin)
    await db.commit()
    return admin


@pytest.fixture(autouse=True)
def no_admin_password(monkeypatch):
    monkeypatch.delenv("ADMIN_PASSWORD", raising=False)


async def test_published_password_stops_working(db, monkeypatch):
    admin = await _add_admin(db, PUBLISHED_PASSWORD)
    assert await secure_admin_account()
    await db.refresh(admin)
    assert not verify_password(PUBLISHED_PASSWORD, admin.hashed_password)

    monkeypatch.setenv("ADMIN_PASSWORD", "a-new-password")
    assert await secure_admin_account()
    await db.refresh(admin)
    assert verify_password("a-new-password", admin.hashed_password)
    assert not await secure_admin_account()


async def test_other_passwords_are_left_alone(db):
    assert not await secure_admin_account()  # no admin yet
    admin = await _add_admin(db, "chosen-by-the-owner")
    assert not await secure_admin_account()
    await db.refresh(admin)
    assert verify_password("chosen-by-the-owner", admin.hashed_password)
