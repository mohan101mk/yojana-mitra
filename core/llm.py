"""One wrapper for every model call, so agents never touch a provider API.

    llm = from_env()
    verdict = await llm.structured(prompt, SomePydanticModel, agent="eligibility")

Handles: JSON output validated against a Pydantic model (with one repair
attempt), retries on rate limits and server errors, a concurrency cap for
free tiers, and an llm_call event per call (tokens, latency) for the UI.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import time
from enum import Enum
from typing import Protocol, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from core.events import EventBus, EventType

T = TypeVar("T", bound=BaseModel)

RETRYABLE_STATUS = {429, 500, 502, 503, 504}


class LLMError(RuntimeError):
    pass


class Usage(BaseModel):
    input_tokens: int = 0
    output_tokens: int = 0
    thinking_tokens: int = 0  # hidden reasoning; billed and slow, but not in the reply


class LLMResponse(BaseModel):
    text: str
    model: str
    usage: Usage = Usage()


class Provider(Protocol):
    model: str

    async def complete(self, prompt: str, *, system: str | None, json_mode: bool) -> LLMResponse: ...


# --------------------------------------------------------------------------
# Providers
# --------------------------------------------------------------------------


class GeminiProvider:
    """Google Gemini via the REST API (free tier from AI Studio)."""

    base_url = "https://generativelanguage.googleapis.com/v1beta"

    def __init__(self, api_key: str, model: str, client: httpx.AsyncClient | None = None) -> None:
        if not api_key:
            raise LLMError("GEMINI_API_KEY is empty. Put your key in .env (see .env.example).")
        self.api_key = api_key
        self.model = model
        self.client = client or httpx.AsyncClient(timeout=60)

    async def complete(self, prompt: str, *, system: str | None, json_mode: bool) -> LLMResponse:
        body: dict = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0},
        }
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}
        if json_mode:
            body["generationConfig"]["responseMimeType"] = "application/json"

        resp = await self.client.post(
            f"{self.base_url}/models/{self.model}:generateContent",
            headers={"x-goog-api-key": self.api_key},
            json=body,
        )
        resp.raise_for_status()
        data = resp.json()

        candidates = data.get("candidates") or []
        if not candidates:
            raise LLMError(f"Gemini returned no candidates: {data.get('promptFeedback')}")
        parts = candidates[0].get("content", {}).get("parts", [])
        text = "".join(p.get("text", "") for p in parts)
        meta = data.get("usageMetadata", {})
        return LLMResponse(
            text=text,
            model=self.model,
            usage=Usage(
                input_tokens=meta.get("promptTokenCount", 0),
                output_tokens=meta.get("candidatesTokenCount", 0),
                thinking_tokens=meta.get("thoughtsTokenCount", 0),
            ),
        )


class OllamaProvider:
    """A local model through Ollama. Free and private; weaker than Gemini."""

    def __init__(self, base_url: str, model: str, client: httpx.AsyncClient | None = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.client = client or httpx.AsyncClient(timeout=300)

    async def complete(self, prompt: str, *, system: str | None, json_mode: bool) -> LLMResponse:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        body: dict = {"model": self.model, "messages": messages, "stream": False, "options": {"temperature": 0}}
        if json_mode:
            body["format"] = "json"

        resp = await self.client.post(f"{self.base_url}/api/chat", json=body)
        resp.raise_for_status()
        data = resp.json()
        return LLMResponse(
            text=data.get("message", {}).get("content", ""),
            model=self.model,
            usage=Usage(
                input_tokens=data.get("prompt_eval_count", 0),
                output_tokens=data.get("eval_count", 0),
            ),
        )


# --------------------------------------------------------------------------
# The wrapper agents use
# --------------------------------------------------------------------------

_FENCE = re.compile(r"^\s*```(?:json)?\s*(.*?)\s*```\s*$", re.DOTALL)


def strip_code_fences(text: str) -> str:
    m = _FENCE.match(text)
    return m.group(1) if m else text.strip()


class LLM:
    def __init__(
        self,
        provider: Provider,
        events: EventBus | None = None,
        max_concurrency: int = 4,
        max_retries: int = 3,
        retry_base_delay: float = 2.0,
    ) -> None:
        self.provider = provider
        self.events = events
        self.max_retries = max_retries
        self.retry_base_delay = retry_base_delay
        self._semaphore = asyncio.Semaphore(max_concurrency)

    async def text(self, prompt: str, *, system: str | None = None, agent: str | None = None) -> str:
        resp = await self._call(prompt, system=system, json_mode=False, agent=agent)
        return resp.text

    async def structured(
        self,
        prompt: str,
        schema: type[T],
        *,
        system: str | None = None,
        agent: str | None = None,
    ) -> T:
        """Ask for JSON matching `schema`. If the reply doesn't validate, send
        the validation error back once and ask the model to fix it."""
        schema_json = json.dumps(schema.model_json_schema(), ensure_ascii=False)
        full_prompt = (
            f"{prompt}\n\nRespond with only a JSON object that matches this JSON Schema. "
            f"No prose, no code fences.\n{schema_json}"
        )
        last_error = ""
        for attempt in range(2):
            ask = full_prompt
            if attempt == 1:
                ask += (
                    f"\n\nYour previous reply was invalid:\n{last_error}\n"
                    "Return a corrected JSON object only."
                )
            resp = await self._call(ask, system=system, json_mode=True, agent=agent)
            try:
                return schema.model_validate_json(strip_code_fences(resp.text))
            except ValidationError as exc:
                last_error = str(exc)[:2000]
        raise LLMError(f"Model output did not match {schema.__name__} after a repair attempt: {last_error}")

    async def _call(self, prompt: str, *, system: str | None, json_mode: bool, agent: str | None) -> LLMResponse:
        async with self._semaphore:
            for attempt in range(self.max_retries + 1):
                start = time.perf_counter()
                try:
                    resp = await self.provider.complete(prompt, system=system, json_mode=json_mode)
                except httpx.HTTPStatusError as exc:
                    status = exc.response.status_code
                    if status in RETRYABLE_STATUS and attempt < self.max_retries:
                        await asyncio.sleep(self.retry_base_delay * 2**attempt)
                        continue
                    raise LLMError(f"{self.provider.model} returned HTTP {status}: {exc.response.text[:500]}") from exc
                except httpx.TransportError as exc:
                    if attempt < self.max_retries:
                        await asyncio.sleep(self.retry_base_delay * 2**attempt)
                        continue
                    raise LLMError(f"Could not reach {self.provider.model}: {exc}") from exc

                if self.events is not None:
                    self.events.emit(
                        EventType.LLM_CALL,
                        agent=agent,
                        model=resp.model,
                        input_tokens=resp.usage.input_tokens,
                        output_tokens=resp.usage.output_tokens,
                        thinking_tokens=resp.usage.thinking_tokens,
                        latency_ms=round((time.perf_counter() - start) * 1000, 1),
                        attempt=attempt,
                    )
                return resp
        raise LLMError("unreachable")  # pragma: no cover


class Tier(str, Enum):
    """Which model a job gets.

    FAST:  live agents a user is waiting on (intake, searchers, eligibility,
           clarifier, writer). Many calls per run, so latency matters most.
    SMART: offline work nobody waits on (extracting rules from scheme pages).
           Runs once per scheme, so accuracy matters most.
    """

    FAST = "fast"
    SMART = "smart"


DEFAULT_GEMINI_MODELS = {Tier.FAST: "gemini-3.5-flash-lite", Tier.SMART: "gemini-3.8-flash"}


def from_env(events: EventBus | None = None, tier: Tier | str = Tier.FAST) -> LLM:
    """Build the LLM for a tier from .env settings."""
    from dotenv import load_dotenv

    load_dotenv()
    tier = Tier(tier)
    suffix = tier.value.upper()
    provider_name = os.getenv("LLM_PROVIDER", "gemini").lower()
    if provider_name == "gemini":
        provider: Provider = GeminiProvider(
            api_key=os.getenv("GEMINI_API_KEY", ""),
            model=os.getenv(f"GEMINI_MODEL_{suffix}", DEFAULT_GEMINI_MODELS[tier]),
        )
    elif provider_name == "ollama":
        provider = OllamaProvider(
            base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            model=os.getenv(f"OLLAMA_MODEL_{suffix}") or os.getenv("OLLAMA_MODEL", "llama3.1:8b"),
        )
    else:
        raise LLMError(f"Unknown LLM_PROVIDER {provider_name!r}; use gemini or ollama")
    return LLM(provider, events=events, max_concurrency=int(os.getenv("LLM_MAX_CONCURRENCY", "4")))
