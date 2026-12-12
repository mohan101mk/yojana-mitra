"""LLM wrapper tests against fake HTTP servers: no network, no API key."""

import asyncio
import json

import httpx
import pytest
from pydantic import BaseModel

from core.events import EventBus, EventType
from core.llm import (
    DEFAULT_GEMINI_MODELS,
    LLM,
    FallbackProvider,
    GeminiProvider,
    LLMError,
    OllamaProvider,
    Tier,
    from_env,
    strip_code_fences,
)


class Pick(BaseModel):
    scheme_name: str
    max_income: int


def gemini_reply(text: str, tokens_in: int = 10, tokens_out: int = 5) -> dict:
    return {
        "candidates": [{"content": {"parts": [{"text": text}]}}],
        "usageMetadata": {"promptTokenCount": tokens_in, "candidatesTokenCount": tokens_out},
    }


def make_gemini(responses: list[httpx.Response], seen: list[httpx.Request] | None = None) -> GeminiProvider:
    queue = list(responses)

    def handler(request: httpx.Request) -> httpx.Response:
        if seen is not None:
            seen.append(request)
        return queue.pop(0)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return GeminiProvider(api_key="test-key", model="gemini-test", client=client)


def test_structured_parses_and_emits_llm_event():
    seen: list[httpx.Request] = []
    provider = make_gemini([httpx.Response(200, json=gemini_reply('{"scheme_name": "A", "max_income": 250000}'))], seen)
    bus = EventBus()
    llm = LLM(provider, events=bus)

    result = asyncio.run(llm.structured("extract", Pick, system="be precise", agent="extractor"))

    assert result == Pick(scheme_name="A", max_income=250000)
    body = json.loads(seen[0].content)
    assert seen[0].headers["x-goog-api-key"] == "test-key"
    assert body["generationConfig"]["responseMimeType"] == "application/json"
    assert body["systemInstruction"]["parts"][0]["text"] == "be precise"

    (event,) = bus.events
    assert event.type == EventType.LLM_CALL
    assert event.agent == "extractor"
    assert event.payload["input_tokens"] == 10
    assert event.payload["output_tokens"] == 5


def test_structured_repairs_invalid_json_once():
    seen: list[httpx.Request] = []
    provider = make_gemini(
        [
            httpx.Response(200, json=gemini_reply('{"scheme_name": "A"}')),  # missing max_income
            httpx.Response(200, json=gemini_reply('```json\n{"scheme_name": "A", "max_income": 1}\n```')),
        ],
        seen,
    )
    result = asyncio.run(LLM(provider).structured("extract", Pick))

    assert result.max_income == 1
    second_prompt = json.loads(seen[1].content)["contents"][0]["parts"][0]["text"]
    assert "previous reply was invalid" in second_prompt


def test_structured_gives_up_after_repair():
    provider = make_gemini([httpx.Response(200, json=gemini_reply("not json"))] * 2)
    with pytest.raises(LLMError, match="did not match Pick"):
        asyncio.run(LLM(provider).structured("extract", Pick))


def test_retries_rate_limit_then_succeeds():
    provider = make_gemini(
        [
            httpx.Response(429, json={"error": "rate limited"}),
            httpx.Response(503, json={"error": "busy"}),
            httpx.Response(200, json=gemini_reply("hello")),
        ]
    )
    bus = EventBus()
    llm = LLM(provider, events=bus, retry_base_delay=0)

    assert asyncio.run(llm.text("hi")) == "hello"
    assert bus.events[-1].payload["attempt"] == 2


def test_non_retryable_error_raises():
    provider = make_gemini([httpx.Response(400, json={"error": "bad request"})])
    with pytest.raises(LLMError, match="HTTP 400"):
        asyncio.run(LLM(provider, retry_base_delay=0).text("hi"))


def test_gemini_blocked_prompt_raises():
    provider = make_gemini([httpx.Response(200, json={"promptFeedback": {"blockReason": "SAFETY"}})])
    with pytest.raises(LLMError, match="no candidates"):
        asyncio.run(LLM(provider).text("hi"))


def test_gemini_requires_key():
    with pytest.raises(LLMError, match="GEMINI_API_KEY"):
        GeminiProvider(api_key="", model="m")


def test_ollama_provider():
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(
            200,
            json={"message": {"content": '{"scheme_name": "B", "max_income": 2}'}, "prompt_eval_count": 7, "eval_count": 3},
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OllamaProvider("http://localhost:11434/", "llama-test", client=client)
    result = asyncio.run(LLM(provider).structured("extract", Pick))

    assert result.scheme_name == "B"
    assert str(seen[0].url) == "http://localhost:11434/api/chat"
    assert json.loads(seen[0].content)["format"] == "json"


def test_thinking_tokens_recorded():
    reply = gemini_reply("hi")
    reply["usageMetadata"]["thoughtsTokenCount"] = 900
    bus = EventBus()
    asyncio.run(LLM(make_gemini([httpx.Response(200, json=reply)]), events=bus).text("hi"))
    assert bus.events[-1].payload["thinking_tokens"] == 900


@pytest.fixture
def gemini_env(monkeypatch):
    # Set every variable so the real .env (loaded by from_env) can't leak in;
    # load_dotenv never overrides variables that are already set.
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL_FAST", "fast-model")
    monkeypatch.setenv("GEMINI_MODEL_SMART", "smart-model")
    monkeypatch.setenv("LLM_MAX_CONCURRENCY", "2")


def test_from_env_picks_model_per_tier(gemini_env):
    assert from_env().provider.model == "fast-model"
    assert from_env(tier=Tier.FAST).provider.model == "fast-model"
    assert from_env(tier="smart").provider.model == "smart-model"


def test_from_env_tier_defaults(gemini_env, monkeypatch):
    monkeypatch.delenv("GEMINI_MODEL_FAST")
    monkeypatch.setattr("dotenv.load_dotenv", lambda *a, **k: False)
    provider = from_env(tier=Tier.FAST).provider
    assert isinstance(provider, FallbackProvider)
    assert [p.model for p in provider.providers] == DEFAULT_GEMINI_MODELS[Tier.FAST].split(",")


def quota_429(retry: str) -> httpx.Response:
    return httpx.Response(429, json={"error": {"status": "RESOURCE_EXHAUSTED", "details": [{"retryDelay": retry}]}})


def test_fallback_skips_exhausted_model_and_remembers():
    calls = []

    def handler(request):
        model = request.url.path.split("/models/")[1].split(":")[0]
        calls.append(model)
        if model == "a":
            return quota_429("58859s")
        return httpx.Response(200, json=gemini_reply(f"from {model}"))

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    chain = FallbackProvider([GeminiProvider("k", "a", client), GeminiProvider("k", "b", client)])
    llm = LLM(chain, retry_base_delay=0)
    assert asyncio.run(llm.text("hi")) == "from b"
    assert asyncio.run(llm.text("hi")) == "from b"
    assert calls == ["a", "b", "b"]  # "a" not retried once known exhausted


def test_short_rate_limit_waits_and_retries_same_model():
    queue = [quota_429("0s"), httpx.Response(200, json=gemini_reply("ok"))]
    client = httpx.AsyncClient(transport=httpx.MockTransport(lambda r: queue.pop(0)))
    assert asyncio.run(LLM(GeminiProvider("k", "a", client), retry_base_delay=0).text("hi")) == "ok"


def test_long_quota_wait_on_single_model_fails_fast():
    client = httpx.AsyncClient(transport=httpx.MockTransport(lambda r: quota_429("3600s")))
    with pytest.raises(LLMError, match="quota used up"):
        asyncio.run(LLM(GeminiProvider("k", "a", client), retry_base_delay=0).text("hi"))


def test_all_models_exhausted():
    client = httpx.AsyncClient(transport=httpx.MockTransport(lambda r: quota_429("3600s")))
    chain = FallbackProvider([GeminiProvider("k", "a", client), GeminiProvider("k", "b", client)])
    llm = LLM(chain, retry_base_delay=0)
    with pytest.raises(LLMError):
        asyncio.run(llm.text("hi"))
    with pytest.raises(LLMError, match="every configured model"):
        asyncio.run(llm.text("hi"))


def test_from_env_rejects_unknown_tier(gemini_env):
    with pytest.raises(ValueError):
        from_env(tier="medium")


def test_from_env_ollama_tier_override(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    monkeypatch.setenv("OLLAMA_MODEL", "base-model")
    monkeypatch.setenv("OLLAMA_MODEL_SMART", "big-model")
    monkeypatch.setenv("OLLAMA_MODEL_FAST", "")
    assert from_env(tier=Tier.SMART).provider.model == "big-model"
    assert from_env(tier=Tier.FAST).provider.model == "base-model"


def test_strip_code_fences():
    assert strip_code_fences('```json\n{"a": 1}\n```') == '{"a": 1}'
    assert strip_code_fences('  {"a": 1} ') == '{"a": 1}'
