import json
import os

from dotenv import load_dotenv
from openai import AsyncOpenAI

load_dotenv()

client = AsyncOpenAI(
    api_key=os.getenv("PROXYAPI_KEY"),
    base_url=os.getenv("API_BASE_URL"),
)
MODEL = "openai/gpt-4o-mini"


async def enrich_items(items: list[dict]) -> list[dict]:
    """Догенерирует title_ru и description_ru, если пусто. Цену НЕ трогает."""
    to_enrich = [
        {"index": i, "title_original": it.get(
            "title_original"), "model": it.get("model")}
        for i, it in enumerate(items)
        if not (it.get("description_ru") or "").strip()
    ]
    if not to_enrich:
        return items

    prompt = f"""Ты — копирайтер каталога сантехники.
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
    data = json.loads(response.choices[0].message.content)
    for enriched in data.get("items", []):
        idx = enriched["index"]
        if not items[idx].get("title_ru"):
            items[idx]["title_ru"] = enriched.get("title_ru")
        if not items[idx].get("description_ru"):
            items[idx]["description_ru"] = enriched.get("description_ru")
    return items
