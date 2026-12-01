from app.agents.anomaly_agent import AnomalyAgent
from app.agents.base import PipelineContext
from app.agents.clarification_agent import ClarificationAgent
from app.agents.enrichment_agent import EnrichmentAgent
from app.agents.extraction_agent import ExtractionAgent
from app.agents.storage_agent import StorageAgent


class Pipeline:
    """Оркестратор: prepare до уточнений, finalize после ответов."""

    def __init__(self) -> None:
        self._prepare_agents = [
            ExtractionAgent(),
            EnrichmentAgent(),
            AnomalyAgent(),
            ClarificationAgent(),
        ]
        self._storage_agent = StorageAgent()

    async def prepare(self, ctx: PipelineContext) -> PipelineContext:
        for agent in self._prepare_agents:
            ctx = await agent.run(ctx)
            if not ctx.items:
                break
        return ctx

    async def finalize(self, ctx: PipelineContext) -> PipelineContext:
        return await self._storage_agent.run(ctx)


pipeline = Pipeline()
