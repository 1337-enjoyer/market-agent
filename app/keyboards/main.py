from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📄 Загрузить PDF",
                              callback_data="upload_pdf")],
        [InlineKeyboardButton(text="📂 Мои результаты",
                              callback_data="list_jobs")],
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
        date = j["created_at"][:16] if j["created_at"] else "?"
        label = f"🗂 {date} — {j['items_count']} тов."
        buttons.append([
            InlineKeyboardButton(
                text=label, callback_data=f"job:{j['job_id']}")
        ])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def variants_clarification_keyboard(
        job_id: str, parent_model: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="📦 Сгруппировать в одну карточку",
                callback_data=f"groupvariants:{job_id}:{parent_model}",
            ),
            InlineKeyboardButton(
                text="🔀 Оставить отдельно",
                callback_data=f"splitvariants:{job_id}:{parent_model}",
            ),
        ],
    ])


def multi_product_clarification_keyboard(
        job_id: str, item_index: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="✅ Отдельный товар",
                callback_data=f"singleproduct:{job_id}:{item_index}",
            ),
            InlineKeyboardButton(
                text="🧩 Часть карточки",
                callback_data=f"partofcard:{job_id}:{item_index}",
            ),
        ],
    ])


def missing_title_keyboard(
        job_id: str, item_index: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="✏️ Ввести название",
                callback_data=f"settitle:{job_id}:{item_index}",
            ),
            InlineKeyboardButton(
                text="⏭ Пропустить",
                callback_data=f"skiptitle:{job_id}:{item_index}",
            ),
        ],
    ])


def metadata_clarification_keyboard(
        job_id: str, item_index: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="🏷 Сгенерировать",
                callback_data=f"genmetadata:{job_id}:{item_index}",
            ),
            InlineKeyboardButton(
                text="⏭ Оставить пустыми",
                callback_data=f"skipmetadata:{job_id}:{item_index}",
            ),
        ],
    ])
