import json
import os
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{tempfile.mkdtemp()}/test.db"
for _key in ("GROQ_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY"):
    os.environ.pop(_key, None)

import pytest
import pytest_asyncio

import main  # noqa: F401  (registers every model)
from app.db.database import AsyncSessionLocal, Base, get_engine
from app.models.customer import Customer, RoleEnum
from app.models.invoice import Invoice
from app.models.shipment import Shipment


@pytest_asyncio.fixture
async def db():
    """A fresh database with one customer, one admin, one shipment and one invoice."""
    async with get_engine().begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncSessionLocal()() as session:
        session.add_all(
            [
                Customer(id=1, full_name="Mona Ali", email="mona@example.com", phone="01012345678"),
                Customer(
                    id=2, full_name="Admin", email="admin@example.com", role=RoleEnum.ADMIN
                ),
                Shipment(tracking_number="SHP-1001", customer_id=1, destination="Giza"),
                Invoice(customer_id=1, amount=250),
            ]
        )
        await session.commit()
        yield session


@pytest.fixture
def fake_llm():
    """
    An OpenAI-compatible server. Set `replies` to the messages it returns in
    order; an integer is returned as that HTTP error. `requests` records bodies.
    """

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            server.requests.append(body)
            reply = server.replies.pop(0)
            status = reply if isinstance(reply, int) else 200
            payload = (
                {"error": {"message": "unavailable"}}
                if isinstance(reply, int)
                else {
                    "id": "x",
                    "object": "chat.completion",
                    "created": 0,
                    "model": body["model"],
                    "choices": [{"index": 0, "finish_reason": "stop", "message": reply}],
                    "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
                }
            )
            data = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    server.requests, server.replies = [], []
    server.url = f"http://127.0.0.1:{server.server_port}"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server
    server.shutdown()
    server.server_close()


def text(content):
    return {"role": "assistant", "content": content}


def tool_call(name, **args):
    return {
        "role": "assistant",
        "content": None,
        "tool_calls": [
            {
                "id": "call_1",
                "type": "function",
                "function": {"name": name, "arguments": json.dumps(args)},
            }
        ],
    }
