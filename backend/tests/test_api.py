import httpx
import pytest
import pytest_asyncio
from app.api import rate_limit
from app.core.security import create_access_token
from app.db.kb_articles import seed_knowledge_base
from app.models.booking import Booking
from app.models.customer import Customer
from app.services.fallback_responses import detect_intent, get_fallback_response
from app.services.tools.customer_tools import search_customer
from app.services.tools.kb_tools import search_knowledge_base
from main import app


@pytest_asyncio.fixture
async def client(db):
    rate_limit._requests.clear()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


def _as(user_id):
    return {"Authorization": f"Bearer {create_access_token(user_id)}"}


BOOKING = {
    "sender_name": "Mona Ali",
    "sender_phone": "01012345678",
    "pickup_address": "25 Tahrir Street, Cairo",
    "delivery_address": "5 Nasr Street, Maadi",
    "service_type": "Express",
}


@pytest.mark.parametrize("path", ["dashboard", "intents", "daily", "popular-kb"])
async def test_analytics_is_for_admins_only(client, path):
    url = f"/api/analytics/{path}"
    assert (await client.get(url)).status_code == 401
    assert (await client.get(url, headers=_as(1))).status_code == 403
    assert (await client.get(url, headers=_as(2))).status_code == 200


async def test_tracking_needs_the_owner_contact(client):
    async def track(number, contact):
        return await client.post(
            "/api/tracking", json={"tracking_number": number, "contact": contact}
        )

    found = await track("shp-1001", "Mona@example.com")
    assert found.status_code == 200
    assert found.json()["status"] == "pending" and found.json()["destination"] == "Giza"

    wrong_contact = await track("SHP-1001", "someone@example.com")
    unknown_number = await track("SHP-9999", "mona@example.com")
    assert wrong_contact.status_code == unknown_number.status_code == 404
    assert wrong_contact.json() == unknown_number.json()


async def test_booking_can_be_tracked_by_phone(client):
    booked = await client.post("/api/bookings", json=BOOKING, headers=_as(1))
    assert booked.status_code == 201
    r = await client.post(
        "/api/tracking",
        json={"tracking_number": booked.json()["reference"], "contact": "+201012345678"},
    )
    assert r.json()["status"] == "pending"


async def test_tracking_is_rate_limited(client):
    body = {"tracking_number": "SHP-9999", "contact": "mona@example.com"}
    codes = [(await client.post("/api/tracking", json=body)).status_code for _ in range(11)]
    assert codes == [404] * 10 + [429]


async def test_booking_without_an_owner_is_hidden(client, db):
    db.add(Booking(reference="SH-1", **BOOKING))
    await db.commit()
    assert (await client.get("/api/bookings/SH-1", headers=_as(1))).status_code == 404


async def test_shipment_needs_enough_balance(client, db):
    user = await db.get(Customer, 1)
    user.wallet_balance = 200
    await db.commit()
    url, body = "/api/auth/me/shipments", {"destination": "Aswan"}
    assert (await client.post(url, json=body, headers=_as(1))).status_code == 200
    assert (await client.post(url, json=body, headers=_as(1))).status_code == 402
    dashboard = (await client.get("/api/auth/me/dashboard", headers=_as(1))).json()
    assert dashboard["balance"] == 50 and dashboard["total_orders"] == 1


async def test_register_and_login_ignore_email_case(client):
    account = {"email": "New@Example.com", "password": "long-enough", "full_name": "New"}
    assert (await client.post("/api/auth/register", json=account)).status_code == 200
    again = {**account, "email": "new@example.com"}
    assert (await client.post("/api/auth/register", json=again)).status_code == 400
    form = {"username": "NEW@example.com", "password": "long-enough"}
    assert (await client.post("/api/auth/login", data=form)).json()["role"] == "customer"


async def test_login_to_an_account_without_a_password_is_refused(client):
    form = {"username": "mona@example.com", "password": "anything"}
    assert (await client.post("/api/auth/login", data=form)).status_code == 400


async def test_suspended_user_cannot_book(client, db):
    (await db.get(Customer, 1)).is_active = False
    await db.commit()
    assert (await client.post("/api/bookings", json=BOOKING, headers=_as(1))).status_code == 400


async def test_admin_can_set_a_delivery_date(client):
    url = "/api/admin/shipments/1"
    ok = await client.put(
        url, json={"estimated_delivery": "2027-01-05T02:00:00+02:00"}, headers=_as(2)
    )
    assert ok.json()["estimated_delivery"] == "2027-01-05T00:00:00"
    bad = await client.put(url, json={"estimated_delivery": "soon"}, headers=_as(2))
    assert bad.status_code == 422


async def test_knowledge_base_is_seeded_once(db):
    assert await seed_knowledge_base() > 0
    assert await seed_knowledge_base() == 0
    assert "35" in await search_knowledge_base.ainvoke({"query": "أسعار الشحن"})


async def test_admin_can_find_a_customer_by_tracking_number(db):
    assert "Mona Ali" in await search_customer.ainvoke({"query": "shp-1001"})


@pytest.mark.parametrize(
    "message, intent",
    [
        ("كم سعر الشحن؟", "shipping_price"),
        ("كيف أتابع شحنتي؟", "shipping_status"),
        ("هل توصلون لأسوان؟", "coverage_area"),
        ("كيف أرجع شحنة؟", "refund_request"),
        ("How much is shipping?", "shipping_price"),
        ("where is my parcel", "shipping_status"),
        ("hello", "greeting"),
        ("???", "general_inquiry"),
    ],
)
def test_canned_reply_intent(message, intent):
    assert detect_intent(message) == intent


def test_canned_reply_uses_the_message_language():
    assert "EGP" in get_fallback_response("shipping price")
    assert "ج.م" in get_fallback_response("سعر الشحن")
