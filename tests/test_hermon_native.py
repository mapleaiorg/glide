"""Synthetic provider calls. No desktop, credentials or model server."""

import asyncio
import json

import httpx
import pytest

from glide.config import Config, ConfigError
from glide.providers import Frame, Message, ProviderError, _http, get_provider

LOCAL = {"details": {"runner": "hermon"}, "capabilities": ["completion"]}


def exercise(monkeypatch, info, calls, images=()):
    monkeypatch.setenv("OPENAI_COMPATIBLE_API_KEY", "synthetic-unrelated")
    monkeypatch.setenv("OLLAMA_API_KEY", "synthetic-ollama")
    monkeypatch.setenv("GLIDE_HERMON_NATIVE_BASE_URL", "http://127.0.0.1:12349/native/v1")
    provider = get_provider("hermon-native:qwen3:0.6b", Config())

    def serve(request):
        assert "authorization" not in request.headers
        assert request.url.host == "127.0.0.1" and request.url.port == 12349
        calls.append(request.url.path)
        body = json.loads(request.content)
        if request.url.path == "/native/api/show":
            assert body == {"model": "qwen3:0.6b"}
            return httpx.Response(200, json=info)
        assert request.url.path == "/native/v1/chat/completions"
        assert body["reasoning_effort"] == "none" and body["stream"]
        return httpx.Response(
            200,
            text=(
                'data: {"choices":[{"delta":{"content":"pro"}}]}\n\n'
                'data: {"choices":[{"delta":{"content":"posal"},"finish_reason":"stop"}]}\n\n'
                'data: {"choices":[],"usage":{"prompt_tokens":20,"completion_tokens":2}}\n\n'
                "data: [DONE]\n\n"
            ),
        )

    async def drive():
        async with httpx.AsyncClient(transport=httpx.MockTransport(serve)) as client:
            monkeypatch.setattr(_http, "client", lambda *_: client)
            return [s async for s in provider.stream([Message("user", "synthetic")], images=images)]

    assert asyncio.run(drive()) == ["pro", "posal"]
    assert provider.timing.output_tokens == 2
    assert provider.timing.headers_at <= provider.timing.first_token_at <= provider.timing.done_at


def test_native_stream(monkeypatch):
    calls = []
    exercise(monkeypatch, LOCAL, calls)
    assert calls == ["/native/api/show", "/native/v1/chat/completions"]


@pytest.mark.parametrize(
    "info", [{}, {**LOCAL, "remote_host": "elsewhere"}, {"details": {}, "capabilities": ["vision"]}]
)
def test_no_prompt_before_local_check(monkeypatch, info):
    calls = []
    with pytest.raises(ProviderError):
        exercise(monkeypatch, info, calls)
    assert calls == ["/native/api/show"]


def test_text_only_receives_no_frames(monkeypatch):
    calls = []
    with pytest.raises(ProviderError, match="vision"):
        exercise(monkeypatch, LOCAL, calls, [Frame(b"synthetic", 1, 1, 0)])
    assert calls == ["/native/api/show"]


@pytest.mark.parametrize("url", ["https://example.invalid/native/v1", "http://127.0.0.1:11435/v1"])
def test_only_native_loopback(monkeypatch, url):
    monkeypatch.setenv("GLIDE_HERMON_NATIVE_BASE_URL", url)
    with pytest.raises(ConfigError):
        get_provider("hermon-native:alias", Config())
