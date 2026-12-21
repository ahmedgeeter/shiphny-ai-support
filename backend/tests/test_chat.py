import httpx
import pytest_asyncio
from app.core.security import create_access_token
from app.services import router
from conftest import text, tool_call
from main import app


@pytest_asyncio.fixture
async def client(db):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


def _use(monkeypatch, fake_llm, *keys):
    monkeypatch.setattr(router, "GROQ_BASE_URL", fake_llm.url)
    monkeypatch.setattr(router, "GEMINI_BASE_URL", fake_llm.url)
    for key in keys:
        monkeypatch.setenv(key, "test")


def _tool_names(request):
    return {t["function"]["name"] for t in request["tools"]}


async def test_no_provider_key_gives_a_labelled_canned_reply(client):
    r = await client.post("/api/chat", json={"message": "hello"})
    assert r.status_code == 200
    assert r.json()["source"] == "fallback"


async def test_agent_runs_a_tool_and_answers(client, monkeypatch, fake_llm):
    _use(monkeypatch, fake_llm, "GROQ_API_KEY")
    fake_llm.replies = [
        tool_call(
            "verify_and_get_shipment",
            tracking_number="SHP-1001",
            verification_value="mona@example.com",
        ),
        text("It is on its way to Giza."),
    ]
    r = await client.post("/api/chat", json={"message": "where is SHP-1001?"})
    assert r.json()["response"] == "It is on its way to Giza."
    assert r.json()["source"] == "agent"
    tool_result = fake_llm.requests[1]["messages"][-1]
    assert tool_result["role"] == "tool" and "Giza" in tool_result["content"]


async def test_second_provider_answers_when_the_first_fails(client, monkeypatch, fake_llm):
    _use(monkeypatch, fake_llm, "GROQ_API_KEY", "GEMINI_API_KEY")
    fake_llm.replies = [400, text("from the second provider")]
    r = await client.post("/api/chat", json={"message": "hi"})
    assert r.json()["response"] == "from the second provider"
    assert [q["model"] for q in fake_llm.requests] == ["openai/gpt-oss-120b", "gemini-3.8-flash"]
    assert all(q["tools"] for q in fake_llm.requests)


async def test_provider_failure_gives_a_labelled_canned_reply(client, monkeypatch, fake_llm):
    _use(monkeypatch, fake_llm, "GROQ_API_KEY")
    fake_llm.replies = [400]
    r = await client.post("/api/chat", json={"message": "hi"})
    assert r.status_code == 200
    assert r.json()["source"] == "fallback"


async def test_only_admins_get_customer_search(client, monkeypatch, fake_llm):
    _use(monkeypatch, fake_llm, "GROQ_API_KEY")
    fake_llm.replies = [text("a"), text("b"), text("c")]
    for user_id in (None, 1, 2):
        headers = (
            {"Authorization": f"Bearer {create_access_token(user_id)}"} if user_id else {}
        )
        await client.post("/api/chat", json={"message": "hi"}, headers=headers)
    offered = ["search_customer" in _tool_names(q) for q in fake_llm.requests]
    assert offered == [False, False, True]


async def test_memory_is_not_shared_between_users(client, monkeypatch, fake_llm):
    _use(monkeypatch, fake_llm, "GROQ_API_KEY")
    fake_llm.replies = [text("a"), text("b"), text("c")]
    body = {"message": "my secret", "session_id": "same"}
    headers = {"Authorization": f"Bearer {create_access_token(1)}"}
    await client.post("/api/chat", json=body, headers=headers)
    await client.post("/api/chat", json={**body, "message": "again"}, headers=headers)
    await client.post("/api/chat", json={**body, "message": "hi"})
    assert "my secret" in str(fake_llm.requests[1]["messages"])
    assert "my secret" not in str(fake_llm.requests[2]["messages"])


async def test_each_turn_sends_one_system_prompt(client, monkeypatch, fake_llm):
    _use(monkeypatch, fake_llm, "GROQ_API_KEY")
    fake_llm.replies = [text("a"), text("b")]
    for message in ("one", "two"):
        await client.post("/api/chat", json={"message": message, "session_id": "s"})
    roles = [m["role"] for m in fake_llm.requests[1]["messages"]]
    assert roles == ["system", "user", "assistant", "user"]
