from aiogram.fsm.state import State, StatesGroup

class BookingStates(StatesGroup):
    waiting_for_client = State()
    waiting_for_service = State()
    waiting_for_date = State()
    waiting_for_time = State()
    waiting_for_confirmation = State()

class EditBookingStates(StatesGroup):
    waiting_for_booking_choice = State()
    waiting_for_new_date = State()
    waiting_for_new_time = State()
    waiting_for_status_change = State()
