# Yojana Mitra · ಯೋಜನಾ ಮಿತ್ರ

A bilingual (English / Kannada) chat assistant that helps Karnataka students
and parents find the government scholarships they can claim. It quotes the
official rule behind every answer and lists the documents to keep ready.
While it works, you can watch the multi-agent pipeline run live.

**Unofficial.** Not affiliated with the Government of Karnataka or the State
Scholarship Portal (SSP). Always confirm on [ssp.karnataka.gov.in](https://ssp.karnataka.gov.in)
before applying.

## Run it

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
cp .env.example .env              # add a free Gemini key: https://aistudio.google.com/apikey
.venv/bin/uvicorn api.main:app --port 8000
```

Open http://localhost:8000, or http://localhost:8000/#example to watch an
example student go through it.

To run with no model and no key, set `YM_DISABLE_LLM=1`. The answer buttons,
rule checks, results, documents and agent graph all still work. Only typing
in your own words needs the model.

```bash
YM_DISABLE_LLM=1 .venv/bin/uvicorn api.main:app --port 8000
```

Tests and the eval:

```bash
.venv/bin/python -m pytest
.venv/bin/python -m eval.run_eval
```

## What happens in one turn

```
you ──► intake ──► planner ─┬─► searcher: caste & community welfare ─► checker × n ─┐
        (model:   (code)    ├─► searcher: professional courses      ─► checker × n ─┤
        reads the           ├─► searcher: merit & girl students     ─► checker × n ─┤
        message)            ├─► searcher: parent's occupation       ─► checker × n ─┼─► condition judge (model)
                            ├─► searcher: disability                ─► checker × n ─┤         │
                            └─► searcher: school programmes         ─► checker × n ─┘         ▼
                                                     verifier ◄── writer ◄── documents ◄── ranker ◄── clarifier
```

- **Intake** (fast model) turns a free-text message into profile facts. Answer
  buttons skip it.
- **Planner** picks which of the 6 searchers to run, or which schemes to
  re-check after a new answer.
- **Searchers** pre-filter their group. **Checkers** (one per scheme, in
  parallel) run the official rules as plain code. The rule check never calls a
  model.
- **Condition judge** (fast model, one batched call) handles conditions that
  only the student's own words can settle, such as "parent is a registered
  construction worker".
- **Clarifier** picks the 3 questions that would settle the most schemes.
  **Ranker** orders the results. **Documents** builds the checklist.
- **Writer** writes the reply (the model for typed messages, a fixed template
  for button answers). **Verifier** checks the reply against the facts and
  falls back to the template if it invents anything.

Every step emits events. `POST /api/turn` streams them as server-sent events,
and the UI stitches the graph from them as they arrive.

## Rules that keep it honest

- **Official sources only.** Rules, deadlines and links come from `*.gov.in`
  / `*.nic.in`, and the code rejects any other URL (`core/schemas.py`,
  `ingest/sources.py`).
- **Every rule quotes its source text.** The cards show the quote.
- **Unknown is never "no", and never "yes".** A scheme is `eligible` only if
  every rule passes. Any failure makes it `not_eligible`; anything unknown
  makes it `needs_info`.
- **Membership conditions with no profile field block.** HIV/leprosy-affected
  family, Sainik school, EWS and similar stay at `needs_info` until the
  student confirms them. Extraction adds a guard rule from the scheme name.
  This fixed a real bug where a Category 2A degree student was shown as
  eligible for the HIV/leprosy and disability schemes.
- **Extraction only tightens.** A rule whose quote isn't found in the official
  text becomes a "check this yourself" condition. It is never dropped.
- **No names or ID numbers** are ever asked for or stored. Sessions live in
  memory for 2 hours.

## Data

`python -m ingest.ssp` fetches the SSP scheme list and each scheme's
eligibility table, in English and Kannada, into `data/raw/ssp/`. Then
`python -m ingest.extract` converts each table into rules with the smart-tier
model, validates them, and writes `data/schemes/*.json`. A report is written
to `data/extraction_report.json`.

**44 of the 54 schemes listed on SSP are covered.**

- **2 publish no eligibility table:**
  - Scholarship for Children of Taxi Drivers
  - Kittur Rani Chennamma Puraskara
- **8 pre-matric schemes failed because the free model quota ran out:**
  - Junior Technical Schools fee reimbursement
  - NT/SNT pre-matric
  - Differently-abled pre-matric
  - Construction workers' children (pre-matric)
  - Sainik School allowance
  - Minority pre-matric (classes 1–8)
  - Samagra Shikshana inclusive-education allowances
  - Sanskrit studies (classes 9–10)

When the quota resets (daily), extract the missing schemes:

```bash
.venv/bin/python -m ingest.extract --only 1-102 1-12 1-135 1-187 1-352 1-402 1-555 1-571
.venv/bin/python -m eval.run_eval
```

## Eval

`eval/cases.json` holds 32 students with 58 labels across 17 schemes. Each
label quotes the official SSP eligibility row it comes from, not the
extracted rules, so the eval checks the extraction and the checker together.
`python -m eval.run_eval` reports:

| | Result |
|---|---|
| Wrong "you qualify" | **0** |
| Wrongly ruled out | **0** |
| Exact | 58 / 58 |
| Missing-fact flips: remove one fact at a time; a missing fact must never flip an answer to the wrong side | 0 / 1,198 |

The eval also runs as a test (`tests/test_eval.py`). When one rule was broken
on purpose (the income limit removed from one scheme), it caught 3 wrong
"eligible" answers.

**Limits of this eval:**

- Claude wrote the labels and no person has checked them yet.
- The profiles are complete, so the questions the system asks are not
  measured.
- It covers 17 of the 44 schemes.
- It exercises the rule path only. Free-text intake and the condition judge
  call the model and are not scored here.

## Models and cost

The project runs on the free Gemini tier. `.env` takes comma-separated model
lists per tier, and `core/llm.py` moves to the next model when one runs out of
quota.

- **FAST** is used for live turns. A typed message costs about 3 calls
  (intake, judge, writer). Button answers cost 0.
- **SMART** is used only for offline extraction.

Free keys allow about 20 requests per model per day. Ollama works as a local
alternative (`LLM_PROVIDER=ollama`).

## Layout

| Path | What it is |
|---|---|
| `core/` | Schemas (profile, scheme, rule, verdict), model client with fallback, event bus |
| `ingest/` | SSP fetcher (polite, cached), rule extraction and validation |
| `data/` | Raw official pages, extracted schemes, extraction report |
| `engine/` | Rule checker, catalog, questions, orchestrator |
| `agents/` | Intake, condition judge, searchers/checkers/clarifier/ranker/documents, writer + verifier |
| `api/main.py` | FastAPI: sessions, SSE turns, scheme lookup, static UI |
| `web/` | The UI: plain HTML/CSS/JS, no build step, self-hosted Anek Kannada |
| `eval/` | Labelled students and the eval runner |
| `PRODUCT.md`, `DESIGN.md` | Product and design records |

## Known limits

- These are the official rules as the portal lists them. The departments
  decide the final result.
- No person has checked the extracted rules. Each card says so.
- Deadlines are as published on SSP. Many say "Date not published".
- Typing in your own words needs model quota. When the quota runs out, the
  answer buttons still work.
