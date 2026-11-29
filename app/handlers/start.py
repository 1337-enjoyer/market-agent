from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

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


@router.callback_query(lambda c: c.data == 'upload_pdf')
async def cb_upload_pdf(cb: CallbackQuery, state: FSMContext):
    await state.set_state(UploadStates.waiting_pdf)
    await cb.message.answer('📥 Жду PDF файл. Кинь его сюда.')
    await cb.answer()
