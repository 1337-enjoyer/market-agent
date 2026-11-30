from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="📄 Загрузить PDF", callback_data="upload_pdf")],
        [InlineKeyboardButton(
            text="📂 Мои результаты", callback_data="list_jobs")],
    ])


def price_clarification_keyboard(
        item_index: int, job_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="✏️ Указать цену",
                callback_data=f"setprice:{job_id}:{item_index}",
            ),
            InlineKeyboardButton(
                text="⏭ Пропустить",
                callback_data=f"skipprice:{job_id}:{item_index}",
            ),
        ],
    ])


def final_actions_keyboard(job_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📥 Скачать результат",
                              callback_data=f"download:{job_id}")],
    ])


def jobs_list_keyboard(jobs: list[dict]) -> InlineKeyboardMarkup:
    buttons = []
    for j in jobs:
        # job_id, дата, кол-во товаров
        date = j["created_at"][:16] if j["created_at"] else "?"
        label = f"🗂 {date} — {j['items_count']} тов."
        buttons.append([
            InlineKeyboardButton(
                text=label,
                callback_data=f"job:{j['job_id']}",
            )
        ])
    return InlineKeyboardMarkup(inline_keyboard=buttons)
