import os
from aiogram import Router, F, Bot
from aiogram.types import Message
from aiogram.fsm.context import FSMContext

from app.states import UploadStates

router = Router()


@router.message(UploadStates.waiting_pdf, F.document)
async def handle_pdf(msg: Message, bot: Bot, state: FSMContext):
    doc = msg.document
    if not doc.file_name.lower().endswith(".pdf"):
        await msg.answer(
            f"❌ Это не PDF: `{doc.file_name}`.\n"
            f"Кинь файл с расширением .pdf.",
            parse_mode="Markdown",
        )
        return

    # Скачиваем
    await msg.answer("📥 Скачиваю файл...")
    os.makedirs("storage/raw", exist_ok=True)
    file = await bot.get_file(doc.file_id)
    pdf_path = f"storage/raw/{msg.message_id}.pdf"
    await bot.download_file(file.file_path, pdf_path)

    await msg.answer(
        f"✅ Принял `{doc.file_name}` ({doc.file_size // 1024} КБ).\n"
        f"Парсинг — в следующей части.",
        parse_mode="Markdown",
    )


@router.message(UploadStates.waiting_pdf)
async def handle_wrong_input(msg: Message):
    await msg.answer("🤔 Жду именно PDF файл. Прикрепи документ.")
