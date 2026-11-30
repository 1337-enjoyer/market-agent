def detect_anomalies(items: list[dict]) -> list[dict]:
    result = []
    parents = {}
    for idx, item in enumerate(items):
        pm = item.get("parent_model")
        if pm:
            parents.setdefault(pm, []).append(idx)

    for idx, item in enumerate(items):
        problems = []
        needs_clarification = False

        if item.get("price_cny") is None:
            problems.append("MISSING_PRICE")
            needs_clarification = True

        if not item.get("title_ru"):
            problems.append("MISSING_TITLE")
            needs_clarification = True

        if not item.get("description_ru"):
            problems.append("MISSING_DESCRIPTION")

        pm = item.get("parent_model")
        if pm and len(parents.get(pm, [])) > 1:
            problems.append("MULTIPLE_VARIANTS")
            needs_clarification = True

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
