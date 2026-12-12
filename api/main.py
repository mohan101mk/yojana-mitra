"""HTTP API + static UI.

    uvicorn api.main:app --reload

POST /api/turn streams Server-Sent Events while the agents run:
    event: agent   data: <Event JSON>        (one per agent start/finish/LLM call)
    event: result  data: <TurnResult JSON>   (last)
Sessions live in memory only and expire after 2 hours. Nothing about the
user is written to disk.
"""

from __future__ import annotations

import asyncio
import json
import os
import time
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from core.events import Event, EventBus
from core.llm import LLM, LLMError, Tier, from_env
from engine.catalog import SEARCH_GROUPS, default_catalog, group_of
from engine.orchestrator import Orchestrator, Session
from engine.questions import FIELD_LABELS, QUESTIONS

ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT / "web"
SESSION_TTL = 2 * 60 * 60
MAX_SESSIONS = 2000
MAX_TURNS_PER_SESSION = 60

app = FastAPI(title="Yojana Mitra", docs_url="/api/docs", openapi_url="/api/openapi.json")
_sessions: dict[str, Session] = {}
_turns: dict[str, int] = {}


def _llm(bus: EventBus) -> LLM | None:
    if os.getenv("YM_DISABLE_LLM") == "1":
        return None
    try:
        return from_env(events=bus, tier=Tier.FAST)
    except LLMError:
        return None  # no key configured: buttons + templates still work


def _gc() -> None:
    now = time.time()
    for sid in [sid for sid, s in _sessions.items() if now - s.updated > SESSION_TTL]:
        _sessions.pop(sid, None)
        _turns.pop(sid, None)
    while len(_sessions) > MAX_SESSIONS:
        oldest = min(_sessions.values(), key=lambda s: s.updated)
        _sessions.pop(oldest.id, None)


class SessionIn(BaseModel):
    language: str = "en"


class TurnIn(BaseModel):
    session_id: str
    message: str | None = None
    answers: dict[str, Any] | None = None
    language: str | None = None


@app.post("/api/session")
def new_session(body: SessionIn) -> dict:
    _gc()
    s = Session(language=body.language if body.language in ("en", "kn") else "en")
    _sessions[s.id] = s
    return {"session_id": s.id, "language": s.language, "schemes": len(default_catalog().schemes)}


@app.post("/api/turn")
async def turn(body: TurnIn) -> StreamingResponse:
    session = _sessions.get(body.session_id)
    if session is None:
        raise HTTPException(404, "session expired; start a new one")
    if not (body.message and body.message.strip()) and not body.answers:
        raise HTTPException(400, "send a message or answers")
    if body.message and len(body.message) > 2000:
        raise HTTPException(413, "message too long")
    _turns[session.id] = _turns.get(session.id, 0) + 1
    if _turns[session.id] > MAX_TURNS_PER_SESSION:
        raise HTTPException(429, "too many turns in this session; start a new one")

    bus = EventBus()
    queue: asyncio.Queue[Event | None] = asyncio.Queue()
    bus.subscribe(queue.put_nowait)
    orch = Orchestrator(default_catalog(), _llm(bus))

    async def run() -> Any:
        try:
            return await orch.run_turn(session, bus, message=body.message, answers=body.answers, language=body.language)
        finally:
            queue.put_nowait(None)

    async def stream():
        task = asyncio.create_task(run())
        while True:
            ev = await queue.get()
            if ev is None:
                break
            yield f"event: agent\ndata: {ev.model_dump_json()}\n\n"
        try:
            result = await task
            yield f"event: result\ndata: {result.model_dump_json()}\n\n"
        except Exception as exc:  # never leave the client hanging
            yield f"event: error\ndata: {json.dumps({'error': type(exc).__name__})}\n\n"

    return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.get("/api/schemes")
def schemes() -> list[dict]:
    return [
        {"id": s.id, "name": s.name, "name_kn": s.name_kn, "department": s.department, "department_kn": s.department_kn,
         "group": group_of(s), "study_level": s.study_level, "benefit": s.benefit, "benefit_kn": s.benefit_kn,
         "deadline": s.deadline, "summary": s.summary, "summary_kn": s.summary_kn}
        for s in default_catalog().schemes
    ]


@app.get("/api/schemes/{scheme_id}")
def scheme(scheme_id: str) -> dict:
    s = default_catalog().by_id.get(scheme_id)
    if s is None:
        raise HTTPException(404, "no such scheme")
    return s.model_dump(mode="json")


@app.get("/api/meta")
def meta() -> dict:
    return {
        "groups": SEARCH_GROUPS,
        "questions": {k: q.model_dump() for k, q in QUESTIONS.items()},
        "field_labels": {k: {"en": en, "kn": kn} for k, (en, kn) in FIELD_LABELS.items()},
        "schemes": len(default_catalog().schemes),
        "llm": os.getenv("YM_DISABLE_LLM") != "1" and bool(os.getenv("GEMINI_API_KEY") or os.getenv("LLM_PROVIDER") == "ollama"),
    }


@app.get("/api/health")
def health() -> dict:
    return {"ok": True, "schemes": len(default_catalog().schemes)}


if (WEB_DIR / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=WEB_DIR / "assets"), name="assets")


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    if not (WEB_DIR / "index.html").exists():
        raise HTTPException(404, "web/index.html is missing")
    return FileResponse(WEB_DIR / "index.html", headers={"Cache-Control": "no-cache"})
