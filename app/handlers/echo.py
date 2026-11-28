from aiogram import Router, F
from aiogram.types import Message

router = Router(name="echo_router")


@router.message(F.text & ~F.text.startswith("/"))
async def echo_handler(message: Message):
    await message.answer(f"Ты написал: {message.text}")
