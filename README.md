# Scheme Finder

A multi-agent assistant that helps people in Karnataka find the government
scholarships they qualify for, explains why with the rule quoted, and lists
the documents and steps to apply. Unofficial; not affiliated with any
government body.

**Scope v1:** central + Karnataka scholarships.

## Data policy: official sources only

Rules, amounts, deadlines and links come only from government domains
(`*.gov.in`, `*.nic.in`). `Scheme` rejects any other `source_urls` or
`apply_url`. Aggregator sites may help find a scheme's name; the facts are
then taken from the official page. Sources are listed in `ingest/sources.py`.

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
cp .env.example .env    # then add your Gemini key
.venv/bin/python -m pytest
.venv/bin/python scripts/smoke_llm.py
```

## Layout

| Path | What it is |
|---|---|
| `core/schemas.py` | Profile, Scheme, Criterion, SchemeVerdict |
| `core/llm.py` | Gemini / Ollama wrapper: validated JSON output, retries, rate cap, events. Two tiers: `fast` for live agents, `smart` for offline extraction |
| `scripts/list_models.py` | Lists the Gemini models your key can use |
| `core/events.py` | Event bus: drives the live graph, run logs and replay |
| `ingest/sources.py` | Allowed official sources |
| `ingest/` | (day 2–4) fetch pages, extract rules, validate |
| `engine/` | (day 5) pure-code rule checker, then the executor |
| `agents/` | (week 2) intake, orchestrator, searchers, eligibility, clarifier, ranker, documents, writer, verifier |
| `eval/` | (day 6) labeled test profiles and the eval runner |

## Key rules in the code

- Profile fields default to `None` = unknown. Unknown is never treated as no.
- Income is a range (`IncomeRange`), because users pick brackets.
- Every `Criterion` quotes its source text.
- A verdict is `eligible` only if every rule passes. Any failure means
  `not_eligible`; anything unknown means `needs_info`.
- No names or ID numbers in `Profile` (it forbids extra fields).
