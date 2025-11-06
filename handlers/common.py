from aiogram import Router, F
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from aiogram.filters import CommandStart, Command
from sqlalchemy.ext.asyncio import AsyncSession
from database.models import User

router = Router()

# Главное меню
def get_main_keyboard() -> ReplyKeyboardMarkup:
    buttons = [
        [KeyboardButton(text="⚙️ Настройки"), KeyboardButton(text="📋 Справочники")],
        [KeyboardButton(text="📅 Запись клиентов"), KeyboardButton(text="💰 Учет")],
        [KeyboardButton(text="📊 Отчеты"), KeyboardButton(text="ℹ️ Помощь")]
    ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

@router.message(CommandStart())
async def cmd_start(message: Message, db_user: User):
    welcome_text = (
        f"Привет, {db_user.first_name}!\n\n"
        "Я ваш финансовый помощник для управления бизнесом.\n"
        "Выберите раздел в меню ниже:\n\n"
        "⚙️ <b>Настройки</b> - ваши данные и параметры бизнеса\n"
        "📋 <b>Справочники</b> - клиенты, поставщики, товары, услуги\n" 
        "📅 <b>Запись клиентов</b> - управление записями на услуги\n"
        "💰 <b>Учет</b> - доходы, расходы, финансовые операции\n"
        "📊 <b>Отчеты</b> - аналитика и рекомендации по бизнесу"
    )
    await message.answer(welcome_text, reply_markup=get_main_keyboard(), parse_mode="HTML")

@router.message(Command("help"))
async def cmd_help(message: Message):
    help_text = (
        "📚 <b>Доступные команды:</b>\n\n"
        "/start - Главное меню\n"
        "/settings - Настройки профиля\n" 
        "/directory - Справочники\n"
        "/booking - Запись клиентов\n"
        "/accounting - Финансовый учет\n"
        "/reports - Отчеты и аналитика\n"
        "/help - Эта справка\n\n"
        "Или используйте кнопки меню ниже 👇"
    )
    await message.answer(help_text, parse_mode="HTML", reply_markup=get_main_keyboard())

@router.message(F.text == "ℹ️ Помощь")
async def help_button(message: Message):
    await cmd_help(message)

@router.message(F.text == "⚙️ Настройки")
async def settings_button(message: Message, db_user: User):
    # Импортируем здесь чтобы избежать циклических импортов
    from handlers.settings.handlers import cmd_settings
    await cmd_settings(message, db_user)

@router.message(F.text == "📋 Справочники")
async def directory_button(message: Message, db_user: User, db_session: AsyncSession):
    # Импортируем здесь чтобы избежать циклических импортов
    from handlers.directory.handlers import cmd_directory
    await cmd_directory(message, db_user, db_session)

@router.message(F.text == "💰 Учет")
async def accounting_button(message: Message, db_user: User, db_session: AsyncSession):
    from handlers.accounting.handlers import cmd_accounting
    await cmd_accounting(message, db_user, db_session)

@router.message(F.text == "📊 Отчеты")
async def reports_button(message: Message, db_user: User, db_session: AsyncSession):
    from handlers.reports.handlers import cmd_reports
    await cmd_reports(message, db_user, db_session)
