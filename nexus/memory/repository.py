from __future__ import annotations

import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Iterable, Protocol
from uuid import UUID, uuid4

from .models import (
    LessonCandidate,
    MemoryContradiction,
    MemoryEpisode,
    MemoryRecord,
)


class MemoryRepository(Protocol):
    def put_record(self, record: MemoryRecord) -> MemoryRecord: ...
    def get_record(self, record_id: UUID) -> MemoryRecord | None: ...
    def retrieve(self, query: str, scope: Iterable[str] = (), limit: int = 10) -> list[MemoryRecord]: ...
    def invalidate_record(self, record_id: UUID, reason: str) -> MemoryRecord: ...
    def put_episode(self, episode: MemoryEpisode) -> MemoryEpisode: ...
    def put_lesson(self, lesson: LessonCandidate) -> LessonCandidate: ...


class MemoryConflictError(ValueError):
    """Raised when an immutable extraction key is reused with different content."""


class MemoryCorruptionError(RuntimeError):
    """Raised when a persisted memory file fails checksum or schema validation."""


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _tokens(value: str) -> set[str]:
    return {token for token in value.lower().replace("/", " ").replace("-", " ").split() if token}


class InMemoryMemoryRepository:
    """Deterministic repository used for unit tests and controlled benchmarks.

    Records are immutable at the extraction-key boundary. Lifecycle changes are
    explicit events and never silently replace an existing record.
    """

    schema_version = 1

    def __init__(self) -> None:
        self._records: dict[UUID, MemoryRecord] = {}
        self._by_key: dict[str, UUID] = {}
        self._episodes: dict[UUID, MemoryEpisode] = {}
        self._lessons: dict[UUID, LessonCandidate] = {}
        self._lesson_by_key: dict[str, UUID] = {}
        self._contradictions: dict[UUID, MemoryContradiction] = {}
        self._events: list[dict[str, object]] = []
        self._lock = RLock()

    def put_record(self, record: MemoryRecord) -> MemoryRecord:
        with self._lock:
            existing_id = self._by_key.get(record.extraction_key)
            if existing_id is not None:
                existing = self._records[existing_id]
                if existing.model_dump(mode="json") != record.model_dump(mode="json"):
                    raise MemoryConflictError(
                        f"extraction_key already exists with different content: {record.extraction_key}"
                    )
                return existing
            self._records[record.id] = record
            self._by_key[record.extraction_key] = record.id
            self._events.append({"type": "record_appended", "record_id": str(record.id), "at": _utcnow().isoformat()})
            return record

    def get_record(self, record_id: UUID) -> MemoryRecord | None:
        with self._lock:
            return self._records.get(record_id)

    def records(self) -> list[MemoryRecord]:
        with self._lock:
            return list(self._records.values())

    def retrieve(self, query: str, scope: Iterable[str] = (), limit: int = 10) -> list[MemoryRecord]:
        if limit < 1:
            raise ValueError("limit must be positive")
        now = _utcnow()
        query_tokens = _tokens(query)
        wanted_scope = set(scope)
        candidates: list[tuple[tuple[int, int, float, str], MemoryRecord]] = []
        with self._lock:
            for record in self._records.values():
                if record.confidence_status in {"invalidated", "quarantined"}:
                    continue
                if record.expires_at is not None and record.expires_at <= now:
                    continue
                scope_score = len(wanted_scope.intersection(record.scope))
                text_score = len(query_tokens.intersection(_tokens(record.content)))
                if query_tokens and text_score == 0 and scope_score == 0:
                    continue
                # This is lexical filtering, not a semantic relevance proof.
                key = (scope_score, text_score, record.confidence, str(record.id))
                candidates.append((key, record))
        candidates.sort(key=lambda item: item[0], reverse=True)
        return [record for _, record in candidates[:limit]]

    def invalidate_record(self, record_id: UUID, reason: str) -> MemoryRecord:
        if not reason.strip():
            raise ValueError("invalidation reason is required")
        with self._lock:
            record = self._records[record_id]
            invalidated = record.model_copy(
                update={
                    "confidence_status": "invalidated",
                    "invalidated_at": _utcnow(),
                    "invalidation_reason": reason,
                }
            )
            self._records[record_id] = invalidated
            self._events.append({"type": "record_invalidated", "record_id": str(record_id), "reason": reason, "at": _utcnow().isoformat()})
            return invalidated

    def add_contradiction(self, left_id: UUID, right_id: UUID, reason: str) -> MemoryContradiction:
        if left_id == right_id:
            raise ValueError("a record cannot contradict itself")
        with self._lock:
            if left_id not in self._records or right_id not in self._records:
                raise KeyError("both contradiction records must exist")
            contradiction = MemoryContradiction(left_id=left_id, right_id=right_id, reason=reason)
            self._contradictions[contradiction.contradiction_id] = contradiction
            for record_id, other_id in ((left_id, right_id), (right_id, left_id)):
                record = self._records[record_id]
                if other_id not in record.contradiction_ids:
                    self._records[record_id] = record.model_copy(
                        update={"confidence_status": "quarantined", "contradiction_ids": [*record.contradiction_ids, other_id]}
                    )
            self._events.append({"type": "contradiction_created", "contradiction_id": str(contradiction.contradiction_id), "at": _utcnow().isoformat()})
            return contradiction

    def contradictions(self) -> list[MemoryContradiction]:
        return list(self._contradictions.values())

    def put_episode(self, episode: MemoryEpisode) -> MemoryEpisode:
        with self._lock:
            existing = self._episodes.get(episode.episode_id)
            if existing is not None and existing.model_dump(mode="json") != episode.model_dump(mode="json"):
                raise MemoryConflictError(f"episode already exists: {episode.episode_id}")
            self._episodes[episode.episode_id] = episode
            self._events.append({"type": "episode_appended", "episode_id": str(episode.episode_id), "at": _utcnow().isoformat()})
            return episode

    def get_episode(self, episode_id: UUID) -> MemoryEpisode | None:
        return self._episodes.get(episode_id)

    def put_lesson(self, lesson: LessonCandidate) -> LessonCandidate:
        with self._lock:
            existing_id = self._lesson_by_key.get(lesson.extraction_key)
            if existing_id is not None:
                existing = self._lessons[existing_id]
                if existing.model_dump(mode="json") != lesson.model_dump(mode="json"):
                    raise MemoryConflictError(f"lesson extraction key already exists: {lesson.extraction_key}")
                return existing
            self._lessons[lesson.lesson_id] = lesson
            self._lesson_by_key[lesson.extraction_key] = lesson.lesson_id
            self._events.append({"type": "lesson_appended", "lesson_id": str(lesson.lesson_id), "at": _utcnow().isoformat()})
            return lesson

    def replace_lesson(self, lesson: LessonCandidate) -> LessonCandidate:
        with self._lock:
            existing = self._lessons.get(lesson.lesson_id)
            if existing is None:
                raise KeyError(f"unknown lesson: {lesson.lesson_id}")
            if existing.extraction_key != lesson.extraction_key:
                raise MemoryConflictError("lesson extraction key cannot change during review")
            self._lessons[lesson.lesson_id] = lesson
            self._events.append({"type": "lesson_reviewed", "lesson_id": str(lesson.lesson_id), "status": lesson.status, "at": _utcnow().isoformat()})
            return lesson

    def get_lesson(self, lesson_id: UUID) -> LessonCandidate | None:
        return self._lessons.get(lesson_id)

    def lessons(self) -> list[LessonCandidate]:
        return list(self._lessons.values())

    def snapshot(self) -> dict[str, object]:
        with self._lock:
            return {
                "schema_version": self.schema_version,
                "records": [item.model_dump(mode="json") for item in self._records.values()],
                "episodes": [item.model_dump(mode="json") for item in self._episodes.values()],
                "lessons": [item.model_dump(mode="json") for item in self._lessons.values()],
                "contradictions": [item.model_dump(mode="json") for item in self._contradictions.values()],
                "events": self._events,
            }

    @classmethod
    def from_snapshot(cls, payload: dict[str, object]) -> "InMemoryMemoryRepository":
        if payload.get("schema_version") != cls.schema_version:
            raise MemoryCorruptionError("unsupported memory snapshot schema")
        repository = cls()
        for raw in payload.get("records", []):
            repository.put_record(MemoryRecord.model_validate(raw))
        for raw in payload.get("episodes", []):
            repository.put_episode(MemoryEpisode.model_validate(raw))
        for raw in payload.get("lessons", []):
            repository.put_lesson(LessonCandidate.model_validate(raw))
        for raw in payload.get("contradictions", []):
            contradiction = MemoryContradiction.model_validate(raw)
            repository._contradictions[contradiction.contradiction_id] = contradiction
        repository._events = list(payload.get("events", []))
        return repository


class FileMemoryRepository(InMemoryMemoryRepository):
    """Atomic JSON persistence with a sidecar checksum and corruption detection."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.checksum_path = self.path.with_suffix(self.path.suffix + ".sha256")
        super().__init__()
        if self.path.exists() or self.checksum_path.exists():
            self._load()

    def _load(self) -> None:
        if not self.path.exists() or not self.checksum_path.exists():
            raise MemoryCorruptionError("memory snapshot or checksum is missing")
        raw_bytes = self.path.read_bytes()
        expected = self.checksum_path.read_text(encoding="utf-8").strip()
        actual = hashlib.sha256(raw_bytes).hexdigest()
        if expected != actual:
            raise MemoryCorruptionError("memory snapshot checksum mismatch")
        try:
            payload = json.loads(raw_bytes.decode("utf-8"))
            loaded = InMemoryMemoryRepository.from_snapshot(payload)
        except (OSError, ValueError, TypeError) as exc:
            raise MemoryCorruptionError("memory snapshot is invalid") from exc
        self._records = loaded._records
        self._by_key = loaded._by_key
        self._episodes = loaded._episodes
        self._lessons = loaded._lessons
        self._lesson_by_key = loaded._lesson_by_key
        self._contradictions = loaded._contradictions
        self._events = loaded._events

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(self.snapshot(), sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
        digest = hashlib.sha256(payload).hexdigest().encode("ascii")
        fd, temp_name = tempfile.mkstemp(prefix=self.path.name + ".", dir=self.path.parent)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp_name, self.path)
            self.checksum_path.write_bytes(digest)
        finally:
            if os.path.exists(temp_name):
                os.unlink(temp_name)

    def put_record(self, record: MemoryRecord) -> MemoryRecord:
        value = super().put_record(record)
        self._save()
        return value

    def invalidate_record(self, record_id: UUID, reason: str) -> MemoryRecord:
        value = super().invalidate_record(record_id, reason)
        self._save()
        return value

    def add_contradiction(self, left_id: UUID, right_id: UUID, reason: str) -> MemoryContradiction:
        value = super().add_contradiction(left_id, right_id, reason)
        self._save()
        return value

    def put_episode(self, episode: MemoryEpisode) -> MemoryEpisode:
        value = super().put_episode(episode)
        self._save()
        return value

    def put_lesson(self, lesson: LessonCandidate) -> LessonCandidate:
        value = super().put_lesson(lesson)
        self._save()
        return value

    def replace_lesson(self, lesson: LessonCandidate) -> LessonCandidate:
        value = super().replace_lesson(lesson)
        self._save()
        return value
