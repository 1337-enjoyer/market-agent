"""Базовые контракты пайплайна: контекст задачи и интерфейс агента."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass
class PipelineContext:
    """Единый контекст, который передаётся между агентами."""

    user_id: int
    job_id: str
    source_type: str = "pdf"  # pdf | text
    items: list[dict] = field(default_factory=list)
    anomalies: list[dict] = field(default_factory=list)
    questions: list[dict] = field(default_factory=list)
    categories: dict[str, list[dict]] = field(default_factory=dict)
    output_dir: str | None = None
    meta: dict[str, Any] = field(default_factory=dict)


class Agent(Protocol):
    """Контракт шага пайплайна."""

    name: str

    async def run(self, ctx: PipelineContext) -> PipelineContext:
        ...
