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


def quota_retry_seconds(exc: httpx.HTTPStatusError) -> float | None:
    """For a 429, how long the provider says to wait (None if it doesn't say)."""
    if exc.response.status_code != 429:
        return None
    try:
        error = exc.response.json().get("error", {})
    except ValueError:
        return None
    details = error.get("details", []) if isinstance(error, dict) else []
    for d in details if isinstance(details, list) else []:
        if not isinstance(d, dict):
            continue
        delay = d.get("retryDelay")
        if isinstance(delay, str) and delay.endswith("s"):
            try:
                return float(delay[:-1])
            except ValueError:
                return None
    return None


class FallbackProvider:
    """Tries models in order. A model whose daily quota is used up (a 429 that
    asks to wait more than `exhausted_after` seconds) is skipped until the
    wait is over. Free tiers give each model its own quota, so a list of
    models gives far more requests per day than one."""

    def __init__(self, providers: list[Provider], exhausted_after: float = 120, clock=time.monotonic) -> None:
        if not providers:
            raise LLMError("FallbackProvider needs at least one provider")
        self.providers = providers
        self.exhausted_after = exhausted_after
        self._clock = clock
        self._exhausted_until: dict[str, float] = {}

    @property
    def model(self) -> str:
        return self._available()[0].model if self._available() else self.providers[0].model

    def _available(self) -> list[Provider]:
        now = self._clock()
        return [p for p in self.providers if self._exhausted_until.get(p.model, 0) <= now]

    async def complete(self, prompt: str, *, system: str | None, json_mode: bool) -> LLMResponse:
        available = self._available()
        if not available:
            raise LLMError("every configured model has used up its quota; try again later")
        last: httpx.HTTPStatusError | None = None
        for p in available:
            try:
                return await p.complete(prompt, system=system, json_mode=json_mode)
            except httpx.HTTPStatusError as exc:
                wait = quota_retry_seconds(exc)
                if exc.response.status_code == 429 and (wait is None or wait > self.exhausted_after):
                    self._exhausted_until[p.model] = self._clock() + (wait or 3600)
                    last = exc
                    continue
                if exc.response.status_code == 404:  # model retired: never try it again this run
                    self._exhausted_until[p.model] = float("inf")
                    last = exc
                    continue
                raise
        assert last is not None
        raise last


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
                    wait = quota_retry_seconds(exc)
                    if status == 429 and wait is not None and wait > 60:
                        raise LLMError(f"{self.provider.model} quota used up; retry in {wait:.0f}s") from exc
                    if status in RETRYABLE_STATUS and attempt < self.max_retries:
                        await asyncio.sleep(wait if wait is not None else self.retry_base_delay * 2**attempt)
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


DEFAULT_GEMINI_MODELS = {
    Tier.FAST: "gemini-3.5-flash-lite,gemini-3.1-flash-lite,gemini-3-flash-preview",
    Tier.SMART: "gemini-3.8-flash,gemini-3.7-flash,gemini-3.6-flash,gemini-3.5-flash,gemini-3-flash-preview",
}

# One provider chain per configuration, shared across turns so a model whose
# quota ran out stays skipped.
_PROVIDERS: dict[tuple, Provider] = {}


def from_env(events: EventBus | None = None, tier: Tier | str = Tier.FAST) -> LLM:
    """Build the LLM for a tier from .env settings. GEMINI_MODEL_FAST /
    GEMINI_MODEL_SMART may list several models, comma-separated: they're tried
    in order as each one's free quota runs out."""
    from dotenv import load_dotenv

    load_dotenv()
    tier = Tier(tier)
    suffix = tier.value.upper()
    provider_name = os.getenv("LLM_PROVIDER", "gemini").lower()
    if provider_name == "gemini":
        api_key = os.getenv("GEMINI_API_KEY", "")
        models = [m.strip() for m in (os.getenv(f"GEMINI_MODEL_{suffix}") or DEFAULT_GEMINI_MODELS[tier]).split(",") if m.strip()]
        key = ("gemini", api_key, tuple(models))
        if key not in _PROVIDERS:
            chain = [GeminiProvider(api_key=api_key, model=m) for m in models]
            _PROVIDERS[key] = chain[0] if len(chain) == 1 else FallbackProvider(chain)
        provider: Provider = _PROVIDERS[key]
    elif provider_name == "ollama":
        provider = OllamaProvider(
            base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            model=os.getenv(f"OLLAMA_MODEL_{suffix}") or os.getenv("OLLAMA_MODEL", "llama3.1:8b"),
        )
    else:
        raise LLMError(f"Unknown LLM_PROVIDER {provider_name!r}; use gemini or ollama")
    return LLM(provider, events=events, max_concurrency=int(os.getenv("LLM_MAX_CONCURRENCY", "4")))
