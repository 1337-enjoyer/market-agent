from app.agents.base import PipelineContext
from app.skills import get_skill


class AnomalyAgent:
    """Размечает аномалии по каждому товару."""

    name = "anomaly"

    async def run(self, ctx: PipelineContext) -> PipelineContext:
        if not ctx.items:
            return ctx
        ctx.anomalies = await get_skill("detect_anomalies")(ctx.items)
        return ctx
