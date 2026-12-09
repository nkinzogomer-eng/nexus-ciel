from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Literal
from uuid import UUID

from pydantic import BaseModel, Field

from nexus.memory.models import LessonCandidate, MemoryEpisode
from nexus.memory.repository import MemoryRepository


Cause = Literal["strategy", "planning", "tool", "environment", "user_input", "unknown"]


class LearningEvidence(BaseModel):
    mission_id: UUID
    outcome: Literal["success", "failure", "mixed"]
    cause: Cause
    metric: dict[str, float] = Field(default_factory=dict)
    note: str = Field(min_length=1, max_length=2000)


class LearningDecision(BaseModel):
    lesson_id: UUID
    action: Literal["candidate", "confirmed", "rejected", "invalidated"]
    reason: str
    evidence_count: int = Field(ge=0)


class BenchmarkCase(BaseModel):
    case_id: str = Field(min_length=1)
    objective: str = Field(min_length=1)
    expected_success: bool = True


class BenchmarkCaseResult(BaseModel):
    case_id: str
    memory_enabled: bool
    success: bool
    errors: int = Field(ge=0)
    repeated_errors: int = Field(ge=0)
    cost: float = Field(ge=0.0)
    duration_s: float = Field(ge=0.0)
    unnecessary_actions: int = Field(ge=0)
    clarifications: int = Field(ge=0)
    resumed: bool = False
    evidence_quality: float = Field(ge=0.0, le=1.0)


class BenchmarkSummary(BaseModel):
    memory_enabled: bool
    cases: int = Field(ge=0)
    success_rate: float = Field(ge=0.0, le=1.0)
    error_count: int = Field(ge=0)
    repeated_errors: int = Field(ge=0)
    total_cost: float = Field(ge=0.0)
    total_duration_s: float = Field(ge=0.0)
    unnecessary_actions: int = Field(ge=0)
    clarifications: int = Field(ge=0)
    average_evidence_quality: float = Field(ge=0.0, le=1.0)


@dataclass(frozen=True)
class BenchmarkRun:
    enabled: BenchmarkSummary
    disabled: BenchmarkSummary


class LearningEngine:
    """Governed learning: candidate first, promotion only after held-out evidence.

    This engine records lessons but never changes permissions, budgets, policy,
    approval rules, idempotence, recovery, or executable code.
    """

    def __init__(self, repository: MemoryRepository):
        self.repository = repository

    def propose_from_episode(
        self,
        episode: MemoryEpisode,
        *,
        statement: str,
        scope: list[str],
        kind: Literal["procedure", "pitfall", "strategy"],
        cause: Cause,
    ) -> LearningDecision:
        if cause in {"tool", "environment", "user_input"}:
            return LearningDecision(
                lesson_id=UUID(int=0),
                action="rejected",
                reason=f"cause {cause} is not attributable to the strategy",
                evidence_count=0,
            )
        if not statement.strip() or not scope:
            raise ValueError("lesson statement and scope are required")
        lesson = LessonCandidate(
            extraction_key=f"lesson:{episode.episode_id}:{kind}:{statement.strip().lower()}",
            statement=statement,
            scope=scope,
            kind=kind,
            source_mission_ids=[episode.mission_id],
            evidence=[{"mission_id": str(episode.mission_id), "outcome": "mixed" if episode.errors else "success", "cause": cause}],
        )
        stored = self.repository.put_lesson(lesson)
        return LearningDecision(lesson_id=stored.lesson_id, action="candidate", reason="candidate requires independent evidence", evidence_count=1)

    def evaluate(self, lesson_id: UUID, evidence: list[LearningEvidence]) -> LearningDecision:
        lesson = self.repository.get_lesson(lesson_id)
        if lesson is None:
            raise KeyError(f"unknown lesson: {lesson_id}")
        if not evidence:
            return LearningDecision(lesson_id=lesson_id, action="rejected", reason="no evaluation evidence", evidence_count=0)
        if any(item.cause in {"tool", "environment", "user_input", "unknown"} for item in evidence):
            return LearningDecision(lesson_id=lesson_id, action="rejected", reason="evidence is not attributable to strategy", evidence_count=len(evidence))
        successful_missions = {item.mission_id for item in evidence if item.outcome == "success"}
        if len(successful_missions) < 2:
            return LearningDecision(lesson_id=lesson_id, action="candidate", reason="fewer than two independent successful missions", evidence_count=len(evidence))
        updated = lesson.model_copy(
            update={
                "source_mission_ids": sorted(set(lesson.source_mission_ids).union(successful_missions), key=str),
                "evidence": [*lesson.evidence, *[item.model_dump(mode="json") for item in evidence]],
                "status": "confirmed",
                "confidence": min(0.99, 0.5 + 0.1 * len(successful_missions)),
                "reviewed_at": __import__("datetime").datetime.now(__import__("datetime").timezone.utc),
            }
        )
        # A lifecycle update is explicit and idempotent; repository replacement by
        # extraction key is intentionally strict, so update is a separate method.
        if hasattr(self.repository, "replace_lesson"):
            getattr(self.repository, "replace_lesson")(updated)
        else:
            raise RuntimeError("repository does not support explicit lesson review")
        return LearningDecision(lesson_id=lesson_id, action="confirmed", reason="two independent strategy-attributable successes", evidence_count=len(evidence))


def summarize_benchmark(results: list[BenchmarkCaseResult], memory_enabled: bool) -> BenchmarkSummary:
    selected = [item for item in results if item.memory_enabled is memory_enabled]
    if not selected:
        return BenchmarkSummary(memory_enabled=memory_enabled)
    return BenchmarkSummary(
        memory_enabled=memory_enabled,
        cases=len(selected),
        success_rate=sum(item.success for item in selected) / len(selected),
        error_count=sum(item.errors for item in selected),
        repeated_errors=sum(item.repeated_errors for item in selected),
        total_cost=sum(item.cost for item in selected),
        total_duration_s=sum(item.duration_s for item in selected),
        unnecessary_actions=sum(item.unnecessary_actions for item in selected),
        clarifications=sum(item.clarifications for item in selected),
        average_evidence_quality=sum(item.evidence_quality for item in selected) / len(selected),
    )


def run_held_out_benchmark(
    cases: list[BenchmarkCase],
    run_case: Callable[[BenchmarkCase, bool], BenchmarkCaseResult],
) -> BenchmarkRun:
    """Run identical held-out cases with memory enabled and disabled.

    The callback must execute the real bounded mission path. This helper only
    aggregates observations; it never invents success or claims autonomy.
    """
    results: list[BenchmarkCaseResult] = []
    for case in cases:
        for enabled in (False, True):
            result = run_case(case, enabled)
            if result.case_id != case.case_id or result.memory_enabled is not enabled:
                raise ValueError("benchmark callback returned inconsistent case metadata")
            results.append(result)
    return BenchmarkRun(enabled=summarize_benchmark(results, True), disabled=summarize_benchmark(results, False))
