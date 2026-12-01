from app.agents.base import PipelineContext
from app.skills import get_skill


class EnrichmentAgent:
    """Догенерирует названия и описания, если их нет."""

    name = "enrichment"

    async def run(self, ctx: PipelineContext) -> PipelineContext:
        if not ctx.items:
            return ctx
        ctx.items = await get_skill("enrich_items")(ctx.items)
        return ctx
