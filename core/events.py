"""Event system. Every agent reports what it does here; the live graph UI,
the saved run log and the eval all read the same events.

    bus = EventBus(run_id="r1", sink_path=Path("runs/r1.jsonl"))
    with bus.agent_span("eligibility:post-matric-sc", parent="orchestrator"):
        ...
"""

from __future__ import annotations

import threading
import time
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class EventType(str, Enum):
    RUN_STARTED = "run_started"
    RUN_FINISHED = "run_finished"
    AGENT_STARTED = "agent_started"
    AGENT_FINISHED = "agent_finished"
    AGENT_FAILED = "agent_failed"
    LLM_CALL = "llm_call"
    TOOL_CALL = "tool_call"
    MESSAGE = "message"


class Event(BaseModel):
    id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    run_id: str
    ts: datetime = Field(default_factory=lambda: datetime.now(UTC))
    type: EventType
    agent: str | None = None
    parent: str | None = Field(default=None, description="Agent that started this one: an edge in the graph")
    payload: dict[str, Any] = Field(default_factory=dict)


Listener = Callable[[Event], None]


class EventBus:
    """Collects a run's events in order, writes them to a JSONL file if given
    one, and forwards each to listeners (later: the SSE stream to the UI)."""

    def __init__(self, run_id: str | None = None, sink_path: Path | None = None) -> None:
        self.run_id = run_id or uuid.uuid4().hex[:12]
        self.sink_path = sink_path
        self._events: list[Event] = []
        self._listeners: list[Listener] = []
        self._lock = threading.Lock()
        if sink_path is not None:
            sink_path.parent.mkdir(parents=True, exist_ok=True)

    @property
    def events(self) -> list[Event]:
        with self._lock:
            return list(self._events)

    def subscribe(self, listener: Listener) -> Callable[[], None]:
        with self._lock:
            self._listeners.append(listener)

        def unsubscribe() -> None:
            with self._lock:
                if listener in self._listeners:
                    self._listeners.remove(listener)

        return unsubscribe

    def emit(
        self,
        type: EventType,
        agent: str | None = None,
        parent: str | None = None,
        **payload: Any,
    ) -> Event:
        event = Event(run_id=self.run_id, type=type, agent=agent, parent=parent, payload=payload)
        with self._lock:
            self._events.append(event)
            if self.sink_path is not None:
                with self.sink_path.open("a", encoding="utf-8") as f:
                    f.write(event.model_dump_json() + "\n")
            listeners = list(self._listeners)
        for listener in listeners:
            listener(event)
        return event

    @contextmanager
    def agent_span(self, agent: str, parent: str | None = None, **payload: Any) -> Iterator[dict[str, Any]]:
        """Emit started/finished (or failed) around an agent's work. Put
        anything the UI should show in the yielded dict; it goes into the
        finished event."""
        self.emit(EventType.AGENT_STARTED, agent=agent, parent=parent, **payload)
        result: dict[str, Any] = {}
        start = time.perf_counter()
        try:
            yield result
        except Exception as exc:
            self.emit(
                EventType.AGENT_FAILED,
                agent=agent,
                parent=parent,
                error=f"{type(exc).__name__}: {exc}",
                duration_ms=round((time.perf_counter() - start) * 1000, 1),
            )
            raise
        self.emit(
            EventType.AGENT_FINISHED,
            agent=agent,
            parent=parent,
            duration_ms=round((time.perf_counter() - start) * 1000, 1),
            **result,
        )


def load_events(path: Path) -> list[Event]:
    """Read a saved run back, for replay."""
    with path.open(encoding="utf-8") as f:
        return [Event.model_validate_json(line) for line in f if line.strip()]
