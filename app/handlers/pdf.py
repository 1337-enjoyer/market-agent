import asyncio
import os
import uuid

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, FSInputFile, Message

from app.agents import PipelineContext, pipeline
from app.config import MAX_TG_FILE_MB
from app.db.database import get_user_jobs_detailed, save_products
from app.keyboards.main import (
    final_actions_keyboard,
    jobs_list_keyboard,
    metadata_clarification_keyboard,
    missing_title_keyboard,
    multi_product_clarification_keyboard,
    price_clarification_keyboard,
    variants_clarification_keyboard,
)
from app.services.downloader import download_from_gdrive
from app.skills import get_skill
from app.states import ClarifyStates, UploadStates

router = Router()

TEXT_EXTENSIONS = (".txt", ".csv", ".md")

JOBS: dict[str, dict] = {}


def _is_text_file(name: str) -> bool:
    return name.lower().endswith(TEXT_EXTENSIONS)


def _is_gdrive_link(text: str) -> bool:
    return "drive.google.com" in text or "docs.google.com" in text


# ---------- Приём файла ----------

@router.message(UploadStates.waiting_pdf, F.document)
async def handle_document(msg: Message, bot: Bot):
    doc = msg.document
    name = doc.file_name or ""

    if _is_text_file(name):
        await _handle_text_file(msg, bot, doc, name)
        return

    if not name.lower().endswith(".pdf"):
        await msg.answer(
            "❌ Поддерживаются PDF и текстовые файлы "
            f"({', '.join(TEXT_EXTENSIONS)})."
        )
        return

    size_mb = (doc.file_size or 0) / 1024 / 1024
    if size_mb > MAX_TG_FILE_MB:
        await msg.answer(
            f"⚠️ Файл {size_mb:.0f} МБ. Telegram не даёт ботам качать больше "
            f"{MAX_TG_FILE_MB} МБ.\n\nЗагрузи PDF на Google Drive, открой "
            f"доступ «всем, у кого есть ссылка», и пришли ссылку сюда."
        )
        return

    await msg.answer("📥 Скачиваю файл...")
    os.makedirs("storage/raw", exist_ok=True)
    pdf_path = f"storage/raw/{msg.message_id}.pdf"
    file = await bot.get_file(doc.file_id)
    if not file.file_path:
        await msg.answer("❌ Не удалось получить файл из Telegram.")
        return
    await bot.download_file(file.file_path, pdf_path)

    await _process_pdf(msg, pdf_path)


async def _handle_text_file(msg: Message, bot: Bot, doc, name: str):
    size_mb = (doc.file_size or 0) / 1024 / 1024
    if size_mb > MAX_TG_FILE_MB:
        await msg.answer("⚠️ Текстовый файл слишком большой.")
        return

    os.makedirs("storage/raw", exist_ok=True)
    path = f"storage/raw/{msg.message_id}_{name}"
    file = await bot.get_file(doc.file_id)
    if not file.file_path:
        await msg.answer("❌ Не удалось получить файл из Telegram.")
        return
    await bot.download_file(file.file_path, path)
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
    finally:
        try:
            os.remove(path)
        except OSError:
            pass

    await _process_text(msg, text)


# ---------- Приём текста / ссылки ----------

@router.message(UploadStates.waiting_pdf, F.text)
async def handle_text_input(msg: Message):
    text = (msg.text or "").strip()
    if not text:
        await msg.answer("🤔 Пустое сообщение. Пришли данные о товарах.")
        return

    if _is_gdrive_link(text):
        await msg.answer("📥 Скачиваю с Google Drive...")
        os.makedirs("storage/raw", exist_ok=True)
        pdf_path = f"storage/raw/{msg.message_id}.pdf"
        try:
            await asyncio.to_thread(download_from_gdrive, text, pdf_path)
        except Exception as e:
            await msg.answer(f"❌ Не смог скачать: {e}")
            return
        await _process_pdf(msg, pdf_path)
        return

    await _process_text(msg, text)


@router.message(UploadStates.waiting_pdf)
async def handle_wrong_input(msg: Message):
    await msg.answer(
        "🤔 Жду PDF, текстовый файл, ссылку Google Drive "
        "или текст с товарами."
    )


# ---------- Обработка входа ----------

async def _process_pdf(msg: Message, pdf_path: str):
    try:
        await msg.answer("🔍 Парсинг страниц...")
        job_id = uuid.uuid4().hex[:12]
        ctx = PipelineContext(
            user_id=msg.from_user.id,
            job_id=job_id,
            source_type="pdf",
            meta={"pdf_path": pdf_path},
        )
        try:
            ctx = await pipeline.prepare(ctx)
        except Exception as e:
            await msg.answer(f"❌ Ошибка парсинга: {e}")
            return
        await _after_prepare(msg, ctx)
    finally:
        try:
            if os.path.exists(pdf_path):
                os.remove(pdf_path)
        except OSError:
            pass


async def _process_text(msg: Message, text: str):
    await msg.answer("🔍 Разбираю текст...")
    job_id = uuid.uuid4().hex[:12]
    ctx = PipelineContext(
        user_id=msg.from_user.id,
        job_id=job_id,
        source_type="text",
        meta={"text": text},
    )
    try:
        ctx = await pipeline.prepare(ctx)
    except Exception as e:
        await msg.answer(f"❌ Ошибка разбора текста: {e}")
        return
    await _after_prepare(msg, ctx)


async def _after_prepare(msg: Message, ctx: PipelineContext):
    if not ctx.items:
        await msg.answer("🤷 Не нашёл товаров во входных данных.")
        return

    JOBS[ctx.job_id] = {
        "items": ctx.items,
        "user_id": ctx.user_id,
        "questions": ctx.questions,
    }
    await save_products(ctx.user_id, ctx.job_id, ctx.items)

    await msg.answer(
        f"📝 Найдено товаров: {len(ctx.items)}. "
        f"Проверяю аномалии..."
    )
    await _ask_next_clarification(msg, ctx.job_id)


# ---------- Цепочка уточнений ----------

def _question_open(q: dict, items: list[dict]) -> bool:
    if q["type"] == "variants":
        pm = q.get("parent_model")
        return any(
            it.get("parent_model") == pm
            and "MULTIPLE_VARIANTS" in (it.get("anomalies") or [])
            for it in items
        )
    idx = q.get("item_index")
    if idx is None or idx >= len(items):
        return False
    return q["anomaly"] in (items[idx].get("anomalies") or [])


async def _render_question(msg: Message, job_id: str, q: dict):
    qtype = q["type"]
    if qtype == "price":
        await msg.answer(
            q["text"],
            reply_markup=price_clarification_keyboard(
                q["item_index"], job_id
            ),
        )
    elif qtype == "title":
        await msg.answer(
            q["text"],
            reply_markup=missing_title_keyboard(job_id, q["item_index"]),
        )
    elif qtype == "variants":
        await msg.answer(
            q["text"],
            reply_markup=variants_clarification_keyboard(
                job_id, q["parent_model"]
            ),
        )
    elif qtype == "multi_product":
        await msg.answer(
            q["text"],
            reply_markup=multi_product_clarification_keyboard(
                job_id, q["item_index"]
            ),
        )
    elif qtype == "metadata":
        await msg.answer(
            q["text"],
            reply_markup=metadata_clarification_keyboard(
                job_id, q["item_index"]
            ),
        )
    else:
        await msg.answer(q["text"])


async def _ask_next_clarification(msg: Message, job_id: str):
    job = JOBS.get(job_id)
    if not job:
        await msg.answer("❌ Задача не найдена.")
        return

    items = job["items"]
    for q in job.get("questions", []):
        if _question_open(q, items):
            await _render_question(msg, job_id, q)
            return

    await _finalize_job(msg, job_id)


# ---------- Обработчики уточнений ----------

@router.callback_query(F.data.startswith("setprice:"))
async def cb_set_price(cb: CallbackQuery, state: FSMContext):
    _, job_id, idx = cb.data.split(":")
    idx = int(idx)
    await state.set_state(ClarifyStates.waiting_price)
    await state.update_data(job_id=job_id, item_index=idx)
    await cb.message.answer(
        f"Введи цену в юанях (число) для товара #{idx}:"
    )
    await cb.answer()


@router.message(ClarifyStates.waiting_price, F.text)
async def handle_price_input(msg: Message, state: FSMContext):
    data = await state.get_data()
    job_id = data["job_id"]
    idx = data["item_index"]

    try:
        price = float((msg.text or "").replace(",", ".").strip())
    except ValueError:
        await msg.answer(
            "❌ Это не число. Введи цену числом, например: 1160"
        )
        return

    job = JOBS.get(job_id)
    if not job:
        await msg.answer("❌ Задача не найдена.")
        await state.clear()
        return

    job["items"][idx]["price_cny"] = price
    if "MISSING_PRICE" in job["items"][idx].get("anomalies", []):
        job["items"][idx]["anomalies"].remove("MISSING_PRICE")

    await msg.answer(f"✅ Цена {price} ¥ записана для #{idx}.")
    await state.clear()
    await _ask_next_clarification(msg, job_id)


@router.callback_query(F.data.startswith("skipprice:"))
async def cb_skip_price(cb: CallbackQuery):
    _, job_id, idx = cb.data.split(":")
    idx = int(idx)
    job = JOBS.get(job_id)
    if job:
        job["items"][idx]["anomalies"] = [
            a for a in job["items"][idx].get("anomalies", [])
            if a != "MISSING_PRICE"
        ]
        job["items"][idx]["price_skipped"] = True
    await cb.message.answer(f"⏭ Пропустил цену для #{idx}.")
    await cb.answer()
    await _ask_next_clarification(cb.message, job_id)


@router.callback_query(F.data.startswith("settitle:"))
async def cb_set_title(cb: CallbackQuery, state: FSMContext):
    _, job_id, idx = cb.data.split(":")
    idx = int(idx)
    await state.set_state(ClarifyStates.waiting_title)
    await state.update_data(job_id=job_id, item_index=idx)
    await cb.message.answer(f"Введи название для товара #{idx}:")
    await cb.answer()


@router.message(ClarifyStates.waiting_title, F.text)
async def handle_title_input(msg: Message, state: FSMContext):
    data = await state.get_data()
    job_id = data["job_id"]
    idx = data["item_index"]

    job = JOBS.get(job_id)
    if not job:
        await msg.answer("❌ Задача не найдена.")
        await state.clear()
        return

    job["items"][idx]["title_ru"] = (msg.text or "").strip()
    if "MISSING_TITLE" in job["items"][idx].get("anomalies", []):
        job["items"][idx]["anomalies"].remove("MISSING_TITLE")

    await msg.answer(f"✅ Название записано для #{idx}.")
    await state.clear()
    await _ask_next_clarification(msg, job_id)


@router.callback_query(F.data.startswith("skiptitle:"))
async def cb_skip_title(cb: CallbackQuery):
    _, job_id, idx = cb.data.split(":")
    idx = int(idx)
    job = JOBS.get(job_id)
    if job:
        job["items"][idx]["anomalies"] = [
            a for a in job["items"][idx].get("anomalies", [])
            if a != "MISSING_TITLE"
        ]
        job["items"][idx]["title_skipped"] = True
    await cb.message.answer(f"⏭ Пропустил название для #{idx}.")
    await cb.answer()
    await _ask_next_clarification(cb.message, job_id)


@router.callback_query(F.data.startswith("groupvariants:"))
async def cb_group_variants(cb: CallbackQuery):
    _, job_id, parent_model = cb.data.split(":")
    job = JOBS.get(job_id)
    if job:
        for it in job["items"]:
            if it.get("parent_model") == parent_model:
                it["card_group"] = parent_model
                it["anomalies"] = [
                    a for a in it.get("anomalies", [])
                    if a != "MULTIPLE_VARIANTS"
                ]
    await cb.message.answer(
        f"📦 Товары `{parent_model}` сгруппированы в одну карточку."
    )
    await cb.answer()
    await _ask_next_clarification(cb.message, job_id)


@router.callback_query(F.data.startswith("splitvariants:"))
async def cb_split_variants(cb: CallbackQuery):
    _, job_id, parent_model = cb.data.split(":")
    job = JOBS.get(job_id)
    if job:
        for it in job["items"]:
            if it.get("parent_model") == parent_model:
                it["anomalies"] = [
                    a for a in it.get("anomalies", [])
                    if a != "MULTIPLE_VARIANTS"
                ]
    await cb.message.answer(
        f"🔀 Товары `{parent_model}` оставлены отдельно."
    )
    await cb.answer()
    await _ask_next_clarification(cb.message, job_id)


@router.callback_query(F.data.startswith("singleproduct:"))
async def cb_single_product(cb: CallbackQuery):
    _, job_id, idx = cb.data.split(":")
    idx = int(idx)
    job = JOBS.get(job_id)
    if job:
        job["items"][idx]["anomalies"] = [
            a for a in job["items"][idx].get("anomalies", [])
            if a != "SUSPECT_MULTI_PRODUCT"
        ]
        job["items"][idx]["is_separate_product"] = True
    await cb.message.answer(f"✅ Товар #{idx} помечен как отдельный.")
    await cb.answer()
    await _ask_next_clarification(cb.message, job_id)


@router.callback_query(F.data.startswith("partofcard:"))
async def cb_part_of_card(cb: CallbackQuery):
    _, job_id, idx = cb.data.split(":")
    idx = int(idx)
    job = JOBS.get(job_id)
    if job:
        job["items"][idx]["anomalies"] = [
            a for a in job["items"][idx].get("anomalies", [])
            if a != "SUSPECT_MULTI_PRODUCT"
        ]
        job["items"][idx]["is_part_of_card"] = True
    await cb.message.answer(f"🧩 Товар #{idx} помечен как часть карточки.")
    await cb.answer()
    await _ask_next_clarification(cb.message, job_id)


@router.callback_query(F.data.startswith("genmetadata:"))
async def cb_gen_metadata(cb: CallbackQuery):
    _, job_id, idx = cb.data.split(":")
    idx = int(idx)
    job = JOBS.get(job_id)
    if job:
        try:
            await get_skill("generate_metadata")(job["items"], [idx])
            await cb.message.answer(
                f"🏷 Метаданные для #{idx} сгенерированы."
            )
        except Exception as e:
            await cb.message.answer(
                f"⚠️ Не удалось сгенерировать метаданные: {e}"
            )
        job["items"][idx]["anomalies"] = [
            a for a in job["items"][idx].get("anomalies", [])
            if a != "MISSING_METADATA"
        ]
    await cb.answer()
    await _ask_next_clarification(cb.message, job_id)


@router.callback_query(F.data.startswith("skipmetadata:"))
async def cb_skip_metadata(cb: CallbackQuery):
    _, job_id, idx = cb.data.split(":")
    idx = int(idx)
    job = JOBS.get(job_id)
    if job:
        job["items"][idx]["anomalies"] = [
            a for a in job["items"][idx].get("anomalies", [])
            if a != "MISSING_METADATA"
        ]
        job["items"][idx]["metadata_skipped"] = True
    await cb.message.answer(f"⏭ Метаданные для #{idx} оставлены пустыми.")
    await cb.answer()
    await _ask_next_clarification(cb.message, job_id)


# ---------- Финализация ----------

async def _finalize_job(msg: Message, job_id: str):
    job = JOBS.get(job_id)
    if not job:
        await msg.answer("❌ Задача не найдена.")
        return

    ctx = PipelineContext(
        user_id=job["user_id"],
        job_id=job_id,
        items=job["items"],
    )
    ctx = await pipeline.finalize(ctx)
    by_category = ctx.categories

    cats_report = "\n".join(
        f"  • {c}: {len(v)}" for c, v in by_category.items()
    )
    await msg.answer(
        f"✅ Готово!\n\n"
        f"📦 Всего товаров: {len(job['items'])}\n"
        f"📂 По категориям:\n{cats_report}\n\n"
        f"💾 Сохранено: {ctx.output_dir}/",
    )
    await msg.answer(
        "Забрать результат?",
        reply_markup=final_actions_keyboard(job_id),
    )


@router.callback_query(F.data.startswith("download:"))
async def cb_download(cb: CallbackQuery):
    job_id = cb.data.split(":")[1]
    path = f"storage/processed/{job_id}"
    if not os.path.exists(path):
        await cb.message.answer("❌ Файлы не найдены.")
        await cb.answer()
        return

    for filename in sorted(os.listdir(path)):
        if filename.endswith(".json"):
            await cb.message.answer_document(
                FSInputFile(f"{path}/{filename}", filename=filename)
            )
    await cb.answer()


# ---------- Мои результаты ----------

@router.callback_query(F.data == "list_jobs")
async def cb_list_jobs(cb: CallbackQuery):
    jobs = await get_user_jobs_detailed(cb.from_user.id)
    if not jobs:
        await cb.message.answer(
            "🤷 У тебя пока нет сохранённых результатов. "
            "Загрузи данные сначала."
        )
        await cb.answer()
        return

    await cb.message.answer(
        f"📂 Твои результаты ({len(jobs)}):\nВыбери нужный:",
        reply_markup=jobs_list_keyboard(jobs),
    )
    await cb.answer()


@router.message(Command("jobs"))
async def cmd_jobs(msg: Message):
    jobs = await get_user_jobs_detailed(msg.from_user.id)
    if not jobs:
        await msg.answer("🤷 У тебя пока нет сохранённых результатов.")
        return
    await msg.answer(
        f"📂 Твои результаты ({len(jobs)}):",
        reply_markup=jobs_list_keyboard(jobs),
    )


@router.callback_query(F.data.startswith("job:"))
async def cb_open_job(cb: CallbackQuery):
    job_id = cb.data.split(":")[1]
    path = f"storage/processed/{job_id}"

    if not os.path.exists(path):
        await cb.message.answer(
            f"❌ Файлы для `{job_id}` не найдены на диске."
        )
        await cb.answer()
        return

    files = [f for f in sorted(os.listdir(path)) if f.endswith(".json")]
    if not files:
        await cb.message.answer(f"❌ В `{path}` нет JSON-файлов.")
        await cb.answer()
        return

    await cb.message.answer(
        f"📤 Отправляю `{job_id}` ({len(files)} файлов)..."
    )
    for filename in files:
        await cb.message.answer_document(
            FSInputFile(f"{path}/{filename}", filename=filename)
        )
    await cb.answer()
