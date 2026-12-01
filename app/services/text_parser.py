import json

from openai import AsyncOpenAI

from app.config import API_BASE_URL, PROXYAPI_KEY, TEXT_MODEL

client = AsyncOpenAI(api_key=PROXYAPI_KEY, base_url=API_BASE_URL)
MODEL = TEXT_MODEL

PROMPT = """Ты — парсер товарных данных. На вход подаётся произвольный текст
(прайс-лист, переписка, описание каталога). Извлеки ВСЕ товары и верни JSON:
{"items": [...]}.

Для каждого товара:
- model: артикул/модель (строка) или null
- title_original: исходное название
- title_ru: название на русском (переведи, если нужно)
- description_ru: краткое описание на русском (1-2 предложения)
- price_cny: цена в юанях (число) или null
- category: широкая категория (например: "сантехника", "мебель", "электроника", "освещение", "декор", "прочее")
- product_type: узкий тип товара
- attributes: объект с характеристиками (если нет — {})
- variant: вариант (цвет и т.д.) или null
- parent_model: базовая модель, если это вариант другого товара, иначе null

Правила:
- Если несколько вариантов одного товара — отдельные записи с одинаковым parent_model.
- Если несколько независимых товаров — отдельные записи, parent_model: null.
- НЕ ВЫДУМЫВАЙ цену. Не указана — null.
- Верни СТРОГО JSON.
"""


async def parse_text(text: str) -> list[dict]:
    if not text or not text.strip():
        return []

    for _ in range(2):
        response = await client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": PROMPT},
                {"role": "user", "content": text},
            ],
            response_format={"type": "json_object"},
            max_completion_tokens=2000,
        )
        content = response.choices[0].message.content
        try:
            data = json.loads(content or "")
        except (json.JSONDecodeError, TypeError):
            continue
        items = data.get("items")
        if isinstance(items, list):
            return items
    return []
