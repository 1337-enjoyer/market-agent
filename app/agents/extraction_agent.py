from app.agents.base import PipelineContext
from app.skills import get_skill


class ExtractionAgent:
    """Превращает вход (PDF/текст) в список товаров."""

    name = "extraction"

    async def run(self, ctx: PipelineContext) -> PipelineContext:
        if ctx.source_type == "pdf":
            ctx.items = await get_skill("extract_from_pdf")(
                ctx.meta["pdf_path"], ctx.job_id
            )
        elif ctx.source_type == "text":
            ctx.items = await get_skill("extract_from_text")(
                ctx.meta["text"]
            )
        else:
            raise ValueError(f"Неподдерживаемый source_type: {ctx.source_type}")
        return ctx
