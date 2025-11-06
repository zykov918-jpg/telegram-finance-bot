from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton, 
    InlineKeyboardMarkup, InlineKeyboardButton
)

def get_accounting_keyboard() -> ReplyKeyboardMarkup:
    buttons = [
        [KeyboardButton(text="💰 Доход"), KeyboardButton(text="📊 Расход")],
        [KeyboardButton(text="📈 Финансовая операция"), KeyboardButton(text="📋 История операций")],
        [KeyboardButton(text="💳 Баланс"), KeyboardButton(text="🔄 Авто-учет")],
        [KeyboardButton(text="🔙 Назад")]
    ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

def get_back_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="🔙 Назад")]],
        resize_keyboard=True
    )

def get_transaction_type_keyboard() -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text="💰 Доход", callback_data="transaction_income")],
        [InlineKeyboardButton(text="📊 Расход", callback_data="transaction_expense")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def get_expense_categories_keyboard() -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text="🛒 Закупки", callback_data="category_purchases")],
        [InlineKeyboardButton(text="🏢 Аренда", callback_data="category_rent")],
        [InlineKeyboardButton(text="💼 Зарплаты", callback_data="category_salary")],
        [InlineKeyboardButton(text="⚡ Коммуналка", callback_data="category_utilities")],
        [InlineKeyboardButton(text="🚗 Транспорт", callback_data="category_transport")],
        [InlineKeyboardButton(text="📱 Реклама", callback_data="category_marketing")],
        [InlineKeyboardButton(text="📦 Прочие", callback_data="category_other")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def get_auto_accounting_keyboard() -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text="✅ Включить авто-учет", callback_data="auto_accounting_enable")],
        [InlineKeyboardButton(text="❌ Выключить авто-учет", callback_data="auto_accounting_disable")],
        [InlineKeyboardButton(text="🔄 Создать доходы из записей", callback_data="create_income_from_bookings")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)
