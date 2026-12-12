import asyncio
import json
from pathlib import Path

import pytest

from core.events import EventBus, EventType
from core.llm import LLM, LLMError, LLMResponse
from core.schemas import Scheme
from engine.catalog import Catalog
from engine.orchestrator import Orchestrator, Session

FIXTURE = Path(__file__).parent / "fixtures" / "sample_scheme.json"


def catalog() -> Catalog:
    data = json.loads(FIXTURE.read_text())
    data["department"] = "Backward Classes Welfare Department"
    return Catalog([Scheme.model_validate(data)])


class ScriptedProvider:
    """Answers by which agent is asking (recognised from the prompt)."""

    model = "fake"

    def __init__(self, intake: dict, reply: str = "You appear to qualify for 1 scheme.", fail_intake: bool = False):
        self.intake, self.reply, self.fail_intake = intake, reply, fail_intake
        self.calls: list[str] = []

    async def complete(self, prompt, *, system, json_mode):
        if "intake step" in (system or ""):
            self.calls.append("intake")
            if self.fail_intake:
                raise LLMError("rate limited")
            return LLMResponse(text=json.dumps(self.intake), model=self.model)
        if "check scholarship conditions" in (system or ""):
            self.calls.append("judge")
            key = prompt.split("Conditions (key: condition):\n")[1].split(":")[0]
            return LLMResponse(text=json.dumps({"judgements": [{"key": key, "status": "unknown"}]}), model=self.model)
        self.calls.append("writer")
        return LLMResponse(text=self.reply, model=self.model)


def run(orch, session, **kw):
    bus = EventBus()
    return asyncio.run(orch.run_turn(session, bus, **kw)), bus


def test_text_turn_extracts_profile_and_finds_scheme():
    provider = ScriptedProvider({
        "profile_update": {"state_of_domicile": "karnataka", "education_level": "ug", "karnataka_category": "cat_1",
                           "annual_family_income": {"low": 120000, "high": 120000}},
        "intent": "need", "language": "en", "need": "fees", "focus": ["fees"],
    })
    orch = Orchestrator(catalog(), LLM(provider))
    result, bus = run(orch, Session(), message="I'm in BCom, Category 1, family income 1.2 lakh, need fee help")

    assert [c.id for c in result.eligible] == ["test-post-matric-example"]
    assert result.reply == "You appear to qualify for 1 scheme."
    assert not result.reply_from_template
    assert provider.calls == ["intake", "judge", "writer"]
    agents = [e.agent for e in bus.events if e.type == EventType.AGENT_STARTED]
    assert agents[:2] == ["intake", "orchestrator"]
    assert "check:test-post-matric-example" in agents
    assert {"clarifier", "ranker", "documents", "writer", "verifier"} <= set(agents)
    # every check node hangs off a searcher, so the UI can draw the edges
    check = next(e for e in bus.events if e.agent == "check:test-post-matric-example")
    assert check.parent == "search:caste_welfare"


def test_button_answers_need_no_llm():
    orch = Orchestrator(catalog(), llm=None)
    s = Session()
    result, _ = run(orch, s, answers={"education_level": "ug", "karnataka_category": "cat_2a"})
    assert result.almost and result.almost[0].missing == ["annual_family_income", "state_of_domicile"]
    assert result.questions[0].field in ("annual_family_income", "state_of_domicile")
    assert result.reply_from_template


def test_writer_inventing_numbers_falls_back_to_template():
    provider = ScriptedProvider(
        {"profile_update": {"state_of_domicile": "karnataka", "education_level": "ug", "karnataka_category": "cat_1",
                            "annual_family_income": {"low": 0, "high": 100000}}, "intent": "discovery", "language": "en"},
        reply="You will get ₹48,000 a year!",
    )
    result, bus = run(Orchestrator(catalog(), LLM(provider)), Session(), message="what can I get")
    assert result.reply_from_template
    assert "48" not in result.reply
    verifier = next(e for e in bus.events if e.agent == "verifier" and e.type == EventType.AGENT_FINISHED)
    assert any("48" in p for p in verifier.payload["problems"])


def test_intake_failure_degrades_gracefully():
    provider = ScriptedProvider({}, fail_intake=True)
    result, bus = run(Orchestrator(catalog(), LLM(provider, retry_base_delay=0)), Session(), message="hello")
    assert result.questions  # still asks the first questions
    intake = next(e for e in bus.events if e.agent == "intake" and e.type == EventType.AGENT_FINISHED)
    assert "rate limited" in intake.payload["error"]


def test_standard_checks_combined_then_split():
    orch = Orchestrator(catalog(), llm=None)
    s = Session()
    r, _ = run(orch, s, answers={"education_level": "ug", "karnataka_category": "cat_1", "state_of_domicile": "karnataka",
                                 "annual_family_income": "100001-250000"})
    assert [q.field for q in r.questions] == []  # fixture has no standard-check rules; eligible
    assert r.eligible


def test_specific_scheme_lookup_skips_searchers():
    provider = ScriptedProvider({"profile_update": {}, "intent": "specific_scheme", "language": "en", "scheme_query": "test fixture"})
    result, bus = run(Orchestrator(catalog(), LLM(provider)), Session(), message="am I eligible for the test fixture scheme?")
    assert not any(e.agent and e.agent.startswith("search:") for e in bus.events)
    assert result.almost or result.eligible


def test_kannada_message_sets_language():
    provider = ScriptedProvider({"profile_update": {}, "intent": "discovery", "language": "en"}, reply="ನಮಸ್ಕಾರ")
    result, _ = run(Orchestrator(catalog(), LLM(provider)), Session(), message="ನನಗೆ ವಿದ್ಯಾರ್ಥಿವೇತನ ಬೇಕು")
    assert result.language == "kn"


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("YM_DISABLE_LLM", "1")
    from fastapi.testclient import TestClient

    import api.main as main

    monkeypatch.setattr(main, "default_catalog", catalog)
    return TestClient(main.app)


def test_api_streams_agent_events_then_result(client):
    sid = client.post("/api/session", json={"language": "en"}).json()["session_id"]
    with client.stream("POST", "/api/turn", json={"session_id": sid, "answers": {"education_level": "ug"}}) as r:
        body = "".join(r.iter_text())
    events = [line.split(": ", 1)[1] for line in body.splitlines() if line.startswith("event: ")]
    assert events[0] == "agent" and events[-1] == "result"
    result = json.loads(body.strip().split("data: ")[-1])
    assert result["session_id"] == sid and result["questions"]


def test_api_rejects_unknown_session_and_empty_turn(client):
    assert client.post("/api/turn", json={"session_id": "nope", "message": "hi"}).status_code == 404
    sid = client.post("/api/session", json={}).json()["session_id"]
    assert client.post("/api/turn", json={"session_id": sid}).status_code == 400


def test_blocking_condition_judged_from_users_words():
    from core.schemas import FuzzyCriterion
    data = json.loads(FIXTURE.read_text())
    data["department"] = "Backward Classes Welfare Department"
    data["fuzzy_criteria"] = [{"description": "Child of HIV-affected parents", "source_text": "x", "blocking": True}]
    cat = Catalog([Scheme.model_validate(data)])
    profile = {"state_of_domicile": "karnataka", "education_level": "ug", "karnataka_category": "cat_1",
               "annual_family_income": {"low": 120000, "high": 120000}}

    class Confirms(ScriptedProvider):
        async def complete(self, prompt, *, system, json_mode):
            if "check scholarship conditions" in (system or ""):
                self.calls.append("judge")
                key = prompt.split("Conditions (key: condition):\n")[1].split(":")[0]
                return LLMResponse(text=json.dumps({"judgements": [{"key": key, "status": "pass"}]}), model=self.model)
            return await super().complete(prompt, system=system, json_mode=json_mode)

    # buttons only: nothing to judge from, so it stays needs_info and no model call is made
    held, _ = run(Orchestrator(cat, llm=None), Session(), answers={"education_level": "ug", "karnataka_category": "cat_1"})
    assert not held.eligible

    provider = Confirms({"profile_update": profile, "intent": "need", "language": "en"})
    result, _ = run(Orchestrator(cat, LLM(provider)), Session(), message="BCom, Cat 1, 1.2 lakh, my father has HIV")
    assert [c.id for c in result.eligible] == ["test-post-matric-example"]
    assert "judge" in provider.calls
