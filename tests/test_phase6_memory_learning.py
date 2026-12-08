from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from nexus.learning import LearningEngine, LearningEvidence
from nexus.memory import (
    FileMemoryRepository,
    InMemoryMemoryRepository,
    MemoryConflictError,
    MemoryCorruptionError,
    MemoryEpisode,
    MemoryProvenance,
    MemoryRecord,
)


DIGEST = "a" * 64


def provenance(mission_id=None, source_kind="observed_fact"):
    return MemoryProvenance(
        source_mission_id=mission_id or uuid4(),
        source_report_digest=DIGEST,
        source_journal_from=1,
        source_journal_to=3,
        source_journal_valid=True,
        source_kind=source_kind,
    )


def record(content, *, key=None, scope=None, expires_at=None, mission_id=None):
    return MemoryRecord(
        extraction_key=key or f"key:{content}",
        kind="fact",
        scope=scope or ["demo"],
        content=content,
        provenance=provenance(mission_id),
        confidence_status="hypothesis",
        confidence=0.8,
        expires_at=expires_at,
    )


def test_memory_record_requires_valid_immutable_provenance():
    with pytest.raises(ValueError):
        MemoryProvenance(
            source_mission_id=uuid4(),
            source_report_digest=DIGEST,
            source_journal_from=4,
            source_journal_to=3,
            source_journal_valid=True,
        )
    with pytest.raises(ValueError):
        MemoryProvenance(
            source_mission_id=uuid4(),
            source_report_digest=DIGEST,
            source_journal_from=1,
            source_journal_to=2,
            source_journal_valid=False,
        )


def test_deterministic_retrieval_filters_expiry_and_quarantine():
    repo = InMemoryMemoryRepository()
    active = repo.put_record(record("use the controlled workspace for report export", scope=["reports", "demo"]))
    repo.put_record(record("expired export rule", key="expired", expires_at=datetime.now(timezone.utc) - timedelta(seconds=1)))
    quarantined = repo.put_record(record("do not use unverified export rule", key="q"))
    repo.add_contradiction(active.id, quarantined.id, "two incompatible export policies")

    found = repo.retrieve("workspace report", scope=["reports"], limit=10)
    assert [item.id for item in found] == []  # active is quarantined by explicit contradiction
    assert repo.retrieve("expired export", scope=["demo"]) == []


def test_append_only_idempotence_and_conflict():
    repo = InMemoryMemoryRepository()
    item = record("same statement", key="same")
    assert repo.put_record(item).id == item.id
    assert repo.put_record(item).id == item.id
    with pytest.raises(MemoryConflictError):
        repo.put_record(record("different statement", key="same"))


def test_file_restart_checksum_and_corruption_detection(tmp_path):
    path = tmp_path / "memory.json"
    mission = uuid4()
    repo = FileMemoryRepository(path)
    item = repo.put_record(record("persisted fact", mission_id=mission))
    episode = repo.put_episode(MemoryEpisode(mission_id=mission, objective="persist a mission", result={"ok": True}))

    restarted = FileMemoryRepository(path)
    assert restarted.get_record(item.id).content == "persisted fact"
    assert restarted.get_episode(episode.episode_id).result == {"ok": True}

    path.write_text("{broken", encoding="utf-8")
    with pytest.raises(MemoryCorruptionError):
        FileMemoryRepository(path)


def test_learning_rejects_external_cause_and_requires_two_missions():
    repo = InMemoryMemoryRepository()
    engine = LearningEngine(repo)
    episode = MemoryEpisode(mission_id=uuid4(), objective="controlled test", errors=[{"kind": "timeout"}])
    rejected = engine.propose_from_episode(
        episode, statement="retry after a strategy failure", scope=["demo"], kind="pitfall", cause="environment"
    )
    assert rejected.action == "rejected"
    assert repo.lessons() == []

    candidate = engine.propose_from_episode(
        episode, statement="verify output before marking success", scope=["demo"], kind="procedure", cause="strategy"
    )
    assert candidate.action == "candidate"
    one = engine.evaluate(
        candidate.lesson_id,
        [LearningEvidence(mission_id=episode.mission_id, outcome="success", cause="strategy", note="first run")],
    )
    assert one.action == "candidate"
    confirmed = engine.evaluate(
        candidate.lesson_id,
        [
            LearningEvidence(mission_id=episode.mission_id, outcome="success", cause="strategy", note="first run"),
            LearningEvidence(mission_id=uuid4(), outcome="success", cause="planning", note="independent held-out run"),
        ],
    )
    assert confirmed.action == "confirmed"
    assert repo.get_lesson(candidate.lesson_id).status == "confirmed"
