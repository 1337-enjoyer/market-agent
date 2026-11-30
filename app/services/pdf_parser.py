import base64
import json
import os
import shutil

import fitz
from dotenv import load_dotenv
from openai import AsyncOpenAI

load_dotenv()

client = AsyncOpenAI(
    api_key=os.getenv("PROXYAPI_KEY"),
    base_url=os.getenv("API_BASE_URL"),
)

MODEL = "openai/gpt-4o"

PROMPT = """Ты — универсальный парсер товарных каталогов. Перед тобой страница каталога на китайском языке.
Извлеки ВСЕ товары (модели) и верни JSON: {"items": [...]}.

Для каждого товара:
- model: артикул/модель (строка)
- title_original: название на китайском
- title_ru: перевод на русский
- description_ru: краткое описание на русском (1-2 предложения)
- price_cny: цена в юанях (число) или null
- category: широкая категория товара (например: "сантехника", "мебель", "электроника", "освещение", "декор", "прочее")
- product_type: узкий тип товара (например: "унитазы", "бачки", "диваны", "наушники", "люстры")
- attributes: объект с характеристиками
- variant: вариант (цвет и т.д.) или null
- parent_model: если это вариант другого товара (например, T08白色 при базовом T08) — укажи базовую модель (T08), иначе null

Правила:
- Если несколько вариантов (белый/серый) — ОТДЕЛЬНЫЕ записи, но с одинаковым parent_model.
- Если на странице несколько независимых товаров — отдельные записи, parent_model: null.
- Категорию и тип определяй по содержимому страницы (названия, картинки, контекст).
- Игнорируй QR-коды, общие слоганы и маркетинговый текст, не относящийся к конкретному товару.
- НЕ ВЫДУМЫВАЙ цену. Не видишь — null.
- Верни СТРОГО JSON.
"""


async def parse_page(image_path: str) -> list[dict]:
    with open(image_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()

    response = await client.chat.completions.create(
        model=MODEL,
        messages=[{
            "role": "user",
            "content": [
                {"type": "text", "text": PROMPT},
                {"type": "image_url", "image_url": {
                    "url": f"data:image/jpeg;base64,{b64}"}}
            ]
        }],
        response_format={"type": "json_object"},
        max_completion_tokens=2000,
    )
    data = json.loads(response.choices[0].message.content)
    return data.get("items", [])


async def parse_pdf(pdf_path: str, msg_id: int, progress_cb=None) -> list[dict]:
    """Парсит все страницы PDF. Временные JPG удаляются в конце (или при ошибке)."""
    doc = fitz.open(pdf_path)
    total = len(doc)
    pages_dir = f"storage/pages/{msg_id}"
    os.makedirs(pages_dir, exist_ok=True)

    all_items = []
    try:
        for i in range(total):
            page = doc[i]
            pix = page.get_pixmap(dpi=200)
            img_path = f"{pages_dir}/page_{i+1}.jpg"
            pix.save(img_path)

            items = await parse_page(img_path)
            all_items.extend(items)

            if progress_cb:
                await progress_cb(i + 1, total)
    finally:
        doc.close()
        if os.path.exists(pages_dir):
            shutil.rmtree(pages_dir, ignore_errors=True)

    return all_items
