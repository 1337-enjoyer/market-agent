from app.agents.base import PipelineContext
from app.skills import get_skill


class StorageAgent:
    """Категоризация и сохранение результата (JSON по категориям + БД)."""

    name = "storage"

    def __init__(self, output_root: str = "storage/processed"):
        self.output_root = output_root

    async def run(self, ctx: PipelineContext) -> PipelineContext:
        groups, out_dir = await get_skill("persist_job")(
            ctx.user_id, ctx.job_id, ctx.items, self.output_root
        )
        ctx.categories = groups
        ctx.output_dir = out_dir
        return ctx
