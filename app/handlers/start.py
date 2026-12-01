from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.keyboards.main import main_menu
from app.states import UploadStates

router = Router()

GREETING = (
    "Привет! Я помощник по добавлению товаров на маркетплейс.\n"
    "Пришли PDF, текстовый файл, ссылку Google Drive или просто текст — "
    "я извлеку товары, догенерирую описания и уточню спорные моменты."
)


@router.message(Command('start'))
async def cmd_start(msg: Message):
    await msg.answer(GREETING, reply_markup=main_menu())


@router.callback_query(lambda c: c.data == "upload_pdf")
async def cb_upload_pdf(cb: CallbackQuery, state: FSMContext):
    await state.set_state(UploadStates.waiting_pdf)
    await cb.message.answer(
        "📥 Пришли данные о товарах:\n\n"
        "• PDF файлом — до 20 МБ (лимит Telegram).\n"
        "• Текстовый файл (.txt/.csv/.md).\n"
        "• Ссылку на Google Drive (доступ «всем по ссылке»).\n"
        "• Или просто текст со списком товаров."
    )
    await cb.answer()


@router.message(F.text | F.photo | F.sticker | F.voice | F.video | F.audio | F.document)
async def fallback(msg: Message):
    await msg.answer(GREETING, reply_markup=main_menu())
