from aiogram.fsm.state import State, StatesGroup


class UploadStates(StatesGroup):
    waiting_pdf = State()


class ClarifyStates(StatesGroup):
    waiting_price = State()
    waiting_title = State()