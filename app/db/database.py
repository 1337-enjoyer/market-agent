import aiosqlite
import os

DB_PATH = "storage/market.db"


async def init_db():
    os.makedirs("storage", exist_ok=True)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                job_id TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'other',
                model TEXT,
                title_original TEXT,
                title_ru TEXT,
                description_ru TEXT,
                price_cny REAL,
                variant TEXT,
                parent_id INTEGER,
                attributes TEXT,
                anomalies TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.commit()


async def save_products(
        user_id: int, job_id: str, items: list[dict]) -> list[int]:
    """Сохраняет товары, возвращает их id в БД (для parent_id)."""
    ids = []
    async with aiosqlite.connect(DB_PATH) as db:
        for item in items:
            import json
            cursor = await db.execute(
                """INSERT INTO products
                   (user_id, job_id, category, model, title_original, title_ru,
                    description_ru, price_cny, variant, attributes, anomalies)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    user_id,
                    job_id,
                    item.get("category") or "other",
                    item.get("model"),
                    item.get("title_original"),
                    item.get("title_ru"),
                    item.get("description_ru"),
                    item.get("price_cny"),
                    item.get("variant"),
                    json.dumps(item.get("attributes")
                               or {}, ensure_ascii=False),
                    json.dumps(item.get("anomalies")
                               or [], ensure_ascii=False),
                ),
            )
            ids.append(cursor.lastrowid)
        await db.commit()
    return ids


async def get_products_by_job(user_id: int, job_id: str) -> list[dict]:
    query = (
        "SELECT * FROM products "
        "WHERE user_id = ? AND job_id = ? "
        "ORDER BY category, id"
    )

    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(query, (user_id, job_id))
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def get_user_jobs_detailed(user_id: int) -> list[dict]:
    """Список job'ов юзера с датой и количеством товаров."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            """SELECT job_id,
                      COUNT(*) as items_count,
                      MAX(created_at) as created_at,
                      GROUP_CONCAT(DISTINCT category) as categories
               FROM products
               WHERE user_id = ?
               GROUP BY job_id
               ORDER BY created_at DESC""",
            (user_id,),
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]
