"""Day-1 check: does a real model call come back as a parsed Pydantic object?

    python scripts/smoke_llm.py

Needs .env with LLM_PROVIDER and a key (or a running Ollama).
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pydantic import BaseModel  # noqa: E402

from core.events import EventBus  # noqa: E402
from core.llm import Tier, from_env  # noqa: E402

# Made-up text for the test only. It is not a real scheme.
SAMPLE = (
    "Example Scholarship (test text, not a real scheme): open to students of "
    "Karnataka studying in PUC or degree courses whose annual family income "
    "is below Rs 2,00,000. Documents: income certificate, marks card."
)


class Extracted(BaseModel):
    scheme_name: str
    education_levels: list[str]
    max_annual_income_inr: int
    documents: list[str]


async def main() -> None:
    for tier in Tier:
        bus = EventBus()
        llm = from_env(events=bus, tier=tier)
        result = await llm.structured(
            f"Extract the scheme details from this text:\n\n{SAMPLE}",
            Extracted,
            agent=f"smoke-test:{tier.value}",
        )
        call = bus.events[-1].payload
        print(f"== {tier.value} tier: {call['model']}")
        print(result.model_dump_json(indent=2))
        print(
            f"tokens in/out/thinking={call['input_tokens']}/{call['output_tokens']}/{call['thinking_tokens']} "
            f"latency={call['latency_ms']}ms\n"
        )


if __name__ == "__main__":
    asyncio.run(main())
