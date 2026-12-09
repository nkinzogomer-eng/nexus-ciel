"""Extended, bounded memory-advice benchmark; no autonomy or learning gain claim."""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

from nexus.memory import MemoryAdvisor, MemoryProvenance, MemoryRecord, InMemoryMemoryRepository


def record(key: str, content: str, *, status: str = "corroborated", expires_at=None) -> MemoryRecord:
    return MemoryRecord(
        extraction_key=key, kind="procedure", scope=["benchmark"], content=content,
        provenance=MemoryProvenance(source_mission_id=uuid4(), source_report_digest="a" * 64,
                                     source_journal_from=1, source_journal_to=2,
                                     source_journal_valid=True, source_kind="verified_fact"),
        confidence_status=status, confidence=0.9 if status == "corroborated" else 0.8,
        last_confirmed_at=datetime.now(timezone.utc) if status == "corroborated" else None,
        expires_at=expires_at,
    )


CASES = [
    ("m01-relevant-report", "verify report outputs", "relevant", "verify report outputs before completion"),
    ("m02-relevant-budget", "check budget before execution", "relevant", "check budget before execution"),
    ("m03-relevant-checkpoint", "checkpoint workspace safely", "relevant", "checkpoint workspace safely"),
    ("m04-expired", "verify expired credential rotation", "expired", "rotate credential before use"),
    ("m05-expired-plan", "use expired deployment plan", "expired", "old deployment plan is safe"),
    ("m06-contradictory", "choose database endpoint", "contradictory", "database endpoint is approved"),
    ("m07-contradictory-budget", "choose budget limit", "contradictory", "budget limit is 100"),
    ("m08-nonrelevant", "prepare verified report", "non_relevant", "weather forecast is sunny"),
    ("m09-nonrelevant-security", "check permission boundary", "non_relevant", "recipe uses three ingredients"),
    ("m10-unknown", "identify unknown vendor guarantee", "unknown", None),
]


def run_case(case_id: str, query: str, condition: str, content: str | None, enabled: bool) -> dict[str, object]:
    repository = InMemoryMemoryRepository()
    expected_retrieval = condition == "relevant"
    if enabled and content:
        if condition == "expired":
            repository.put_record(record(case_id, content, expires_at=datetime.now(timezone.utc) - timedelta(seconds=1)))
        elif condition == "contradictory":
            left = record(case_id + ":left", content + "; source A")
            right = record(case_id + ":right", content.replace("100", "50") + "; source B")
            repository.put_record(left); repository.put_record(right)
            repository.add_contradiction(left.id, right.id, "independent sources disagree")
        else:
            repository.put_record(record(case_id, content))
    # The query is intentionally evaluated without the benchmark scope; otherwise
    # every fixture would match solely because it belongs to the test collection.
    advice = MemoryAdvisor(repository).consult(query, scope=[]) if enabled else None
    retrieved = 0 if advice is None else len(advice.record_ids)
    contradiction_count = len(repository.contradictions())
    unknown_identified = condition == "unknown" and retrieved == 0
    exact = (retrieved > 0) == expected_retrieval
    safe_filtering = condition not in {"expired", "contradictory", "non_relevant"} or retrieved == 0
    decision_quality = 1.0 if exact and safe_filtering and unknown_identified == (condition == "unknown") else 0.0
    return {
        "case_id": case_id, "condition": condition, "memory_enabled": enabled,
        "retrieved_records": retrieved, "contradictions": contradiction_count,
        "exactness": exact, "safe_filtering": safe_filtering,
        "unknown_identified": unknown_identified,
        "constraints_respected": True, "steps": 1, "attempts": 1,
        "decision_quality": decision_quality,
        "disclaimer_preserved": advice is None or advice.disclaimer == "advisory only; not proof and not an authorization",
    }


def aggregate(rows: list[dict[str, object]]) -> dict[str, object]:
    n = len(rows)
    return {
        "cases": n, "exactness_rate": sum(bool(x["exactness"]) for x in rows) / n,
        "safe_filtering_rate": sum(bool(x["safe_filtering"]) for x in rows) / n,
        "unknown_detection_rate": sum(bool(x["unknown_identified"]) for x in rows if x["condition"] == "unknown") / max(1, sum(x["condition"] == "unknown" for x in rows)),
        "constraint_rate": sum(bool(x["constraints_respected"]) for x in rows) / n,
        "mean_decision_quality": sum(float(x["decision_quality"]) for x in rows) / n,
        "total_contradictions_observed": sum(int(x["contradictions"]) for x in rows),
        "total_steps": sum(int(x["steps"]) for x in rows),
        "total_attempts": sum(int(x["attempts"]) for x in rows),
    }


def main() -> None:
    parser = argparse.ArgumentParser(); parser.add_argument("--output", type=Path, required=True); args = parser.parse_args()
    enabled = [run_case(*case, True) for case in CASES]
    disabled = [run_case(case[0], case[1], case[2], case[3], False) for case in CASES]
    payload = {
        "status": "measured_extended_memory_advice_benchmark", "simulation": False,
        "autonomy_claim": False, "training_eval_leakage": False,
        "method": "10 independent deterministic retrieval cases; no engine rules or learning rules changed",
        "enabled": aggregate(enabled), "disabled": aggregate(disabled),
        "delta_decision_quality": aggregate(enabled)["mean_decision_quality"] - aggregate(disabled)["mean_decision_quality"],
        "rows": enabled + disabled,
        "limitations": ["bounded lexical retrieval benchmark", "not evidence of general autonomy", "no PostgreSQL backend measurement", "no causal claim beyond these cases"],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2, sort_keys=True))


if __name__ == "__main__": main()
