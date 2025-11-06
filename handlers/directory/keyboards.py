from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton, 
    InlineKeyboardMarkup, InlineKeyboardButton
)

def get_directory_keyboard() -> ReplyKeyboardMarkup:
    buttons = [
        [KeyboardButton(text="👥 Клиенты"), KeyboardButton(text="🏢 Поставщики")],
        [KeyboardButton(text="📦 Товары"), KeyboardButton(text="🛠️ Услуги")],
        [KeyboardButton(text="📊 Общая статистика"), KeyboardButton(text="🔙 Назад")]
    ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

def get_clients_keyboard() -> ReplyKeyboardMarkup:
    buttons = [
        [KeyboardButton(text="➕ Добавить клиента"), KeyboardButton(text="📋 Список клиентов")],
        [KeyboardButton(text="🔍 Найти клиента"), KeyboardButton(text="🔙 Назад")]
    ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

def get_suppliers_keyboard() -> ReplyKeyboardMarkup:
    buttons = [
        [KeyboardButton(text="➕ Добавить поставщика"), KeyboardButton(text="📋 Список поставщиков")],
        [KeyboardButton(text="🔙 Назад")]
    ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

def get_products_keyboard() -> ReplyKeyboardMarkup:
    buttons = [
        [KeyboardButton(text="➕ Добавить товар"), KeyboardButton(text="📋 Список товаров")],
        [KeyboardButton(text="📊 Остатки"), KeyboardButton(text="🔙 Назад")]
    ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

def get_services_keyboard() -> ReplyKeyboardMarkup:
    buttons = [
        [KeyboardButton(text="➕ Добавить услугу"), KeyboardButton(text="📋 Список услуг")],
        [KeyboardButton(text="🔙 Назад")]
    ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

def get_back_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="🔙 Назад")]],
        resize_keyboard=True
    )

def get_edit_client_keyboard() -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text="✏️ Имя", callback_data="edit_client_name")],
        [InlineKeyboardButton(text="📞 Телефон", callback_data="edit_client_phone")],
        [InlineKeyboardButton(text="📧 Email", callback_data="edit_client_email")],
        [InlineKeyboardButton(text="📝 Заметки", callback_data="edit_client_notes")],
        [InlineKeyboardButton(text="❌ Удалить", callback_data="edit_client_delete")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def get_yes_no_keyboard() -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text="✅ Да", callback_data="confirm_yes")],
        [InlineKeyboardButton(text="❌ Нет", callback_data="confirm_no")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)
