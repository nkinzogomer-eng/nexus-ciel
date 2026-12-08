from uuid import uuid4

import pytest

from nexus.actions import ExternalEndpoint, ToolRegistry, register_allowlisted_json_reader
from nexus.cognitive import CognitiveEngine, GoalUnderstanding
from nexus.memory import MemoryAdvisor, MemoryProvenance, MemoryRecord, InMemoryMemoryRepository
from nexus.persistence import FileSnapshotStore, PersistentRuntime
from nexus.planning import PlanEngine


DIGEST = "b" * 64


def test_cognitive_cycle_records_memory_advice_without_changing_core_authority():
    repository = InMemoryMemoryRepository()
    repository.put_record(
        MemoryRecord(
            extraction_key="report-lesson",
            kind="procedure",
            scope=["reports"],
            content="verify report outputs before marking the mission successful",
            provenance=MemoryProvenance(
                source_mission_id=uuid4(),
                source_report_digest=DIGEST,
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
    goal = GoalUnderstanding(
        objective="verify report outputs",
        expected_results=["report is verified"],
        success_criteria=["report is verified"],
        constraints={"budget_usd": 5.0, "memory_scope": ["reports"]},
    )
    cycle = CognitiveEngine(plan_engine=PlanEngine(), memory_advisor=MemoryAdvisor(repository)).start(goal)
    evidence = cycle.decisions[0].evidence
    assert any(item == "memory retrieval is advisory and not proof" for item in evidence)
    assert any(item.startswith("memory:") for item in evidence)
    assert cycle.mode == "CORE_ONLY"


def test_external_adapter_rejects_non_https_and_arbitrary_url():
    with pytest.raises(ValueError):
        register_allowlisted_json_reader(ToolRegistry(), ExternalEndpoint("http://example.com/data"))
    registry = ToolRegistry()
    spec = register_allowlisted_json_reader(registry, ExternalEndpoint("https://api.github.com/repos/nkinzogomer-eng/nexus-ciel"))
    with pytest.raises(ValueError):
        registry.handler(spec.name)({"url": "https://api.github.com/repos/octocat/Hello-World"})


def test_persistent_runtime_reconnects_file_memory_after_restart(tmp_path):
    runtime_path = tmp_path / "runtime.json"
    memory_path = tmp_path / "memory.json"
    first = PersistentRuntime(FileSnapshotStore(runtime_path), memory_path=memory_path)
    first.memory_repository.put_record(
        MemoryRecord(
            extraction_key="runtime-memory",
            kind="procedure",
            scope=["runtime"],
            content="verify the runtime report before success",
            provenance=MemoryProvenance(
                source_mission_id=uuid4(),
                source_report_digest=DIGEST,
                source_journal_from=1,
                source_journal_to=1,
                source_journal_valid=True,
                source_kind="verified_fact",
            ),
            confidence_status="corroborated",
            confidence=0.8,
            last_confirmed_at=__import__("datetime").datetime.now(__import__("datetime").timezone.utc),
        )
    )
    second = PersistentRuntime(FileSnapshotStore(runtime_path), memory_path=memory_path)
    assert second.memory_repository.retrieve("runtime report", scope=["runtime"])
    assert second.cognitive_engine.memory_advisor is not None
