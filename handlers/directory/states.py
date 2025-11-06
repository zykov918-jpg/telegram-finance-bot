from aiogram.fsm.state import State, StatesGroup

class ClientStates(StatesGroup):
    waiting_for_name = State()
    waiting_for_phone = State()
    waiting_for_email = State()
    waiting_for_notes = State()

class SupplierStates(StatesGroup):
    waiting_for_name = State()
    waiting_for_contact_info = State()

class ProductStates(StatesGroup):
    waiting_for_name = State()
    waiting_for_purchase_price = State()
    waiting_for_selling_price = State()
    waiting_for_quantity = State()

class ServiceStates(StatesGroup):
    waiting_for_name = State()
    waiting_for_price = State()
    waiting_for_duration = State()

class EditItemStates(StatesGroup):
    waiting_for_edit_choice = State()
    waiting_for_edit_value = State()
