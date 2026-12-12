"""The orchestrator: runs one chat turn through every agent.

    intake ─► plan ─► searchers (parallel) ─► eligibility checkers (parallel)
          ─► condition judge ─► clarifier ─► ranker ─► documents ─► writer ─► verifier

Every step runs inside an agent_span, so the UI can draw the graph live from
the events. LLM failures never break a turn: intake falls back to "no new
facts", the judge to "unknown", the writer to a safe template.
"""

from __future__ import annotations

import asyncio
import time
import uuid
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from pydantic import BaseModel

from agents.fuzzy_judge import judge_conditions
from agents.intake import Intent, IntakeResult, run_intake
from agents.workers import check_scheme, clarify, collect_documents, implied_answers, rank, search_group
from agents.writer import template_reply, WriterFacts, write_reply
from core.events import EventBus, EventType
from core.llm import LLM, LLMError
from core.schemas import CriterionStatus, EligibilityStatus, Profile, Scheme, SchemeVerdict
from engine.catalog import SEARCH_GROUPS, Catalog, group_of
from engine.questions import QUESTIONS, Question, describe_profile, parse_answer


@dataclass
class Session:
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:16])
    profile: Profile = field(default_factory=Profile)
    user_messages: list[str] = field(default_factory=list)
    language: str = "en"
    asked: set[str] = field(default_factory=set)
    focus: list[str] = field(default_factory=list)
    need: str = ""
    created: float = field(default_factory=time.time)
    updated: float = field(default_factory=time.time)


# --------------------------------------------------------------------------
# Result shapes sent to the UI
# --------------------------------------------------------------------------


class RuleLine(BaseModel):
    text: str
    status: str
    field: str
    user_value: Any = None


class SchemeCard(BaseModel):
    id: str
    name: str
    name_kn: str | None
    summary: str
    summary_kn: str | None
    benefit: str
    benefit_kn: str | None
    department: str
    department_kn: str | None
    group: str
    deadline: date | None
    days_left: int | None
    apply_url: str
    source_url: str
    status: str
    rules: list[RuleLine]
    conditions: list[dict[str, str | bool | None]]
    missing: list[str]
    verified_by_human: bool


class DocumentCard(BaseModel):
    code: str
    name: str
    name_kn: str
    how_to_get: str
    how_to_get_kn: str
    link: str | None
    needed_for: list[str]


class TurnResult(BaseModel):
    session_id: str
    run_id: str
    language: str
    reply: str
    reply_from_template: bool
    # Template replies are fixed text, so both languages are sent and the UI
    # can follow the language switch. Model-written replies have one language.
    reply_en: str | None = None
    reply_kn: str | None = None
    intent: str
    questions: list[Question]
    eligible: list[SchemeCard]
    almost: list[SchemeCard]
    not_eligible: list[dict[str, str]]
    documents: list[DocumentCard]
    profile: list[dict[str, str]]
    total_schemes: int
    stats: dict[str, Any]


def _rules_for(verdict: SchemeVerdict) -> list[RuleLine]:
    lines = [RuleLine(text=r.criterion.source_text, status=r.status.value, field=r.criterion.field, user_value=r.user_value)
             for r in verdict.results]
    # Show the alternative group that decided the verdict (passed, else most promising).
    if verdict.alternative_results:
        def score(g):
            st = [r.status for r in g]
            return (CriterionStatus.FAIL in st, st.count(CriterionStatus.UNKNOWN))
        best = min(verdict.alternative_results, key=score)
        lines += [RuleLine(text=r.criterion.source_text, status=r.status.value, field=r.criterion.field, user_value=r.user_value)
                  for r in best]
    seen, out = set(), []
    for line in lines:
        if line.text not in seen:
            seen.add(line.text)
            out.append(line)
    return out


def card(s: Scheme, v: SchemeVerdict, today: date) -> SchemeCard:
    return SchemeCard(
        id=s.id, name=s.name, name_kn=s.name_kn, summary=s.summary, summary_kn=s.summary_kn,
        benefit=s.benefit, benefit_kn=s.benefit_kn, department=s.department, department_kn=s.department_kn,
        group=group_of(s), deadline=s.deadline, days_left=(s.deadline - today).days if s.deadline else None,
        apply_url=s.apply_url, source_url=s.source_urls[0], status=v.status.value, rules=_rules_for(v),
        conditions=[{"en": c.description, "kn": c.description_kn, "blocking": c.blocking} for c in v.conditions_to_confirm],
        missing=sorted(v.missing_fields), verified_by_human=s.verified_by_human,
    )


# --------------------------------------------------------------------------
# One turn
# --------------------------------------------------------------------------


class Orchestrator:
    def __init__(self, catalog: Catalog, llm: LLM | None) -> None:
        self.catalog = catalog
        self.llm = llm

    async def run_turn(
        self,
        session: Session,
        bus: EventBus,
        message: str | None = None,
        answers: dict[str, Any] | None = None,
        language: str | None = None,
    ) -> TurnResult:
        started = time.perf_counter()
        today = date.today()
        if language in ("en", "kn"):
            session.language = language
        bus.emit(EventType.RUN_STARTED, agent="orchestrator", message=message, answers=answers)

        # 1. Intake -------------------------------------------------------
        intake = IntakeResult(intent=Intent.ANSWER, language=session.language)
        with bus.agent_span("intake", parent="user", source="buttons" if answers and not message else "text") as out:
            update = Profile()
            for f, value in (answers or {}).items():
                if f in QUESTIONS:
                    try:
                        update = update.merged(parse_answer(f, value))
                    except (ValueError, TypeError):
                        pass
                    session.asked.add(f)
            if message and message.strip():
                session.user_messages.append(message.strip())
                if self.llm is not None:
                    try:
                        intake = await run_intake(self.llm, message, session.user_messages[:-1], session.profile)
                        update = update.merged(intake.profile_update)
                    except LLMError as exc:
                        out["error"] = str(exc)[:200]
                        intake = IntakeResult(intent=Intent.DISCOVERY, language=session.language)
                if language not in ("en", "kn"):
                    session.language = intake.language
                if intake.focus:
                    session.focus = sorted(set(session.focus) | {f.value for f in intake.focus})
                if intake.need:
                    session.need = intake.need
            session.profile = implied_answers(session.profile.merged(update))
            out.update(intent=intake.intent.value, learned=sorted(update.known_fields()),
                       known=len(session.profile.known_fields()))

        # 2. Plan -----------------------------------------------------------
        with bus.agent_span("orchestrator", parent="intake") as out:
            targets: list[Scheme] | None = None
            if intake.intent == Intent.SPECIFIC_SCHEME and intake.scheme_query:
                targets = self.catalog.find_by_name(intake.scheme_query)
            off_topic = intake.intent == Intent.OFF_TOPIC and not update.known_fields() and not session.profile.known_fields()
            groups = [] if (targets is not None or off_topic) else list(SEARCH_GROUPS)
            out.update(groups=groups, targets=[s.id for s in targets or []], off_topic=off_topic)

        # 3. Searchers (parallel) ------------------------------------------
        async def searcher(g: str) -> list[Scheme]:
            with bus.agent_span(f"search:{g}", parent="orchestrator", label=SEARCH_GROUPS[g]["label"],
                                label_kn=SEARCH_GROUPS[g]["label_kn"]) as o:
                found = search_group(self.catalog, g, session.profile)
                o.update(candidates=len(found), of=len(self.catalog.in_group(g)))
                return found

        results = await asyncio.gather(*(searcher(g) for g in groups))
        candidates = [s for group in results for s in group] if targets is None else targets

        # 4. Eligibility checkers (parallel) --------------------------------
        async def checker(s: Scheme) -> SchemeVerdict:
            parent = f"search:{group_of(s)}" if targets is None else "orchestrator"
            with bus.agent_span(f"check:{s.id}", parent=parent, name=s.name, name_kn=s.name_kn) as o:
                v = check_scheme(s, session.profile)
                o.update(status=v.status.value, missing=sorted(v.missing_fields))
                return v

        verdicts = list(await asyncio.gather(*(checker(s) for s in candidates)))

        # 5. Condition judge (one batched LLM call) ------------------------
        # Judge schemes that pass every field rule: eligible ones, and needs_info
        # ones held back only by a condition the student must confirm.
        judgeable = {v.scheme_id for v in verdicts
                     if v.status == EligibilityStatus.ELIGIBLE
                     or (v.status == EligibilityStatus.NEEDS_INFO and not v.missing_fields)}
        with_fuzzy = [self.catalog.by_id[i] for i in sorted(judgeable) if self.catalog.by_id[i].fuzzy_criteria]
        if with_fuzzy:
            with bus.agent_span("condition-judge", parent="orchestrator", conditions=sum(len(s.fuzzy_criteria) for s in with_fuzzy)) as o:
                judged = {}
                if self.llm is not None and session.user_messages:  # nothing typed: nothing to judge from
                    try:
                        judged = await judge_conditions(self.llm, with_fuzzy, session.user_messages)
                    except LLMError as exc:
                        o["error"] = str(exc)[:200]
                verdicts = [check_scheme(self.catalog.by_id[v.scheme_id], session.profile, judged[v.scheme_id])
                            if v.scheme_id in judged else v for v in verdicts]
                o["failed"] = sum(1 for v in verdicts if v.scheme_id in judged and v.status == EligibilityStatus.NOT_ELIGIBLE)

        by_status: dict[EligibilityStatus, list[SchemeVerdict]] = {s: [] for s in EligibilityStatus}
        for v in verdicts:
            by_status[v.status].append(v)

        # 6. Clarifier ------------------------------------------------------
        with bus.agent_span("clarifier", parent="orchestrator") as o:
            clar = clarify(verdicts, session.profile, asked=session.asked)
            session.asked |= {q.field for q in clar.questions}
            o.update(questions=[q.field for q in clar.questions], unlocks=clar.unlocks)

        # 7. Ranker -----------------------------------------------------------
        with bus.agent_span("ranker", parent="orchestrator") as o:
            eligible_schemes = [self.catalog.by_id[v.scheme_id] for v in by_status[EligibilityStatus.ELIGIBLE]]
            ranked = rank(eligible_schemes, session.focus, today)
            o.update(order=[r.scheme_id for r in ranked][:10])
        order = {r.scheme_id: i for i, r in enumerate(ranked)}

        # 8. Documents: for schemes that fit or nearly fit ----------------------
        with bus.agent_span("documents", parent="orchestrator") as o:
            docs = collect_documents(eligible_schemes + [self.catalog.by_id[v.scheme_id] for v in by_status[EligibilityStatus.NEEDS_INFO]])
            o.update(documents=[d.code for d, _ in docs])

        vmap = {v.scheme_id: v for v in verdicts}
        eligible_cards = sorted((card(self.catalog.by_id[i], vmap[i], today) for i in order), key=lambda c: order[c.id])
        almost_cards = sorted(
            (card(self.catalog.by_id[v.scheme_id], v, today) for v in by_status[EligibilityStatus.NEEDS_INFO]),
            # fewest answers away first; a condition only the student can confirm counts double
            # still open first; then fewest answers away (a condition only the
            # student can confirm counts double); then known deadlines
            key=lambda c: (c.days_left is not None and c.days_left < 0,
                           len(c.missing) + 2 * sum(1 for x in c.conditions if x.get("blocking")),
                           c.days_left is None, c.id),
        )

        # 9. Writer + verifier ----------------------------------------------
        kn = session.language == "kn"
        facts = WriterFacts(
            language=session.language,
            intent=intake.intent.value,
            need=session.need,
            eligible=[{"name": (c.name_kn if kn and c.name_kn else c.name), "benefit": (c.benefit_kn if kn and c.benefit_kn else c.benefit),
                       "deadline": c.deadline.isoformat() if c.deadline else None} for c in eligible_cards[:5]],
            almost=[{"name": (c.name_kn if kn and c.name_kn else c.name), "missing": c.missing} for c in almost_cards[:3]],
            questions=[(q.text_kn if kn else q.text) for q in clar.questions],
            eligible_count=len(eligible_cards),
            almost_count=len(almost_cards),
            not_eligible_count=len(by_status[EligibilityStatus.NOT_ELIGIBLE]),
            total_checked=len(self.catalog.schemes),
            off_topic=off_topic,
            scheme_not_found=intake.scheme_query if targets is not None and not targets else None,
        )
        with bus.agent_span("writer", parent="orchestrator") as o:
            names = [n for s in self.catalog.schemes for n in (s.name, s.name_kn) if n]
            # Button answers get the template reply: free-tier quota is scarce,
            # and the cards carry the results anyway.
            writer_llm = self.llm if (message and message.strip()) else None
            reply, problems, used_template = await write_reply(writer_llm, facts, names)
            o.update(template=used_template)
        with bus.agent_span("verifier", parent="writer") as o:
            o.update(problems=problems, passed=not problems or used_template)

        llm_calls = [e.payload for e in bus.events if e.type == EventType.LLM_CALL]
        result = TurnResult(
            session_id=session.id,
            run_id=bus.run_id,
            language=session.language,
            reply=reply,
            reply_from_template=used_template,
            reply_en=template_reply(facts.model_copy(update={"language": "en"})) if used_template else None,
            reply_kn=template_reply(facts.model_copy(update={"language": "kn"})) if used_template else None,
            intent=intake.intent.value,
            questions=clar.questions,
            eligible=eligible_cards,
            almost=almost_cards,
            not_eligible=[{"id": v.scheme_id, "name": self.catalog.by_id[v.scheme_id].name,
                           "name_kn": self.catalog.by_id[v.scheme_id].name_kn or ""}
                          for v in by_status[EligibilityStatus.NOT_ELIGIBLE]],
            documents=[DocumentCard(**d.model_dump(exclude={"applies_to"}), needed_for=ids) for d, ids in docs],
            profile=describe_profile(session.profile, session.language),
            total_schemes=len(self.catalog.schemes),
            stats={
                "duration_ms": round((time.perf_counter() - started) * 1000),
                "llm_calls": len(llm_calls),
                "tokens_in": sum(c.get("input_tokens", 0) for c in llm_calls),
                "tokens_out": sum(c.get("output_tokens", 0) for c in llm_calls),
                "agents": sum(1 for e in bus.events if e.type == EventType.AGENT_STARTED),
            },
        )
        session.updated = time.time()
        bus.emit(EventType.RUN_FINISHED, agent="orchestrator", duration_ms=result.stats["duration_ms"])
        return result
