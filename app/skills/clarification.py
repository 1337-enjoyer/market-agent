"""Построение очереди уточнений по аномалиям.

Политика: цена НИКОГДА не додумывается — всегда спрашиваем.
Остальные прецеденты (название, варианты, мультитовар, метаданные)
сопровождаются вопросом «что делать».
"""
from app.skills.registry import skill


@skill("build_clarification_queue")
async def build_clarification_queue(items: list[dict]) -> list[dict]:
    questions: list[dict] = []
    seen_variants: set[str] = set()

    for idx, item in enumerate(items):
        anomalies = item.get("anomalies") or []
        title = (
            item.get("title_ru")
            or item.get("title_original")
            or item.get("model")
            or f"#{idx}"
        )

        if "MISSING_PRICE" in anomalies:
            questions.append({
                "type": "price",
                "anomaly": "MISSING_PRICE",
                "item_index": idx,
                "text": (
                    f"⚠️ Товар {item.get('model') or '?'} — {title} — "
                    f"без цены. Укажи цену или пропусти."
                ),
            })

        if "MISSING_TITLE" in anomalies:
            questions.append({
                "type": "title",
                "anomaly": "MISSING_TITLE",
                "item_index": idx,
                "text": (
                    f"⚠️ У товара #{idx} не удалось сгенерировать название. "
                    f"Введи название вручную или пропусти."
                ),
            })

        if "MULTIPLE_VARIANTS" in anomalies:
            pm = item.get("parent_model")
            if pm and pm not in seen_variants:
                seen_variants.add(pm)
                questions.append({
                    "type": "variants",
                    "anomaly": "MULTIPLE_VARIANTS",
                    "parent_model": pm,
                    "text": (
                        f"🧩 Товары с базовой моделью `{pm}` — это варианты "
                        f"одной карточки? Сгруппировать в одну карточку "
                        f"или оставить отдельно?"
                    ),
                })

        if "SUSPECT_MULTI_PRODUCT" in anomalies:
            questions.append({
                "type": "multi_product",
                "anomaly": "SUSPECT_MULTI_PRODUCT",
                "item_index": idx,
                "text": (
                    f"❓ Товар #{idx} без модели — это отдельный товар "
                    f"или часть карточки?"
                ),
            })

        if "MISSING_METADATA" in anomalies:
            questions.append({
                "type": "metadata",
                "anomaly": "MISSING_METADATA",
                "item_index": idx,
                "text": (
                    f"🏷 У товара #{idx} нет метаданных. "
                    f"Сгенерировать характеристики или оставить пустыми?"
                ),
            })

    return questions
