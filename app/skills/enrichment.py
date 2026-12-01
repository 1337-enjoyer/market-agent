from app.services.enricher import enrich_attributes, enrich_items
from app.skills.registry import skill


@skill("enrich_items")
async def enrich_items_skill(items: list[dict]) -> list[dict]:
    return await enrich_items(items)


@skill("generate_metadata")
async def generate_metadata_skill(
        items: list[dict], indices: list[int]) -> list[dict]:
    return await enrich_attributes(items, indices)
