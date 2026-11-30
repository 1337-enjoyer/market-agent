from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.keyboards.main import main_menu
from app.states import UploadStates

router = Router()


@router.message(Command('start'))
async def cmd_start(msg: Message):
    await msg.answer(
        'Привет! Я парсер каталогов.\n'
        'Жми кнопку ниже и кидай PDF — вытащу товары, цены и характеристики.',
        reply_markup=main_menu(),
    )


@router.callback_query(lambda c: c.data == "upload_pdf")
async def cb_upload_pdf(cb: CallbackQuery, state: FSMContext):
    await state.set_state(UploadStates.waiting_pdf)
    await cb.message.answer(
        "📥 Пришли PDF файлом или ссылкой.\n\n"
        "• Файл — до 20 МБ (лимит Telegram).\n"
        "• Если файл больше 20 МБ — загрузи на Google Drive, "
        "открой доступ «всем, у кого есть ссылка», и пришли ссылку сюда."
    )
    await cb.answer()


@router.message(F.text | F.photo | F.sticker | F.voice | F.video | F.audio | F.document)
async def fallback(msg: Message):
    await msg.answer(
        "Привет! Я парсер каталогов.\n"
        "Жми кнопку ниже и кидай PDF — вытащу товары, цены и характеристики.",
        reply_markup=main_menu(),
    )
