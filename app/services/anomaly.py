def detect_anomalies(items: list[dict]) -> list[dict]:
    """
    Возвращает список словарей:
      {"index": int, "item": dict, "anomalies": [str], "needs_clarification": bool}
    """
    result = []
    # индексы по parent_model для группировки
    parents = {}
    for idx, item in enumerate(items):
        pm = item.get("parent_model")
        if pm:
            parents.setdefault(pm, []).append(idx)

    for idx, item in enumerate(items):
        problems = []
        needs_clarification = False

        # 1. Нет цены
        if item.get("price_cny") is None:
            problems.append("MISSING_PRICE")
            needs_clarification = True  # цену нельзя генерить

        # 2. Нет названия / описания — Enricher догенерирует сам
        if not item.get("title_ru"):
            problems.append("MISSING_TITLE")
        if not item.get("description_ru"):
            problems.append("MISSING_DESCRIPTION")

        # 3. Несколько вариантов на одну карточку
        pm = item.get("parent_model")
        if pm and len(parents.get(pm, [])) > 1:
            problems.append("MULTIPLE_VARIANTS")
            # уточнение не нужно, просто помечаем

        # 4. Несколько товаров на карточку — эвристика:
        #    если у товара нет модели, но есть title — возможно, это кусок карточки
        #    (упрощённо: если model пустой и нет parent_model — подозрительно)
        if not item.get("model") and not pm:
            problems.append("SUSPECT_MULTI_PRODUCT")
            needs_clarification = True

        result.append({
            "index": idx,
            "item": item,
            "anomalies": problems,
            "needs_clarification": needs_clarification,
        })
    return result
