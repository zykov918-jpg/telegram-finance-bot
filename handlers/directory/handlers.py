from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from database.models import User, Client, Supplier, Product, Service

from .states import ClientStates, SupplierStates, ProductStates, ServiceStates, EditItemStates
from .keyboards import (
    get_directory_keyboard, get_clients_keyboard, get_suppliers_keyboard,
    get_products_keyboard, get_services_keyboard, get_back_keyboard,
    get_edit_client_keyboard, get_yes_no_keyboard
)

router = Router()

# ===== ГЛАВНОЕ МЕНЮ СПРАВОЧНИКОВ =====
@router.message(F.text == "📋 Справочники")
@router.message(Command("directory"))
async def cmd_directory(message: Message, db_user: User, db_session: AsyncSession):
    # Получаем статистику
    clients_count = await db_session.scalar(
        select(func.count(Client.id)).where(Client.user_id == db_user.id)
    )
    suppliers_count = await db_session.scalar(
        select(func.count(Supplier.id)).where(Supplier.user_id == db_user.id)
    )
    products_count = await db_session.scalar(
        select(func.count(Product.id)).where(Product.user_id == db_user.id)
    )
    services_count = await db_session.scalar(
        select(func.count(Service.id)).where(Service.user_id == db_user.id)
    )
    
    directory_text = (
        "📋 <b>Справочники</b>\n\n"
        f"👥 <b>Клиенты:</b> {clients_count or 0}\n"
        f"🏢 <b>Поставщики:</b> {suppliers_count or 0}\n"
        f"📦 <b>Товары:</b> {products_count or 0}\n"
        f"🛠️ <b>Услуги:</b> {services_count or 0}\n\n"
        "Выберите раздел для работы:"
    )
    await message.answer(directory_text, reply_markup=get_directory_keyboard())

# ===== ОБРАБОТЧИКИ КЛИЕНТОВ =====
@router.message(F.text == "👥 Клиенты")
async def clients_section(message: Message):
    await message.answer("👥 <b>Управление клиентами</b>", reply_markup=get_clients_keyboard())

@router.message(F.text == "➕ Добавить клиента")
async def add_client_start(message: Message, state: FSMContext):
    await message.answer(
        "Введите ФИО или название клиента:",
        reply_markup=get_back_keyboard()
    )
    await state.set_state(ClientStates.waiting_for_name)

@router.message(ClientStates.waiting_for_name, F.text)
async def process_client_name(message: Message, state: FSMContext, db_session: AsyncSession, db_user: User):
    if message.text == "🔙 Назад":
        await clients_section(message)
        await state.clear()
        return
    
    await state.update_data(client_name=message.text)
    await message.answer("Введите телефон клиента (или отправьте '-' чтобы пропустить):")
    await state.set_state(ClientStates.waiting_for_phone)

@router.message(ClientStates.waiting_for_phone, F.text)
async def process_client_phone(message: Message, state: FSMContext):
    if message.text == "🔙 Назад":
        await clients_section(message)
        await state.clear()
        return
    
    phone = message.text if message.text != "-" else None
    await state.update_data(client_phone=phone)
    await message.answer("Введите email клиента (или отправьте '-' чтобы пропустить):")
    await state.set_state(ClientStates.waiting_for_email)

@router.message(ClientStates.waiting_for_email, F.text)
async def process_client_email(message: Message, state: FSMContext):
    if message.text == "🔙 Назад":
        await clients_section(message)
        await state.clear()
        return
    
    email = message.text if message.text != "-" else None
    await state.update_data(client_email=email)
    await message.answer("Введите заметки о клиенте (или отправьте '-' чтобы пропустить):")
    await state.set_state(ClientStates.waiting_for_notes)

@router.message(ClientStates.waiting_for_notes, F.text)
async def process_client_notes(message: Message, state: FSMContext, db_session: AsyncSession, db_user: User):
    if message.text == "🔙 Назад":
        await clients_section(message)
        await state.clear()
        return
    
    notes = message.text if message.text != "-" else None
    data = await state.get_data()
    
    # Создаем нового клиента
    new_client = Client(
        user_id=db_user.id,
        name=data['client_name'],
        phone=data['client_phone'],
        email=data['client_email'],
        notes=notes
    )
    
    db_session.add(new_client)
    await db_session.commit()
    
    await message.answer(
        f"✅ <b>Клиент добавлен</b>\n\n"
        f"👤 <b>Имя:</b> {data['client_name']}\n"
        f"📞 <b>Телефон:</b> {data['client_phone'] or 'Не указан'}\n"
        f"📧 <b>Email:</b> {data['client_email'] or 'Не указан'}\n"
        f"📝 <b>Заметки:</b> {notes or 'Нет'}"
    )
    await state.clear()
    await clients_section(message)

@router.message(F.text == "📋 Список клиентов")
async def list_clients(message: Message, db_session: AsyncSession, db_user: User):
    # Получаем всех клиентов пользователя
    stmt = select(Client).where(Client.user_id == db_user.id).order_by(Client.created_at.desc())
    result = await db_session.execute(stmt)
    clients = result.scalars().all()
    
    if not clients:
        await message.answer("📝 У вас пока нет клиентов.")
        return
    
    clients_text = "👥 <b>Ваши клиенты:</b>\n\n"
    for i, client in enumerate(clients[:10], 1):  # Показываем первые 10
        clients_text += f"{i}. <b>{client.name}</b>\n"
        if client.phone:
            clients_text += f"   📞 {client.phone}\n"
        if client.email:
            clients_text += f"   📧 {client.email}\n"
        clients_text += f"   📅 Добавлен: {client.created_at.strftime('%d.%m.%Y')}\n\n"
    
    if len(clients) > 10:
        clients_text += f"<i>... и еще {len(clients) - 10} клиентов</i>"
    
    await message.answer(clients_text)

# ===== ОБРАБОТЧИКИ ПОСТАВЩИКОВ =====
@router.message(F.text == "🏢 Поставщики")
async def suppliers_section(message: Message):
    await message.answer("🏢 <b>Управление поставщиками</b>", reply_markup=get_suppliers_keyboard())

@router.message(F.text == "➕ Добавить поставщика")
async def add_supplier_start(message: Message, state: FSMContext):
    await message.answer(
        "Введите название поставщика:",
        reply_markup=get_back_keyboard()
    )
    await state.set_state(SupplierStates.waiting_for_name)

@router.message(SupplierStates.waiting_for_name, F.text)
async def process_supplier_name(message: Message, state: FSMContext, db_session: AsyncSession, db_user: User):
    if message.text == "🔙 Назад":
        await suppliers_section(message)
        await state.clear()
        return
    
    await state.update_data(supplier_name=message.text)
    await message.answer("Введите контактную информацию (телефон, email, адрес):")
    await state.set_state(SupplierStates.waiting_for_contact_info)

@router.message(SupplierStates.waiting_for_contact_info, F.text)
async def process_supplier_contact(message: Message, state: FSMContext, db_session: AsyncSession, db_user: User):
    if message.text == "🔙 Назад":
        await suppliers_section(message)
        await state.clear()
        return
    
    data = await state.get_data()
    
    new_supplier = Supplier(
        user_id=db_user.id,
        name=data['supplier_name'],
        contact_info=message.text
    )
    
    db_session.add(new_supplier)
    await db_session.commit()
    
    await message.answer(
        f"✅ <b>Поставщик добавлен</b>\n\n"
        f"🏢 <b>Название:</b> {data['supplier_name']}\n"
        f"📞 <b>Контакты:</b> {message.text}"
    )
    await state.clear()
    await suppliers_section(message)

# ===== ОБРАБОТЧИКИ ТОВАРОВ =====
@router.message(F.text == "📦 Товары")
async def products_section(message: Message):
    await message.answer("📦 <b>Управление товарами</b>", reply_markup=get_products_keyboard())

@router.message(F.text == "➕ Добавить товар")
async def add_product_start(message: Message, state: FSMContext):
    await message.answer(
        "Введите название товара:",
        reply_markup=get_back_keyboard()
    )
    await state.set_state(ProductStates.waiting_for_name)

@router.message(ProductStates.waiting_for_name, F.text)
async def process_product_name(message: Message, state: FSMContext, db_session: AsyncSession, db_user: User):
    if message.text == "🔙 Назад":
        await products_section(message)
        await state.clear()
        return
    
    await state.update_data(product_name=message.text)
    await message.answer("Введите цену закупки (или 0 если не учитывается):")
    await state.set_state(ProductStates.waiting_for_purchase_price)

@router.message(ProductStates.waiting_for_purchase_price, F.text)
async def process_purchase_price(message: Message, state: FSMContext):
    if message.text == "🔙 Назад":
        await products_section(message)
        await state.clear()
        return
    
    try:
        purchase_price = float(message.text)
        await state.update_data(purchase_price=purchase_price)
        await message.answer("Введите цену продажи:")
        await state.set_state(ProductStates.waiting_for_selling_price)
    except ValueError:
        await message.answer("❌ Введите корректную цену (число):")

@router.message(ProductStates.waiting_for_selling_price, F.text)
async def process_selling_price(message: Message, state: FSMContext):
    if message.text == "🔙 Назад":
        await products_section(message)
        await state.clear()
        return
    
    try:
        selling_price = float(message.text)
        await state.update_data(selling_price=selling_price)
        await message.answer("Введите количество на складе:")
        await state.set_state(ProductStates.waiting_for_quantity)
    except ValueError:
        await message.answer("❌ Введите корректную цену (число):")

@router.message(ProductStates.waiting_for_quantity, F.text)
async def process_product_quantity(message: Message, state: FSMContext, db_session: AsyncSession, db_user: User):
    if message.text == "🔙 Назад":
        await products_section(message)
        await state.clear()
        return
    
    try:
        quantity = int(message.text)
        data = await state.get_data()
        
        new_product = Product(
            user_id=db_user.id,
            name=data['product_name'],
            purchase_price=data['purchase_price'],
            selling_price=data['selling_price'],
            quantity=quantity
        )
        
        db_session.add(new_product)
        await db_session.commit()
        
        profit = data['selling_price'] - data['purchase_price']
        await message.answer(
            f"✅ <b>Товар добавлен</b>\n\n"
            f"📦 <b>Название:</b> {data['product_name']}\n"
            f"💰 <b>Цена закупки:</b> {data['purchase_price']} руб.\n"
            f"💰 <b>Цена продажи:</b> {data['selling_price']} руб.\n"
            f"📊 <b>Прибыль:</b> {profit:.2f} руб.\n"
            f"📦 <b>Количество:</b> {quantity} шт."
        )
        await state.clear()
        await products_section(message)
    except ValueError:
        await message.answer("❌ Введите корректное количество (целое число):")

# ===== ОБРАБОТЧИКИ УСЛУГ =====
@router.message(F.text == "🛠️ Услуги")
async def services_section(message: Message):
    await message.answer("🛠️ <b>Управление услугами</b>", reply_markup=get_services_keyboard())

@router.message(F.text == "➕ Добавить услугу")
async def add_service_start(message: Message, state: FSMContext):
    await message.answer(
        "Введите название услуги:",
        reply_markup=get_back_keyboard()
    )
    await state.set_state(ServiceStates.waiting_for_name)

@router.message(ServiceStates.waiting_for_name, F.text)
async def process_service_name(message: Message, state: FSMContext, db_session: AsyncSession, db_user: User):
    if message.text == "🔙 Назад":
        await services_section(message)
        await state.clear()
        return
    
    await state.update_data(service_name=message.text)
    await message.answer("Введите цену услуги:")
    await state.set_state(ServiceStates.waiting_for_price)

@router.message(ServiceStates.waiting_for_price, F.text)
async def process_service_price(message: Message, state: FSMContext):
    if message.text == "🔙 Назад":
        await services_section(message)
        await state.clear()
        return
    
    try:
        price = float(message.text)
        await state.update_data(service_price=price)
        await message.answer("Введите длительность услуги в минутах (или 0 если не важно):")
        await state.set_state(ServiceStates.waiting_for_duration)
    except ValueError:
        await message.answer("❌ Введите корректную цену (число):")

@router.message(ServiceStates.waiting_for_duration, F.text)
async def process_service_duration(message: Message, state: FSMContext, db_session: AsyncSession, db_user: User):
    if message.text == "🔙 Назад":
        await services_section(message)
        await state.clear()
        return
    
    try:
        duration = int(message.text)
        data = await state.get_data()
        
        new_service = Service(
            user_id=db_user.id,
            name=data['service_name'],
            price=data['service_price'],
            duration=duration if duration > 0 else None
        )
        
        db_session.add(new_service)
        await db_session.commit()
        
        duration_text = f"{duration} мин." if duration > 0 else "Не ограничена"
        await message.answer(
            f"✅ <b>Услуга добавлена</b>\n\n"
            f"🛠️ <b>Название:</b> {data['service_name']}\n"
            f"💰 <b>Цена:</b> {data['service_price']} руб.\n"
            f"⏱️ <b>Длительность:</b> {duration_text}"
        )
        await state.clear()
        await services_section(message)
    except ValueError:
        await message.answer("❌ Введите корректную длительность (целое число):")

# ===== ОБРАБОТЧИК НАЗАД =====
@router.message(F.text == "🔙 Назад")
async def back_to_directory(message: Message, state: FSMContext):
    await state.clear()
    await cmd_directory(message)
