from aiogram import Router
from aiogram.filters import CommandStart, Command
from aiogram.types import Message

router = Router(name="start_router")


@router.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        f"Здарова, {message.from_user.first_name}! 👋\n"
        f"Я твой новый бот. Напиши /help для списка команд."
    )


@router.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(
        "Доступные команды:\n"
        "/start — Запуск\n"
        "/help — Это сообщение\n\n"
        "А ещё я повторяю всё, что ты напишешь (пока что)."
    )
