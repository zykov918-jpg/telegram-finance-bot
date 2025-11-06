from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from database.models import User

from .states import SettingsStates
from .keyboards import get_settings_keyboard, get_back_keyboard, get_work_mode_keyboard

router = Router()

@router.message(F.text == "⚙️ Настройки")
@router.message(Command("settings"))
async def cmd_settings(message: Message, db_user: User):
    settings_text = (
        "⚙️ <b>Настройки профиля</b>\n\n"
        f"👤 <b>ФИО:</b> {db_user.fio or 'Не указано'}\n"
        f"📊 <b>ИНН:</b> {db_user.inn or 'Не указан'}\n"
        f"🕐 <b>График работы:</b> {db_user.work_schedule or 'Не указан'}\n"
        f"🏢 <b>Режим работы:</b> {db_user.work_mode or 'Не указан'}\n\n"
        "Выберите что хотите изменить:"
    )
    await message.answer(settings_text, reply_markup=get_settings_keyboard())

@router.message(F.text == "🔙 Назад")
async def back_to_main(message: Message, state: FSMContext):
    await state.clear()
    from handlers.common import get_main_keyboard
    await message.answer("Возвращаемся в главное меню...", reply_markup=get_main_keyboard())

# Обработчики для изменения ФИО
@router.message(F.text == "👤 ФИО")
async def change_fio(message: Message, state: FSMContext):
    await message.answer(
        "Введите ваше ФИО (например: Иванов Иван Иванович):",
        reply_markup=get_back_keyboard()
    )
    await state.set_state(SettingsStates.waiting_for_fio)

@router.message(SettingsStates.waiting_for_fio, F.text)
async def process_fio(message: Message, state: FSMContext, db_session: AsyncSession, db_user: User):
    if message.text == "🔙 Назад":
        await cmd_settings(message, db_user)
        await state.clear()
        return
        
    db_user.fio = message.text
    await db_session.commit()
    
    await message.answer(f"✅ ФИО успешно сохранено: {message.text}")
    await cmd_settings(message, db_user)
    await state.clear()

# Обработчики для изменения ИНН
@router.message(F.text == "📊 ИНН")
async def change_inn(message: Message, state: FSMContext):
    await message.answer(
        "Введите ваш ИНН (12 цифр) или отправьте '0' чтобы удалить:",
        reply_markup=get_back_keyboard()
    )
    await state.set_state(SettingsStates.waiting_for_inn)

@router.message(SettingsStates.waiting_for_inn, F.text)
async def process_inn(message: Message, state: FSMContext, db_session: AsyncSession, db_user: User):
    if message.text == "🔙 Назад":
        await cmd_settings(message, db_user)
        await state.clear()
        return
        
    if message.text == "0":
        db_user.inn = None
        await db_session.commit()
        await message.answer("✅ ИНН удален")
    else:
        # Простая валидация ИНН
        if message.text.isdigit() and len(message.text) == 12:
            db_user.inn = message.text
            await db_session.commit()
            await message.answer(f"✅ ИНН успешно сохранен: {message.text}")
        else:
            await message.answer("❌ ИНН должен содержать ровно 12 цифр. Попробуйте еще раз:")
            return
    
    await cmd_settings(message, db_user)
    await state.clear()

# Обработчики для графика работы
@router.message(F.text == "🕐 График работы")
async def change_schedule(message: Message, state: FSMContext):
    await message.answer(
        "Введите ваш график работы (например: 'пн-пт 9:00-18:00, сб 10:00-14:00'):",
        reply_markup=get_back_keyboard()
    )
    await state.set_state(SettingsStates.waiting_for_schedule)

@router.message(SettingsStates.waiting_for_schedule, F.text)
async def process_schedule(message: Message, state: FSMContext, db_session: AsyncSession, db_user: User):
    if message.text == "🔙 Назад":
        await cmd_settings(message, db_user)
        await state.clear()
        return
        
    db_user.work_schedule = message.text
    await db_session.commit()
    
    await message.answer(f"✅ График работы сохранен: {message.text}")
    await cmd_settings(message, db_user)
    await state.clear()

# Обработчики для режима работы
@router.message(F.text == "🏢 Режим работы")
async def change_work_mode(message: Message, state: FSMContext):
    await message.answer(
        "Выберите ваш режим работы:",
        reply_markup=get_work_mode_keyboard()
    )
    await state.set_state(SettingsStates.waiting_for_mode)

@router.callback_query(F.data.startswith("mode_"), SettingsStates.waiting_for_mode)
async def process_work_mode(callback: CallbackQuery, state: FSMContext, db_session: AsyncSession, db_user: User):
    mode_map = {
        "mode_ip": "Индивидуальный предприниматель (ИП)",
        "mode_ooo": "Общество с ограниченной ответственностью (ООО)", 
        "mode_self": "Самозанятый",
        "mode_physical": "Физическое лицо"
    }
    
    selected_mode = mode_map.get(callback.data)
    if selected_mode:
        db_user.work_mode = selected_mode
        await db_session.commit()
        await callback.message.edit_text(f"✅ Режим работы сохранен: {selected_mode}")
    else:
        await callback.message.edit_text("❌ Ошибка выбора режима")
    
    await cmd_settings(callback.message, db_user)
    await state.clear()
    await callback.answer()

# Показать основную информацию
@router.message(F.text == "📈 Основная информация")
async def show_main_info(message: Message, db_user: User):
    info_text = (
        "📈 <b>Основная информация о вашем бизнесе</b>\n\n"
        f"👤 <b>Владелец:</b> {db_user.fio or 'Не указано'}\n"
        f"📊 <b>ИНН:</b> {db_user.inn or 'Не указан'}\n"
        f"🏢 <b>Форма:</b> {db_user.work_mode or 'Не указана'}\n"
        f"🕐 <b>График:</b> {db_user.work_schedule or 'Не указан'}\n\n"
        "Используйте кнопки выше для изменения данных."
    )
    await message.answer(info_text, reply_markup=get_settings_keyboard())
