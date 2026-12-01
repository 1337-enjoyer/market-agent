from app.agents.base import PipelineContext
from app.skills import get_skill


class ClarificationAgent:
    """Строит очередь уточнений у пользователя по найденным аномалиям."""

    name = "clarification"

    async def run(self, ctx: PipelineContext) -> PipelineContext:
        if not ctx.items:
            return ctx
        ctx.questions = await get_skill("build_clarification_queue")(
            ctx.items
        )
        return ctx
