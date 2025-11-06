from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

def get_settings_keyboard() -> ReplyKeyboardMarkup:
    buttons = [
        [KeyboardButton(text="👤 ФИО"), KeyboardButton(text="📊 ИНН")],
        [KeyboardButton(text="🕐 График работы"), KeyboardButton(text="🏢 Режим работы")],
        [KeyboardButton(text="📈 Основная информация"), KeyboardButton(text="🔙 Назад")]
    ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

def get_back_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="🔙 Назад")]],
        resize_keyboard=True
    )

def get_work_mode_keyboard() -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text="Индивидуальный предприниматель (ИП)", callback_data="mode_ip")],
        [InlineKeyboardButton(text="Общество с ограниченной ответственностью (ООО)", callback_data="mode_ooo")],
        [InlineKeyboardButton(text="Самозанятый", callback_data="mode_self")],
        [InlineKeyboardButton(text="Физическое лицо", callback_data="mode_physical")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)
