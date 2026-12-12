import pytest

from core.events import EventBus, EventType, load_events


def test_emit_records_in_order_and_notifies_listeners():
    bus = EventBus(run_id="r1")
    seen = []
    unsubscribe = bus.subscribe(seen.append)

    bus.emit(EventType.RUN_STARTED, query="fees help")
    bus.emit(EventType.MESSAGE, agent="intake", text="Which state?")
    unsubscribe()
    bus.emit(EventType.RUN_FINISHED)

    assert [e.type for e in bus.events] == [EventType.RUN_STARTED, EventType.MESSAGE, EventType.RUN_FINISHED]
    assert len(seen) == 2
    assert all(e.run_id == "r1" for e in bus.events)
    assert bus.events[0].payload == {"query": "fees help"}


def test_agent_span_success_records_duration_and_result():
    bus = EventBus()
    with bus.agent_span("eligibility:x", parent="orchestrator", scheme_id="x") as out:
        out["status"] = "eligible"

    started, finished = bus.events
    assert started.type == EventType.AGENT_STARTED
    assert started.parent == "orchestrator"
    assert finished.type == EventType.AGENT_FINISHED
    assert finished.payload["status"] == "eligible"
    assert finished.payload["duration_ms"] >= 0


def test_agent_span_failure_emits_failed_and_reraises():
    bus = EventBus()
    with pytest.raises(ValueError):
        with bus.agent_span("searcher"):
            raise ValueError("boom")

    assert bus.events[-1].type == EventType.AGENT_FAILED
    assert "boom" in bus.events[-1].payload["error"]


def test_jsonl_sink_round_trips(tmp_path):
    path = tmp_path / "runs" / "r2.jsonl"
    bus = EventBus(run_id="r2", sink_path=path)
    bus.emit(EventType.RUN_STARTED)
    with bus.agent_span("intake"):
        pass

    replayed = load_events(path)
    assert [e.model_dump() for e in replayed] == [e.model_dump() for e in bus.events]
