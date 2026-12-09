from __future__ import annotations

from pydantic import BaseModel, Field

from .repository import MemoryRepository


class MemoryAdvice(BaseModel):
    query: str
    record_ids: list[str] = Field(default_factory=list)
    excerpts: list[str] = Field(default_factory=list)
    disclaimer: str = "advisory only; not proof and not an authorization"


class MemoryAdvisor:
    """Expose bounded retrieval as evidence, never as permission or proof."""

    def __init__(self, repository: MemoryRepository, *, limit: int = 5):
        if limit < 1 or limit > 20:
            raise ValueError("memory advice limit must be between 1 and 20")
        self.repository = repository
        self.limit = limit

    def consult(self, objective: str, *, scope: list[str] | None = None) -> MemoryAdvice:
        records = self.repository.retrieve(objective, scope or [], limit=self.limit)
        return MemoryAdvice(
            query=objective,
            record_ids=[str(record.id) for record in records],
            excerpts=[record.content[:500] for record in records],
        )
