import asyncio

import httpx

from app.services import gemini_ai


def test_api_key_is_sent_in_header_and_not_logged(monkeypatch, caplog):
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(429, json={"error": "rate limited"})

    real_client = httpx.AsyncClient
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key")
    monkeypatch.setattr(
        gemini_ai.httpx,
        "AsyncClient",
        lambda **kwargs: real_client(transport=httpx.MockTransport(handler), **kwargs),
    )

    result = asyncio.run(gemini_ai.gemini_generate("system", "hello"))

    assert result is None
    assert seen[0].headers["x-goog-api-key"] == "test-gemini-key"
    assert "test-gemini-key" not in str(seen[0].url)
    assert "429" in caplog.text
    assert "test-gemini-key" not in caplog.text
