from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton, 
    InlineKeyboardMarkup, InlineKeyboardButton
)

def get_reports_keyboard() -> ReplyKeyboardMarkup:
    buttons = [
        [KeyboardButton(text="📊 Финансовый отчет"), KeyboardButton(text="👥 Клиентская аналитика")],
        [KeyboardButton(text="📦 Анализ товаров"), KeyboardButton(text="🛠️ Анализ услуг")],
        [KeyboardButton(text="💡 Рекомендации"), KeyboardButton(text="📈 Общая статистика")],
        [KeyboardButton(text="🔙 Назад")]
    ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

def get_period_keyboard() -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text="📅 За неделю", callback_data="period_week")],
        [InlineKeyboardButton(text="📅 За месяц", callback_data="period_month")],
        [InlineKeyboardButton(text="📅 За 3 месяца", callback_data="period_quarter")],
        [InlineKeyboardButton(text="📅 За год", callback_data="period_year")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def get_report_type_keyboard() -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text="💰 Доходы/Расходы", callback_data="report_financial")],
        [InlineKeyboardButton(text="📈 Прибыль", callback_data="report_profit")],
        [InlineKeyboardButton(text="🏷️ По категориям", callback_data="report_categories")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)
