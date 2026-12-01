import json

from openai import AsyncOpenAI

from app.config import API_BASE_URL, PROXYAPI_KEY, TEXT_MODEL

client = AsyncOpenAI(api_key=PROXYAPI_KEY, base_url=API_BASE_URL)
MODEL = TEXT_MODEL


async def enrich_items(items: list[dict]) -> list[dict]:
    """Догенерирует title_ru и description_ru, если пусто. Цену НЕ трогает."""
    to_enrich = [
        {"index": i, "title_original": it.get("title_original"),
         "model": it.get("model")}
        for i, it in enumerate(items)
        if not (it.get("description_ru") or "").strip()
    ]
    if not to_enrich:
        return items

    prompt = f"""Ты — копирайтер товарных каталогов.
Для каждого товара ниже сгенерируй title_ru (перевод названия) и description_ru (1-2 предложения).
НЕ ВЫДУМЫВАЙ цену. НЕ ВЫДУМЫВАЙ характеристики, которых нет.
Верни JSON: {{"items": [{{"index": int, "title_ru": str, "description_ru": str}}]}}

Товары:
{json.dumps(to_enrich, ensure_ascii=False)}
"""

    response = await client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
        max_completion_tokens=2000,
    )
    content = response.choices[0].message.content
    try:
        data = json.loads(content or "")
    except (json.JSONDecodeError, TypeError):
        return items
    for enriched in data.get("items", []):
        idx = enriched.get("index")
        if idx is None or idx >= len(items):
            continue
        if not items[idx].get("title_ru"):
            items[idx]["title_ru"] = enriched.get("title_ru")
        if not items[idx].get("description_ru"):
            items[idx]["description_ru"] = enriched.get("description_ru")
    return items


async def enrich_attributes(items: list[dict], indices: list[int]) -> list[dict]:
    """Догенерирует attributes для указанных товаров. Цену НЕ трогает."""
    targets = [
        {
            "index": i,
            "title_ru": items[i].get("title_ru"),
            "title_original": items[i].get("title_original"),
            "category": items[i].get("category"),
            "product_type": items[i].get("product_type"),
        }
        for i in indices
        if 0 <= i < len(items)
    ]
    if not targets:
        return items

    prompt = f"""Ты — специалист по карточкам товаров для маркетплейса.
Для каждого товара сгенерируй разумные характеристики (attributes) в виде объекта
"ключ": "значение" на русском языке (тип, материал, назначение и т.п.).
НЕ ВЫДУМЫВАЙ цену и не добавляй поле цены.
Верни JSON: {{"items": [{{"index": int, "attributes": {{...}}}}]}}

Товары:
{json.dumps(targets, ensure_ascii=False)}
"""

    response = await client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
        max_completion_tokens=2000,
    )
    content = response.choices[0].message.content
    try:
        data = json.loads(content or "")
    except (json.JSONDecodeError, TypeError):
        return items
    for enriched in data.get("items", []):
        idx = enriched.get("index")
        if idx is None or idx >= len(items):
            continue
        attrs = enriched.get("attributes")
        if isinstance(attrs, dict):
            items[idx]["attributes"] = attrs
    return items
