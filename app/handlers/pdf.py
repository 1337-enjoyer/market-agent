import os
from aiogram import Router, F, Bot
from aiogram.types import Message
from aiogram.fsm.context import FSMContext

from app.states import UploadStates
from app.services.downloader import download_from_gdrive

router = Router()

MAX_TG_FILE_MB = 20


@router.message(UploadStates.waiting_pdf, F.document)
async def handle_pdf(msg: Message, bot: Bot):
    doc = msg.document

    if not doc.file_name.lower().endswith(".pdf"):
        await msg.answer(f"❌ Это не PDF: `{doc.file_name}`. Кинь .pdf.", parse_mode="Markdown")
        return

    size_mb = doc.file_size / 1024 / 1024
    if size_mb > MAX_TG_FILE_MB:
        await msg.answer(
            f"⚠️ Файл {size_mb:.0f} МБ. Telegram не даёт ботам качать больше "
            f"{MAX_TG_FILE_MB} МБ.\n\n"
            f"Загрузи PDF на Google Drive, открой доступ «всем, у кого есть ссылка», "
            f"и пришли эту ссылку сюда."
        )
        return

    await msg.answer("📥 Скачиваю файл...")
    os.makedirs("storage/raw", exist_ok=True)
    pdf_path = f"storage/raw/{msg.message_id}.pdf"
    file = await bot.get_file(doc.file_id)
    await bot.download_file(file.file_path, pdf_path)

    await msg.answer(f"✅ Принял `{doc.file_name}` ({size_mb:.1f} МБ).")


@router.message(UploadStates.waiting_pdf, F.text)
async def handle_gdrive_link(msg: Message):
    url = msg.text.strip()

    if "drive.google.com" not in url and "docs.google.com" not in url:
        await msg.answer(
            "🤔 Жду PDF файл (до 20 МБ) или ссылку на **Google Drive**.",
            parse_mode="Markdown",
        )
        return

    await msg.answer("📥 Скачиваю с Google Drive...")

    os.makedirs("storage/raw", exist_ok=True)
    pdf_path = f"storage/raw/{msg.message_id}.pdf"

    try:
        download_from_gdrive(url, pdf_path)
    except Exception as e:
        await msg.answer(f"❌ Не смог скачать: `{e}`", parse_mode="Markdown")
        return

    size_mb = os.path.getsize(pdf_path) / 1024 / 1024
    await msg.answer(f"✅ Скачал с Google Drive ({size_mb:.1f} МБ).")


@router.message(UploadStates.waiting_pdf)
async def handle_wrong_input(msg: Message):
    await msg.answer("🤔 Жду PDF файл или ссылку на Google Drive.")
