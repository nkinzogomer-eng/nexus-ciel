from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, model_validator


MemoryKind = Literal[
    "fact", "procedure", "pitfall", "preference", "constraint", "observation", "strategy"
]
MemoryStatus = Literal["hypothesis", "corroborated", "invalidated", "quarantined"]
SourceKind = Literal[
    "observed_fact", "verified_fact", "hypothesis", "deduction",
    "user_input", "external_tool", "internal_decision", "uncertain",
]
LessonStatus = Literal["candidate", "confirmed", "deprecated", "invalidated"]


class MemoryProvenance(BaseModel):
    source_mission_id: UUID
    source_report_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    source_journal_from: int = Field(ge=1)
    source_journal_to: int = Field(ge=1)
    source_journal_valid: bool
    source_kind: SourceKind = "deduction"
    extractor_version: str = Field(default="phase6.v1", min_length=1, max_length=100)

    @model_validator(mode="after")
    def journal_range_is_ordered_and_valid(self) -> "MemoryProvenance":
        if self.source_journal_to < self.source_journal_from:
            raise ValueError("source_journal_to must be >= source_journal_from")
        if not self.source_journal_valid:
            raise ValueError("memory provenance requires a valid source journal chain")
        return self


class MemoryRecord(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    schema_version: int = 1
    extraction_key: str = Field(min_length=1, max_length=256)
    kind: MemoryKind
    scope: list[str] = Field(min_length=1, max_length=32)
    content: str = Field(min_length=1, max_length=8000)
    provenance: MemoryProvenance
    confidence_status: MemoryStatus = "hypothesis"
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    conditions: list[str] = Field(default_factory=list, max_length=32)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_confirmed_at: datetime | None = None
    expires_at: datetime | None = None
    invalidated_at: datetime | None = None
    invalidation_reason: str | None = None
    contradiction_ids: list[UUID] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_lifecycle(self) -> "MemoryRecord":
        if self.confidence_status == "invalidated":
            if self.invalidated_at is None or not self.invalidation_reason:
                raise ValueError("invalidated memory requires timestamp and reason")
        elif self.invalidated_at is not None or self.invalidation_reason is not None:
            raise ValueError("non-invalidated memory cannot carry invalidation metadata")
        if self.confidence_status == "corroborated" and self.last_confirmed_at is None:
            raise ValueError("corroborated memory requires last_confirmed_at")
        return self


class MemoryEpisode(BaseModel):
    episode_id: UUID = Field(default_factory=uuid4)
    schema_version: int = 1
    mission_id: UUID
    objective: str = Field(min_length=1, max_length=2000)
    context: dict[str, Any] = Field(default_factory=dict)
    plan: dict[str, Any] = Field(default_factory=dict)
    strategy: dict[str, Any] = Field(default_factory=dict)
    actions: list[dict[str, Any]] = Field(default_factory=list)
    observations: list[dict[str, Any]] = Field(default_factory=list)
    errors: list[dict[str, Any]] = Field(default_factory=list)
    result: dict[str, Any] = Field(default_factory=dict)
    decisions: list[dict[str, Any]] = Field(default_factory=list)
    duration_s: float = Field(default=0.0, ge=0.0)
    cost_usd: float = Field(default=0.0, ge=0.0)
    lessons: list[UUID] = Field(default_factory=list)
    journal_from: int | None = Field(default=None, ge=1)
    journal_to: int | None = Field(default=None, ge=1)
    journal_valid: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @model_validator(mode="after")
    def validate_journal_range(self) -> "MemoryEpisode":
        if (self.journal_from is None) != (self.journal_to is None):
            raise ValueError("journal_from and journal_to must be supplied together")
        if self.journal_from is not None and self.journal_to < self.journal_from:
            raise ValueError("journal_to must be >= journal_from")
        return self


class LessonCandidate(BaseModel):
    lesson_id: UUID = Field(default_factory=uuid4)
    schema_version: int = 1
    extraction_key: str = Field(min_length=1, max_length=256)
    statement: str = Field(min_length=1, max_length=4000)
    scope: list[str] = Field(min_length=1, max_length=32)
    kind: Literal["procedure", "pitfall", "strategy"]
    preconditions: list[str] = Field(default_factory=list)
    source_mission_ids: list[UUID] = Field(min_length=1, max_length=100)
    evidence: list[dict[str, Any]] = Field(min_length=1)
    status: LessonStatus = "candidate"
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    reviewed_at: datetime | None = None
    invalidation_reason: str | None = None

    @model_validator(mode="after")
    def validate_status(self) -> "LessonCandidate":
        if self.status == "confirmed" and len(set(self.source_mission_ids)) < 2:
            raise ValueError("confirmed lesson requires two distinct source missions")
        if self.status == "invalidated" and not self.invalidation_reason:
            raise ValueError("invalidated lesson requires a reason")
        return self


class MemoryContradiction(BaseModel):
    contradiction_id: UUID = Field(default_factory=uuid4)
    left_id: UUID
    right_id: UUID
    reason: str = Field(min_length=1, max_length=2000)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    resolved: bool = False
    resolution: str | None = None
