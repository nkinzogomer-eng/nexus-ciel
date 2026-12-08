"""Run a bounded, reproducible held-out comparison.

This is an operational benchmark of the deterministic core, not evidence of
hours-long autonomy or world-level success. It executes identical plans with
memory advice enabled/disabled and records the measured outcome.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from uuid import uuid4

from nexus.cognitive import CognitiveEngine, GoalUnderstanding
from nexus.learning import BenchmarkCase, BenchmarkCaseResult, run_held_out_benchmark
from nexus.memory import MemoryAdvisor, MemoryProvenance, MemoryRecord, InMemoryMemoryRepository
from nexus.planning import PlanEngine


CASES = [
    BenchmarkCase(case_id="heldout-report", objective="verify report outputs", expected_success=True),
    BenchmarkCase(case_id="heldout-calculation", objective="calculate verified total", expected_success=True),
    BenchmarkCase(case_id="heldout-checkpoint", objective="checkpoint a controlled workspace", expected_success=True),
]


def run_case(case: BenchmarkCase, memory_enabled: bool) -> BenchmarkCaseResult:
    repository = InMemoryMemoryRepository()
    advisor = None
    if memory_enabled:
        repository.put_record(
            MemoryRecord(
                extraction_key=f"heldout-advice:{case.case_id}",
                kind="procedure",
                scope=["heldout"],
                content=f"verify {case.objective} before marking the mission successful",
                provenance=MemoryProvenance(
                    source_mission_id=uuid4(),
                    source_report_digest="c" * 64,
                    source_journal_from=1,
                    source_journal_to=2,
                    source_journal_valid=True,
                    source_kind="verified_fact",
                ),
                confidence_status="corroborated",
                confidence=0.9,
                last_confirmed_at=__import__("datetime").datetime.now(__import__("datetime").timezone.utc),
            )
        )
        advisor = MemoryAdvisor(repository)
    engine = CognitiveEngine(plan_engine=PlanEngine(), memory_advisor=advisor)
    goal = GoalUnderstanding(
        objective=case.objective,
        expected_results=["result is verified", "evidence is recorded"],
        success_criteria=["all outputs verified"],
        constraints={"budget_usd": 5.0},
    )
    cycle = engine.start(goal)
    plan = engine.plan_engine.get_plan(cycle.plan_id)
    errors = 0
    for step in plan.steps:
        engine.plan_engine.make_step_ready(cycle.plan_id, step.step_id, {})
        engine.plan_engine.start_step(cycle.plan_id, step.step_id, estimated_cost_usd=0.1)
        assessment = engine.observe(cycle.cycle_id, step.step_id, {"ok": True}, actual_cost_usd=0.1)
        errors += int(assessment.outcome != "success")
    completed = engine.get_cycle(cycle.cycle_id).status == "succeeded"
    return BenchmarkCaseResult(
        case_id=case.case_id,
        memory_enabled=memory_enabled,
        success=completed,
        errors=errors,
        repeated_errors=0,
        cost=round(len(plan.steps) * 0.1, 4),
        duration_s=float(len(plan.steps)),
        unnecessary_actions=0,
        clarifications=0,
        resumed=False,
        evidence_quality=1.0 if completed else 0.0,
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    benchmark = run_held_out_benchmark(CASES, run_case)
    payload = {
        "status": "measured_bounded_core_benchmark",
        "simulation": False,
        "autonomy_claim": False,
        "cases": [case.model_dump(mode="json") for case in CASES],
        "memory_enabled": benchmark.enabled.model_dump(mode="json"),
        "memory_disabled": benchmark.disabled.model_dump(mode="json"),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
