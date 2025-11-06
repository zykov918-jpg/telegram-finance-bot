from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton, 
    InlineKeyboardMarkup, InlineKeyboardButton
)
from datetime import datetime, timedelta
import calendar

def get_booking_keyboard() -> ReplyKeyboardMarkup:
    buttons = [
        [KeyboardButton(text="➕ Новая запись"), KeyboardButton(text="📋 Активные записи")],
        [KeyboardButton(text="✅ Завершенные"), KeyboardButton(text="📅 Расписание")],
        [KeyboardButton(text="🔙 Назад")]
    ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

def get_back_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="🔙 Назад")]],
        resize_keyboard=True
    )

def get_confirmation_keyboard() -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text="✅ Подтвердить", callback_data="confirm_booking")],
        [InlineKeyboardButton(text="❌ Отменить", callback_data="cancel_booking")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def get_booking_actions_keyboard(booking_id: int) -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text="✅ Завершить", callback_data=f"complete_booking_{booking_id}")],
        [InlineKeyboardButton(text="❌ Отменить", callback_data=f"cancel_booking_{booking_id}")],
        [InlineKeyboardButton(text="✏️ Перенести", callback_data=f"reschedule_booking_{booking_id}")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def get_calendar_keyboard(year: int, month: int) -> InlineKeyboardMarkup:
    keyboard = InlineKeyboardMarkup(inline_keyboard=[])
    
    # Заголовок с месяцем и годом
    month_name = calendar.month_name[month]
    header = [InlineKeyboardButton(text=f"{month_name} {year}", callback_data="ignore")]
    keyboard.inline_keyboard.append(header)
    
    # Дни недели
    week_days = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
    days_row = [InlineKeyboardButton(text=day, callback_data="ignore") for day in week_days]
    keyboard.inline_keyboard.append(days_row)
    
    # Дни месяца
    month_calendar = calendar.monthcalendar(year, month)
    for week in month_calendar:
        week_buttons = []
        for day in week:
            if day == 0:
                week_buttons.append(InlineKeyboardButton(text=" ", callback_data="ignore"))
            else:
                date_str = f"{year}-{month:02d}-{day:02d}"
                week_buttons.append(InlineKeyboardButton(
                    text=str(day), 
                    callback_data=f"select_date_{date_str}"
                ))
        keyboard.inline_keyboard.append(week_buttons)
    
    # Навигация
    prev_month = month - 1 if month > 1 else 12
    prev_year = year if month > 1 else year - 1
    next_month = month + 1 if month < 12 else 1
    next_year = year if month < 12 else year + 1
    
    nav_buttons = [
        InlineKeyboardButton(text="◀️", callback_data=f"calendar_{prev_year}_{prev_month}"),
        InlineKeyboardButton(text="Сегодня", callback_data="select_date_today"),
        InlineKeyboardButton(text="▶️", callback_data=f"calendar_{next_year}_{next_month}"),
    ]
    keyboard.inline_keyboard.append(nav_buttons)
    
    return keyboard

def get_time_slots_keyboard():
    time_slots = []
    
    # Создаем упрощенные временные слоты для тестирования
    times = ["09:00", "10:00", "11:00", "12:00", "13:00", "14:00", "15:00", "16:00", "17:00", "18:00"]
    
    for time_str in times:
        time_slots.append(
            InlineKeyboardButton(text=time_str, callback_data=f"select_time_{time_str}")
        )
    
    # Разбиваем на ряды по 3 кнопки
    keyboard = InlineKeyboardMarkup(inline_keyboard=[])
    for i in range(0, len(time_slots), 3):
        keyboard.inline_keyboard.append(time_slots[i:i+3])
    
    # Добавляем кнопку отмены
    keyboard.inline_keyboard.append([InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_booking")])
    
    return keyboard
