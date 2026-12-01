def detect_anomalies(items: list[dict]) -> list[dict]:
    result = []
    parents = {}
    for idx, item in enumerate(items):
        pm = item.get("parent_model")
        if pm:
            parents.setdefault(pm, []).append(idx)

    for idx, item in enumerate(items):
        problems = []

        if item.get("price_cny") is None:
            problems.append("MISSING_PRICE")

        if not item.get("title_ru"):
            problems.append("MISSING_TITLE")

        if not (item.get("description_ru") or "").strip():
            problems.append("MISSING_DESCRIPTION")

        pm = item.get("parent_model")
        if pm and len(parents.get(pm, [])) > 1:
            problems.append("MULTIPLE_VARIANTS")

        # Несколько товаров на одну карточку: нет модели и нет родителя.
        if not item.get("model") and not pm:
            problems.append("SUSPECT_MULTI_PRODUCT")

        # Отсутствие метаданных о товаре.
        if not (item.get("attributes") or {}):
            problems.append("MISSING_METADATA")

        needs_clarification = any(
            code in problems
            for code in (
                "MISSING_PRICE",
                "MISSING_TITLE",
                "MULTIPLE_VARIANTS",
                "SUSPECT_MULTI_PRODUCT",
                "MISSING_METADATA",
            )
        )

        result.append({
            "index": idx,
            "item": item,
            "anomalies": problems,
            "needs_clarification": needs_clarification,
        })
    return result
