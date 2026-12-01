import json
import os

from app.db.database import replace_job_products
from app.skills.categorization import DEFAULT_CATEGORY, safe_name
from app.skills.registry import skill


@skill("persist_job")
async def persist_job(
        user_id: int,
        job_id: str,
        items: list[dict],
        output_root: str = "storage/processed",
) -> tuple[dict[str, list[dict]], str]:
    groups: dict[str, list[dict]] = {}
    for item in items:
        category = (item.get("category") or DEFAULT_CATEGORY).strip()
        category = category or DEFAULT_CATEGORY
        groups.setdefault(category, []).append(item)

    out_dir = f"{output_root}/{job_id}"
    os.makedirs(out_dir, exist_ok=True)
    for category, cat_items in groups.items():
        path = f"{out_dir}/{safe_name(category)}.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(cat_items, f, ensure_ascii=False, indent=2)

    await replace_job_products(user_id, job_id, items)
    return groups, out_dir
