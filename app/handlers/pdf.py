import json
import os
import uuid

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, FSInputFile, Message

from app.db.database import get_user_jobs_detailed, save_products
from app.keyboards.main import (
    final_actions_keyboard,
    jobs_list_keyboard,
    price_clarification_keyboard,
)
from app.services.anomaly import detect_anomalies
from app.services.downloader import download_from_gdrive
from app.services.enricher import enrich_items
from app.services.pdf_parser import parse_pdf
from app.states import ClarifyStates, UploadStates

router = Router()
MAX_TG_FILE_MB = 20

# временное хранилище задач в памяти: job_id -> {"items": [...], "user_id": ...}
JOBS: dict[str, dict] = {}


# ---------- Приём файла ----------

@router.message(UploadStates.waiting_pdf, F.document)
async def handle_pdf(msg: Message, bot: Bot):
    doc = msg.document
    if not doc.file_name.lower().endswith(".pdf"):
        await msg.answer(f"❌ Это не PDF: `{doc.file_name}`.", parse_mode="Markdown")
        return

    size_mb = doc.file_size / 1024 / 1024
    if size_mb > MAX_TG_FILE_MB:
        await msg.answer(
            f"⚠️ Файл {size_mb:.0f} МБ. Telegram не даёт ботам качать больше "
            f"{MAX_TG_FILE_MB} МБ.\n\nЗагрузи PDF на Google Drive, открой доступ "
            f"«всем, у кого есть ссылка», и пришли ссылку сюда."
        )
        return

    await msg.answer("📥 Скачиваю файл...")
    os.makedirs("storage/raw", exist_ok=True)
    pdf_path = f"storage/raw/{msg.message_id}.pdf"
    file = await bot.get_file(doc.file_id)
    await bot.download_file(file.file_path, pdf_path)

    await _process_pdf(msg, pdf_path)


# ---------- Приём ссылки ----------

@router.message(UploadStates.waiting_pdf, F.text)
async def handle_gdrive_link(msg: Message):
    url = msg.text.strip()
    if "drive.google.com" not in url and "docs.google.com" not in url:
        await msg.answer("🤔 Жду PDF файл (до 20 МБ) или ссылку на Google Drive.")
        return

    await msg.answer("📥 Скачиваю с Google Drive...")
    os.makedirs("storage/raw", exist_ok=True)
    pdf_path = f"storage/raw/{msg.message_id}.pdf"
    try:
        download_from_gdrive(url, pdf_path)
    except Exception as e:
        await msg.answer(f"❌ Не смог скачать: `{e}`", parse_mode="Markdown")
        return

    await _process_pdf(msg, pdf_path)


# ---------- Общая обработка ----------

async def _process_pdf(msg: Message, pdf_path: str):
    """Парсинг → аномалии → уточнения → сохранение. PDF удаляется в конце."""
    try:
        await msg.answer("🔍 Парсинг страниц...")

        try:
            items = await parse_pdf(pdf_path, msg.message_id)
        except Exception as e:
            await msg.answer(f"❌ Ошибка парсинга: `{e}`", parse_mode="Markdown")
            return

        if not items:
            await msg.answer("🤷 Не нашёл товаров в этом PDF.")
            return

        await msg.answer(f"📝 Догенерирую описания ({len(items)} товаров)...")
        try:
            items = await enrich_items(items)
        except Exception as e:
            await msg.answer(f"⚠️ Enricher упал: {e}. Продолжаю без описаний.")

        anomalies = detect_anomalies(items)

        job_id = uuid.uuid4().hex[:12]
        for a in anomalies:
            items[a["index"]]["anomalies"] = a["anomalies"]
        JOBS[job_id] = {"items": items, "user_id": msg.from_user.id}

        await save_products(msg.from_user.id, job_id, items)

        price_anomalies = [
            a for a in anomalies if "MISSING_PRICE" in a["anomalies"]]
        if price_anomalies:
            await msg.answer(
                f"⚠️ Найдено {len(price_anomalies)} товаров без цены.\n"
                f"Цену я не могу сгенерировать — укажи её для каждого или пропусти."
            )
            for a in price_anomalies:
                it = a["item"]
                await msg.answer(
                    f"• `{it.get('model') or '?'}` — {it.get('title_ru') or it.get('title_original')}",
                    parse_mode="Markdown",
                    reply_markup=price_clarification_keyboard(
                        a["index"], job_id),
                )
        else:
            await _finalize_job(msg, job_id)
    finally:
        try:
            if os.path.exists(pdf_path):
                os.remove(pdf_path)
        except OSError:
            pass


# ---------- Обработка кнопок уточнения ----------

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
        price = float(msg.text.replace(",", ".").strip())
    except ValueError:
        await msg.answer("❌ Это не число. Введи цену числом, например: 1160")
        return

    job = JOBS.get(job_id)
    if not job:
        await msg.answer("❌ Задача не найдена.")
        await state.clear()
        return

    job["items"][idx]["price_cny"] = price
    # убираем аномалию
    if "MISSING_PRICE" in job["items"][idx].get("anomalies", []):
        job["items"][idx]["anomalies"].remove("MISSING_PRICE")

    await msg.answer(f"✅ Цена {price} ¥ записана для #{idx}.")
    await state.clear()

    # Проверяем, остались ли ещё без цены
    remaining = [
        i for i, it in enumerate(job["items"])
        if "MISSING_PRICE" in it.get("anomalies", [])
    ]
    if not remaining:
        await _finalize_job(msg, job_id)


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

    if job:
        remaining = [
            i for i, it in enumerate(job["items"])
            if "MISSING_PRICE" in it.get("anomalies", [])
        ]
        if not remaining:
            await _finalize_job(cb.message, job_id)


# ---------- Финализация: выгрузка по категориям ----------

async def _finalize_job(msg: Message, job_id: str):
    """Группирует по категориям, сохраняет на диск, отправляет файл."""
    job = JOBS.get(job_id)
    if not job:
        await msg.answer("❌ Задача не найдена.")
        return

    items = job["items"]

    # Группировка по категориям
    by_category: dict[str, list[dict]] = {}
    for it in items:
        cat = it.get("category") or "other"
        by_category.setdefault(cat, []).append(it)

    # Сохраняем на диск: storage/processed/{job_id}/{category}.json
    out_dir = f"storage/processed/{job_id}"
    os.makedirs(out_dir, exist_ok=True)
    for cat, cat_items in by_category.items():
        with open(f"{out_dir}/{cat}.json", "w", encoding="utf-8") as f:
            json.dump(cat_items, f, ensure_ascii=False, indent=2)

    # Отчёт
    cats_report = "\n".join(
        f"  • {c}: {len(v)}" for c, v in by_category.items())
    await msg.answer(
        f"✅ Готово!\n\n"
        f"📦 Всего товаров: {len(items)}\n"
        f"📂 По категориям:\n{cats_report}\n\n"
        f"💾 Сохранено: storage/processed/{job_id}/",
    )

    # Кнопка скачать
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

    # Отправляем все JSON-файлы по одному (без zip, чтобы не плодить зависимости)
    from aiogram.types import FSInputFile
    for filename in sorted(os.listdir(path)):
        if filename.endswith(".json"):
            await cb.message.answer_document(
                FSInputFile(f"{path}/{filename}", filename=filename)
            )
    await cb.answer()


@router.callback_query(F.data == "list_jobs")
async def cb_list_jobs(cb: CallbackQuery):
    jobs = await get_user_jobs_detailed(cb.from_user.id)
    if not jobs:
        await cb.message.answer("🤷 У тебя пока нет сохранённых результатов. Загрузи PDF сначала.")
        await cb.answer()
        return

    await cb.message.answer(
        f"📂 Твои результаты ({len(jobs)}):\nВыбери нужный:",
        reply_markup=jobs_list_keyboard(jobs),
    )
    await cb.answer()


@router.message(Command("jobs"))
async def cmd_jobs(msg: Message):
    """То же самое, но командой /jobs."""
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
        await cb.message.answer(f"❌ Файлы для `{job_id}` не найдены на диске.", parse_mode="Markdown")
        await cb.answer()
        return

    files = [f for f in sorted(os.listdir(path)) if f.endswith(".json")]
    if not files:
        await cb.message.answer(f"❌ В `{path}` нет JSON-файлов.", parse_mode="Markdown")
        await cb.answer()
        return

    await cb.message.answer(
        f"📤 Отправляю `{job_id}` ({len(files)} файлов)...",
        parse_mode="Markdown",
    )
    for filename in files:
        await cb.message.answer_document(
            FSInputFile(f"{path}/{filename}", filename=filename)
        )
    await cb.answer()
