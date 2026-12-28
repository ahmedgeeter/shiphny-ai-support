import pytest
from app.db.kb_articles import seed_knowledge_base
from app.models.shipment import Shipment, ShipmentStatus
from app.services.tools.billing_tools import get_billing_info
from app.services.tools.identity import matches_phone
from app.services.tools.kb_tools import search_knowledge_base
from app.services.tools.shipment_tools import cancel_shipment, verify_and_get_shipment
from scripts.eval_retrieval import evaluate
from sqlalchemy import select


async def _status(db):
    db.expire_all()
    return (await db.execute(select(Shipment.status))).scalar_one()


@pytest.mark.parametrize("value", ["", "Mona", "Mona Ali", "5678", "01099999999", "x@example.com"])
async def test_cancel_is_refused_without_full_identity(db, value):
    reply = await cancel_shipment.ainvoke(
        {"tracking_number": "SHP-1001", "verification_value": value}
    )
    assert "Verification failed" in reply
    assert await _status(db) == ShipmentStatus.PENDING


@pytest.mark.parametrize("value", ["MONA@example.com", "+20 101 234 5678", "٠١٠١٢٣٤٥٦٧٨"])
async def test_owner_can_cancel(db, value):
    reply = await cancel_shipment.ainvoke(
        {"tracking_number": "shp-1001", "verification_value": value}
    )
    assert "Success" in reply
    assert await _status(db) == ShipmentStatus.CANCELED


@pytest.mark.parametrize("tracking", ["SHP", "", "%"])
async def test_partial_tracking_number_finds_nothing(db, tracking):
    reply = await verify_and_get_shipment.ainvoke(
        {"tracking_number": tracking, "verification_value": "mona@example.com"}
    )
    assert "Could not find" in reply


async def test_billing_needs_email_and_phone(db):
    refused = await get_billing_info.ainvoke({"email": "mona@example.com", "phone": "5678"})
    unknown = await get_billing_info.ainvoke({"email": "no@example.com", "phone": "01012345678"})
    assert refused == unknown and "250" not in refused

    shown = await get_billing_info.ainvoke({"email": "mona@example.com", "phone": "01012345678"})
    assert "Mona Ali" in shown and "250.00 EGP" in shown


def test_missing_phone_never_matches():
    assert not matches_phone("", None)
    assert not matches_phone("", "")


@pytest.mark.parametrize(
    "query, title",
    [
        ("What does shipment insurance cover?", "Shipment Insurance"),
        ("Can I return a shipment and get a refund?", "Returns & Refunds Policy"),
        ("عايز أعرف أسعار الشحن للقاهرة", "أسعار الشحن"),
        ("عايز اتابع الشحنه بتاعتي", "كيفية تتبع شحنتك"),
    ],
)
async def test_most_relevant_article_comes_first(db, query, title):
    await seed_knowledge_base()
    reply = await search_knowledge_base.ainvoke({"query": query})
    assert reply.split("Title: ")[1].startswith(title)


async def test_unrelated_question_finds_no_article(db):
    await seed_knowledge_base()
    assert "No articles found" in await search_knowledge_base.ainvoke({"query": "xyzzy"})


def test_retrieval_does_not_regress():
    """The floors are the scores measured when the question set was added."""
    scores = evaluate()
    assert scores["Arabic"]["top1"] >= 19
    assert scores["English"]["top1"] >= 14 and scores["English"]["top3"] >= 15
