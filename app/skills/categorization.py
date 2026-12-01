from app.skills.registry import skill

DEFAULT_CATEGORY = "other"


def safe_name(value: str) -> str:
    value = (value or DEFAULT_CATEGORY).strip() or DEFAULT_CATEGORY
    return "".join(c if c.isalnum() or c in "-_" else "_" for c in value)


@skill("group_by_category")
async def group_by_category(items: list[dict]) -> dict[str, list[dict]]:
    groups: dict[str, list[dict]] = {}
    for item in items:
        category = (item.get("category") or DEFAULT_CATEGORY).strip()
        category = category or DEFAULT_CATEGORY
        groups.setdefault(category, []).append(item)
    return groups
