from .advisor import MemoryAdvice, MemoryAdvisor
from .models import LessonCandidate, MemoryContradiction, MemoryEpisode, MemoryProvenance, MemoryRecord
from .repository import FileMemoryRepository, InMemoryMemoryRepository, MemoryConflictError, MemoryCorruptionError


def __getattr__(name: str):
    if name == "PostgresMemoryRepository":
        from .postgres import PostgresMemoryRepository

        return PostgresMemoryRepository
    raise AttributeError(name)

__all__ = [
    "FileMemoryRepository",
    "InMemoryMemoryRepository",
    "MemoryAdvice",
    "MemoryAdvisor",
    "LessonCandidate",
    "MemoryConflictError",
    "MemoryContradiction",
    "MemoryCorruptionError",
    "MemoryEpisode",
    "MemoryProvenance",
    "MemoryRecord",
    "PostgresMemoryRepository",
]
