from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timedelta
import calendar

from database.models import User, Client, Service, Booking
from services.booking_service import BookingService
from .states import BookingStates, EditBookingStates
from .keyboards import (
    get_booking_keyboard, get_back_keyboard, get_confirmation_keyboard,
    get_booking_actions_keyboard, get_calendar_keyboard, get_time_slots_keyboard
)

router = Router()

# ===== ГЛАВНОЕ МЕНЮ ЗАПИСИ =====
@router.message(F.text == "📅 Запись клиентов")
@router.message(Command("booking"))
async def cmd_booking(message: Message, db_user: User, db_session: AsyncSession):
    booking_service = BookingService(db_session)
    
    # Получаем статистику
    active_bookings = await booking_service.get_user_bookings(db_user.id, status="confirmed")
    completed_bookings = await booking_service.get_user_bookings(db_user.id, status="completed", future_only=False)
    
    booking_text = (
        "📅 <b>Запись клиентов</b>\n\n"
        f"✅ <b>Активные записи:</b> {len(active_bookings)}\n"
        f"📊 <b>Завершенные:</b> {len(completed_bookings)}\n\n"
        "Выберите действие:"
    )
    await message.answer(booking_text, reply_markup=get_booking_keyboard())

# ===== ПРОЦЕСС НОВОЙ ЗАПИСИ =====
@router.message(F.text == "➕ Новая запись")
async def new_booking_start(message: Message, state: FSMContext, db_session: AsyncSession, db_user: User):
    booking_service = BookingService(db_session)
    clients = await booking_service.get_available_clients(db_user.id)
    
    if not clients:
        await message.answer(
            "❌ У вас нет клиентов. Сначала добавьте клиента в разделе 📋 Справочники → 👥 Клиенты.",
            reply_markup=get_booking_keyboard()
        )
        return
    
    clients_text = "👥 <b>Выберите клиента:</b>\n\n"
    for i, client in enumerate(clients[:10], 1):
        clients_text += f"{i}. {client.name}\n"
        if client.phone:
            clients_text += f"   📞 {client.phone}\n"
    
    if len(clients) > 10:
        clients_text += f"\n... и еще {len(clients) - 10} клиентов"
    
    await message.answer(clients_text)
    await message.answer("Введите номер клиента или его имя:", reply_markup=get_back_keyboard())
    await state.set_state(BookingStates.waiting_for_client)

@router.message(BookingStates.waiting_for_client, F.text)
async def process_client_selection(message: Message, state: FSMContext, db_session: AsyncSession, db_user: User):
    if message.text == "🔙 Назад":
        await cmd_booking(message, db_user, db_session)
        await state.clear()
        return
    
    booking_service = BookingService(db_session)
    clients = await booking_service.get_available_clients(db_user.id)
    
    selected_client = None
    
    # Попробовать найти по номеру
    if message.text.isdigit():
        client_index = int(message.text) - 1
        if 0 <= client_index < len(clients):
            selected_client = clients[client_index]
    
    # Если не нашли по номеру, ищем по имени
    if not selected_client:
        for client in clients:
            if message.text.lower() in client.name.lower():
                selected_client = client
                break
    
    if not selected_client:
        await message.answer("❌ Клиент не найден. Попробуйте еще раз:")
        return
    
    await state.update_data(selected_client_id=selected_client.id, selected_client_name=selected_client.name)
    
    # Переходим к выбору услуги
    services = await booking_service.get_available_services(db_user.id)
    
    if not services:
        await message.answer(
            "❌ У вас нет услуг. Сначала добавьте услугу в разделе 📋 Справочники → 🛠️ Услуги.",
            reply_markup=get_booking_keyboard()
        )
        await state.clear()
        return
    
    services_text = "🛠️ <b>Выберите услугу:</b>\n\n"
    for i, service in enumerate(services, 1):
        duration_text = f" ({service.duration} мин.)" if service.duration else ""
        services_text += f"{i}. {service.name} - {service.price} руб.{duration_text}\n"
    
    await message.answer(services_text)
    await message.answer("Введите номер услуги:", reply_markup=get_back_keyboard())
    await state.set_state(BookingStates.waiting_for_service)

@router.message(BookingStates.waiting_for_service, F.text)
async def process_service_selection(message: Message, state: FSMContext, db_session: AsyncSession, db_user: User):
    if message.text == "🔙 Назад":
        await cmd_booking(message, db_user, db_session)
        await state.clear()
        return
    
    booking_service = BookingService(db_session)
    services = await booking_service.get_available_services(db_user.id)
    
    selected_service = None
    
    if message.text.isdigit():
        service_index = int(message.text) - 1
        if 0 <= service_index < len(services):
            selected_service = services[service_index]
    
    if not selected_service:
        await message.answer("❌ Услуга не найдена. Попробуйте еще раз:")
        return
    
    await state.update_data(
        selected_service_id=selected_service.id,
        selected_service_name=selected_service.name,
        selected_service_price=selected_service.price,
        selected_service_duration=selected_service.duration or 60
    )
    
    # Показываем календарь для выбора даты
    today = datetime.now()
    calendar_kb = get_calendar_keyboard(today.year, today.month)
    await message.answer("📅 Выберите дату:", reply_markup=calendar_kb)
    await state.set_state(BookingStates.waiting_for_date)

@router.callback_query(F.data.startswith("calendar_"), BookingStates.waiting_for_date)
async def process_calendar_navigation(callback: CallbackQuery, state: FSMContext):
    data = callback.data.split("_")
    year, month = int(data[1]), int(data[2])
    
    calendar_kb = get_calendar_keyboard(year, month)
    await callback.message.edit_reply_markup(reply_markup=calendar_kb)
    await callback.answer()

@router.callback_query(F.data.startswith("select_date_"), BookingStates.waiting_for_date)
async def process_date_selection(callback: CallbackQuery, state: FSMContext):
    date_str = callback.data.replace("select_date_", "")
    
    if date_str == "today":
        selected_date = datetime.now().date()
    else:
        selected_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    
    await state.update_data(selected_date=selected_date)
    
    # Показываем выбор времени
    time_kb = get_time_slots_keyboard()
    await callback.message.answer("🕐 Выберите время:", reply_markup=time_kb)
    await callback.message.delete()  # Удаляем календарь
    await state.set_state(BookingStates.waiting_for_time)
    await callback.answer()

@router.callback_query(F.data.startswith("select_time_"), BookingStates.waiting_for_time)
async def process_time_selection(callback: CallbackQuery, state: FSMContext, db_session: AsyncSession, db_user: User):
    time_str = callback.data.replace("select_time_", "")
    
    data = await state.get_data()
    
    selected_date = data['selected_date']
    booking_time = datetime.combine(selected_date, datetime.strptime(time_str, "%H:%M").time())
    
    # Проверяем доступность времени
    booking_service = BookingService(db_session)
    is_available = await booking_service.check_time_availability(
        db_user.id, booking_time, data['selected_service_duration']
    )
    
    if not is_available:
        await callback.message.answer("❌ Это время уже занято. Выберите другое время:")
        await callback.answer()
        return
    
    await state.update_data(booking_time=booking_time)
    
    # Показываем подтверждение
    confirmation_text = (
        "📋 <b>Подтверждение записи</b>\n\n"
        f"👤 <b>Клиент:</b> {data['selected_client_name']}\n"
        f"🛠️ <b>Услуга:</b> {data['selected_service_name']}\n"
        f"💰 <b>Цена:</b> {data['selected_service_price']} руб.\n"
        f"📅 <b>Дата:</b> {booking_time.strftime('%d.%m.%Y')}\n"
        f"🕐 <b>Время:</b> {booking_time.strftime('%H:%M')}\n\n"
        "Подтверждаете запись?"
    )
    
    await callback.message.answer(confirmation_text, reply_markup=get_confirmation_keyboard())
    await callback.message.delete()  # Удаляем клавиатуру времени
    await state.set_state(BookingStates.waiting_for_confirmation)
    await callback.answer()

@router.callback_query(F.data == "confirm_booking", BookingStates.waiting_for_confirmation)
async def process_booking_confirmation(callback: CallbackQuery, state: FSMContext, db_session: AsyncSession, db_user: User):
    data = await state.get_data()
    
    booking_service = BookingService(db_session)
    new_booking = await booking_service.create_booking(
        user_id=db_user.id,
        client_id=data['selected_client_id'],
        service_id=data['selected_service_id'],
        booking_time=data['booking_time']
    )
    
    success_text = (
        "✅ <b>Запись создана!</b>\n\n"
        f"👤 <b>Клиент:</b> {data['selected_client_name']}\n"
        f"🛠️ <b>Услуга:</b> {data['selected_service_name']}\n"
        f"💰 <b>Цена:</b> {data['selected_service_price']} руб.\n"
        f"📅 <b>Дата:</b> {data['booking_time'].strftime('%d.%m.%Y')}\n"
        f"🕐 <b>Время:</b> {data['booking_time'].strftime('%H:%M')}\n\n"
        "Запись добавлена в расписание."
    )
    
    await callback.message.answer(success_text, reply_markup=get_booking_keyboard())
    await state.clear()
    await callback.answer()

@router.callback_query(F.data == "cancel_booking", BookingStates.waiting_for_confirmation)
async def process_booking_cancellation(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("❌ Запись отменена.", reply_markup=get_booking_keyboard())
    await state.clear()
    await callback.answer()

@router.callback_query(F.data == "cancel_booking", BookingStates.waiting_for_time)
async def cancel_booking_from_time(callback: CallbackQuery, state: FSMContext, db_user: User, db_session: AsyncSession):
    await callback.message.answer("❌ Создание записи отменено.", reply_markup=get_booking_keyboard())
    await state.clear()
    await callback.answer()

# ===== АКТИВНЫЕ ЗАПИСИ =====
@router.message(F.text == "📋 Активные записи")
async def show_active_bookings(message: Message, db_session: AsyncSession, db_user: User):
    try:
        # Загружаем все данные в одном запросе с joinedload
        from sqlalchemy.orm import selectinload
        
        stmt = select(Booking).options(
            selectinload(Booking.client),
            selectinload(Booking.service)
        ).where(
            Booking.user_id == db_user.id,
            Booking.status == "confirmed",
            Booking.booking_time >= datetime.now()
        ).order_by(Booking.booking_time)
        
        result = await db_session.execute(stmt)
        active_bookings = result.scalars().all()
        
        if not active_bookings:
            await message.answer("📝 У вас нет активных записей.")
            return
        
        bookings_text = "📋 <b>Активные записи:</b>\n\n"
        
        for i, booking in enumerate(active_bookings, 1):
            time_until = booking.booking_time - datetime.now()
            days = time_until.days
            hours = time_until.seconds // 3600
            
            time_info = ""
            if days > 0:
                time_info = f" (через {days} д.)"
            elif hours > 0:
                time_info = f" (через {hours} ч.)"
            else:
                time_info = " (сегодня)"
            
            bookings_text += (
                f"{i}. <b>{booking.client.name}</b>\n"
                f"   🛠️ {booking.service.name}\n"
                f"   📅 {booking.booking_time.strftime('%d.%m.%Y %H:%M')}{time_info}\n"
                f"   💰 {booking.service.price} руб.\n\n"
            )
        
        await message.answer(bookings_text)
        
    except Exception as e:
        await message.answer("❌ Произошла ошибка при получении записей")
        print(f"ERROR: {e}")

# ===== ЗАВЕРШЕННЫЕ ЗАПИСИ =====
@router.message(F.text == "✅ Завершенные")
async def show_completed_bookings(message: Message, db_session: AsyncSession, db_user: User):
    booking_service = BookingService(db_session)
    completed_bookings = await booking_service.get_user_bookings(db_user.id, status="completed", future_only=False)
    
    if not completed_bookings:
        await message.answer("📝 У вас нет завершенных записей.")
        return
    
    # Показываем только последние 10 завершенных записей
    recent_bookings = completed_bookings[-10:]
    
    bookings_text = "✅ <b>Завершенные записи (последние 10):</b>\n\n"
    
    total_income = 0
    for i, booking in enumerate(reversed(recent_bookings), 1):
        bookings_text += (
            f"{i}. <b>{booking.client.name}</b>\n"
            f"   🛠️ {booking.service.name}\n"
            f"   📅 {booking.booking_time.strftime('%d.%m.%Y %H:%M')}\n"
            f"   💰 {booking.service.price} руб.\n\n"
        )
        total_income += booking.service.price
    
    bookings_text += f"<b>Общий доход:</b> {total_income} руб."
    
    await message.answer(bookings_text)

# ===== РАСПИСАНИЕ =====
@router.message(F.text == "📅 Расписание")
async def show_schedule(message: Message, db_session: AsyncSession, db_user: User):
    booking_service = BookingService(db_session)
    
    # Получаем записи на сегодня и завтра
    today = datetime.now().date()
    tomorrow = today + timedelta(days=1)
    
    # Записи на сегодня
    stmt_today = select(Booking).join(Client).join(Service).where(
        Booking.user_id == db_user.id,
        Booking.status == "confirmed",
        Booking.booking_time >= datetime.combine(today, datetime.min.time()),
        Booking.booking_time < datetime.combine(today + timedelta(days=1), datetime.min.time())
    ).order_by(Booking.booking_time)
    
    result_today = await db_session.execute(stmt_today)
    today_bookings = result_today.scalars().all()
    
    # Записи на завтра
    stmt_tomorrow = select(Booking).join(Client).join(Service).where(
        Booking.user_id == db_user.id,
        Booking.status == "confirmed",
        Booking.booking_time >= datetime.combine(tomorrow, datetime.min.time()),
        Booking.booking_time < datetime.combine(tomorrow + timedelta(days=1), datetime.min.time())
    ).order_by(Booking.booking_time)
    
    result_tomorrow = await db_session.execute(stmt_tomorrow)
    tomorrow_bookings = result_tomorrow.scalars().all()
    
    schedule_text = "📅 <b>Ваше расписание</b>\n\n"
    
    # Сегодня
    schedule_text += f"<b>Сегодня ({today.strftime('%d.%m.%Y')}):</b>\n"
    if today_bookings:
        for booking in today_bookings:
            schedule_text += (
                f"• {booking.booking_time.strftime('%H:%M')} - {booking.client.name} "
                f"({booking.service.name}) - {booking.service.price} руб.\n"
            )
    else:
        schedule_text += "   Нет записей\n"
    
    schedule_text += f"\n<b>Завтра ({tomorrow.strftime('%d.%m.%Y')}):</b>\n"
    if tomorrow_bookings:
        for booking in tomorrow_bookings:
            schedule_text += (
                f"• {booking.booking_time.strftime('%H:%M')} - {booking.client.name} "
                f"({booking.service.name}) - {booking.service.price} руб.\n"
            )
    else:
        schedule_text += "   Нет записей\n"
    
    # Статистика на неделю
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=7)
    
    stmt_week = select(Booking).where(
        Booking.user_id == db_user.id,
        Booking.status == "confirmed",
        Booking.booking_time >= week_start,
        Booking.booking_time < week_end
    )
    
    result_week = await db_session.execute(stmt_week)
    week_bookings = result_week.scalars().all()
    
    schedule_text += f"\n<b>На этой неделе:</b> {len(week_bookings)} записей"
    
    await message.answer(schedule_text)

# ===== ОБРАБОТЧИКИ ДЕЙСТВИЙ С ЗАПИСЯМИ =====
@router.callback_query(F.data.startswith("complete_booking_"))
async def complete_booking(callback: CallbackQuery, db_session: AsyncSession):
    booking_id = int(callback.data.replace("complete_booking_", ""))
    
    booking_service = BookingService(db_session)
    success = await booking_service.update_booking_status(booking_id, "completed")
    
    if success:
        await callback.message.answer("✅ Запись завершена!")
        await callback.answer("Запись завершена")
    else:
        await callback.message.answer("❌ Ошибка при завершении записи")
        await callback.answer("Ошибка")

@router.callback_query(F.data.startswith("cancel_booking_"))
async def cancel_existing_booking(callback: CallbackQuery, db_session: AsyncSession):
    booking_id = int(callback.data.replace("cancel_booking_", ""))
    
    booking_service = BookingService(db_session)
    success = await booking_service.update_booking_status(booking_id, "cancelled")
    
    if success:
        await callback.message.answer("❌ Запись отменена")
        await callback.answer("Запись отменена")
    else:
        await callback.message.answer("❌ Ошибка при отмене записи")
        await callback.answer("Ошибка")

# ===== ОБРАБОТЧИК НАЗАД =====
@router.message(F.text == "🔙 Назад")
async def back_to_booking(message: Message, state: FSMContext, db_user: User, db_session: AsyncSession):
    await state.clear()
    await cmd_booking(message, db_user, db_session)
