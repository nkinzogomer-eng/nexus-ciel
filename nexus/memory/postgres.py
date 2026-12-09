from __future__ import annotations

import json
from typing import Iterable
from uuid import UUID

from nexus.persistence.dsn import normalize_postgres_dsn_for_psycopg

from .models import LessonCandidate, MemoryEpisode, MemoryRecord
from .repository import InMemoryMemoryRepository, MemoryConflictError, MemoryRepository


class PostgresMemoryRepository:
    """Dedicated PostgreSQL memory tables; advisory data only.

    This backend deliberately does not replace the runtime snapshot store and
    does not claim multi-writer CAS. Each logical object is immutable at its
    extraction/identifier boundary; lifecycle reviews are explicit updates.
    """

    def __init__(self, dsn: str):
        self.dsn = dsn

    def _connect(self):
        try:
            import psycopg
        except ModuleNotFoundError as exc:
            raise RuntimeError("psycopg is required for PostgreSQL memory persistence") from exc
        return psycopg.connect(normalize_postgres_dsn_for_psycopg(self.dsn))

    def put_record(self, record: MemoryRecord) -> MemoryRecord:
        payload = json.dumps(record.model_dump(mode="json"))
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(
                """INSERT INTO ciel_memory_records(record_id, extraction_key, payload)
                   VALUES (%s, %s, %s::jsonb) ON CONFLICT (extraction_key) DO NOTHING""",
                (record.id, record.extraction_key, payload),
            )
            cur.execute("SELECT payload FROM ciel_memory_records WHERE extraction_key = %s", (record.extraction_key,))
            row = cur.fetchone()
            conn.commit()
        if row is None:
            raise RuntimeError("memory record disappeared during insert")
        stored = MemoryRecord.model_validate(row[0] if isinstance(row[0], dict) else json.loads(row[0]))
        if stored.model_dump(mode="json") != record.model_dump(mode="json"):
            raise MemoryConflictError(f"extraction_key already exists with different content: {record.extraction_key}")
        return stored

    def get_record(self, record_id: UUID) -> MemoryRecord | None:
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT payload FROM ciel_memory_records WHERE record_id = %s", (record_id,))
            row = cur.fetchone()
        if row is None:
            return None
        return MemoryRecord.model_validate(row[0] if isinstance(row[0], dict) else json.loads(row[0]))

    def retrieve(self, query: str, scope: Iterable[str] = (), limit: int = 10) -> list[MemoryRecord]:
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT payload FROM ciel_memory_records ORDER BY record_id")
            rows = cur.fetchall()
        local = InMemoryMemoryRepository()
        for row in rows:
            local.put_record(MemoryRecord.model_validate(row[0] if isinstance(row[0], dict) else json.loads(row[0])))
        return local.retrieve(query, scope, limit)

    def invalidate_record(self, record_id: UUID, reason: str) -> MemoryRecord:
        if not reason.strip():
            raise ValueError("invalidation reason is required")
        current = self.get_record(record_id)
        if current is None:
            raise KeyError(record_id)
        updated = current.model_copy(
            update={
                "confidence_status": "invalidated",
                "invalidated_at": __import__("datetime").datetime.now(__import__("datetime").timezone.utc),
                "invalidation_reason": reason,
            }
        )
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(
                "UPDATE ciel_memory_records SET payload = %s::jsonb WHERE record_id = %s",
                (json.dumps(updated.model_dump(mode="json")), record_id),
            )
            conn.commit()
        return updated

    def put_episode(self, episode: MemoryEpisode) -> MemoryEpisode:
        payload = json.dumps(episode.model_dump(mode="json"))
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(
                """INSERT INTO ciel_memory_episodes(episode_id, mission_id, payload)
                   VALUES (%s, %s, %s::jsonb) ON CONFLICT (episode_id) DO NOTHING""",
                (episode.episode_id, episode.mission_id, payload),
            )
            cur.execute("SELECT payload FROM ciel_memory_episodes WHERE episode_id = %s", (episode.episode_id,))
            row = cur.fetchone()
            conn.commit()
        if row is None:
            raise RuntimeError("memory episode disappeared during insert")
        stored = MemoryEpisode.model_validate(row[0] if isinstance(row[0], dict) else json.loads(row[0]))
        if stored.model_dump(mode="json") != episode.model_dump(mode="json"):
            raise MemoryConflictError(f"episode already exists: {episode.episode_id}")
        return stored

    def put_lesson(self, lesson: LessonCandidate) -> LessonCandidate:
        payload = json.dumps(lesson.model_dump(mode="json"))
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(
                """INSERT INTO ciel_memory_lessons(lesson_id, extraction_key, payload)
                   VALUES (%s, %s, %s::jsonb) ON CONFLICT (extraction_key) DO NOTHING""",
                (lesson.lesson_id, lesson.extraction_key, payload),
            )
            cur.execute("SELECT payload FROM ciel_memory_lessons WHERE extraction_key = %s", (lesson.extraction_key,))
            row = cur.fetchone()
            conn.commit()
        if row is None:
            raise RuntimeError("memory lesson disappeared during insert")
        stored = LessonCandidate.model_validate(row[0] if isinstance(row[0], dict) else json.loads(row[0]))
        if stored.model_dump(mode="json") != lesson.model_dump(mode="json"):
            raise MemoryConflictError(f"lesson extraction key already exists: {lesson.extraction_key}")
        return stored

    def replace_lesson(self, lesson: LessonCandidate) -> LessonCandidate:
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(
                "UPDATE ciel_memory_lessons SET payload = %s::jsonb WHERE lesson_id = %s",
                (json.dumps(lesson.model_dump(mode="json")), lesson.lesson_id),
            )
            if cur.rowcount != 1:
                raise KeyError(lesson.lesson_id)
            conn.commit()
        return lesson
