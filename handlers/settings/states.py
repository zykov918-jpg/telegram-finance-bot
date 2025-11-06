from aiogram.fsm.state import State, StatesGroup

class SettingsStates(StatesGroup):
    waiting_for_fio = State()
    waiting_for_inn = State()
    waiting_for_schedule = State()
    waiting_for_mode = State()
