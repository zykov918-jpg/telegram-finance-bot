from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime, timedelta

from database.models import User, Transaction, Client, Booking, Product, Service
from .analytics import BusinessAnalytics
from .keyboards import get_reports_keyboard, get_period_keyboard, get_report_type_keyboard

router = Router()

# ===== ГЛАВНОЕ МЕНЮ ОТЧЕТОВ =====
@router.message(F.text == "📊 Отчеты")
@router.message(Command("reports"))
async def cmd_reports(message: Message, db_user: User, db_session: AsyncSession):
    analytics = BusinessAnalytics(db_session)
    
    # Быстрая оценка состояния
    health = await analytics.get_financial_health(db_user.id)
    
    reports_text = (
        "📊 <b>Отчеты и аналитика</b>\n\n"
        f"💼 <b>Состояние бизнеса:</b> {health['status']}\n"
    )
    
    if health['score'] > 0:
        reports_text += f"📈 <b>Оценка:</b> {health['score']}/7 баллов\n\n"
    
    reports_text += (
        "Выберите тип отчета:\n\n"
        "📊 <b>Финансовый отчет</b> - доходы, расходы, прибыль\n"
        "👥 <b>Клиентская аналитика</b> - лучшие клиенты, лояльность\n" 
        "📦 <b>Анализ товаров</b> - остатки, оборачиваемость\n"
        "🛠️ <b>Анализ услуг</b> - популярность, доходность\n"
        "💡 <b>Рекомендации</b> - умные советы по развитию\n"
        "📈 <b>Общая статистика</b> - ключевые метрики"
    )
    
    await message.answer(reports_text, reply_markup=get_reports_keyboard())

# ===== ФИНАНСОВЫЙ ОТЧЕТ =====
@router.message(F.text == "📊 Финансовый отчет")
async def financial_report(message: Message, db_session: AsyncSession, db_user: User):
    analytics = BusinessAnalytics(db_session)
    health = await analytics.get_financial_health(db_user.id)
    
    report_text = (
        "💰 <b>Финансовый отчет</b>\n\n"
        f"💼 <b>Состояние:</b> {health['status']}\n"
        f"📊 <b>Рентабельность:</b> {health['profit_margin']:.1f}%\n"
        f"📈 <b>Рост доходов:</b> {health['growth_rate']:.1f}%\n\n"
    )
    
    if health['current_month']:
        current = health['current_month']
        report_text += (
            "<b>Текущий месяц:</b>\n"
            f"   💰 Доходы: {current['total_income']:.2f} руб.\n"
            f"   📊 Расходы: {current['total_expenses']:.2f} руб.\n"
            f"   💵 Прибыль: {current['profit']:.2f} руб.\n\n"
        )
    
    if health['previous_month'] and health['previous_month']['total_income'] > 0:
        previous = health['previous_month']
        report_text += (
            "<b>Предыдущий месяц:</b>\n"
            f"   💰 Доходы: {previous['total_income']:.2f} руб.\n"
            f"   📊 Расходы: {previous['total_expenses']:.2f} руб.\n"
            f"   💵 Прибыль: {previous['profit']:.2f} руб.\n\n"
        )
    
    # Статистика по категориям расходов
    categories_stmt = select(
        Transaction.category,
        func.sum(Transaction.amount).label('total')
    ).where(
        Transaction.user_id == db_user.id,
        Transaction.type == 'expense',
        Transaction.transaction_date >= datetime.now() - timedelta(days=30),
        Transaction.category.isnot(None)
    ).group_by(Transaction.category)
    
    categories_result = await db_session.execute(categories_stmt)
    categories = categories_result.all()
    
    if categories:
        report_text += "<b>Расходы по категориям (30 дней):</b>\n"
        for category, total in categories:
            report_text += f"   {category}: {total:.2f} руб.\n"
    
    await message.answer(report_text)

# ===== КЛИЕНТСКАЯ АНАЛИТИКА =====
@router.message(F.text == "👥 Клиентская аналитика")
async def client_analytics(message: Message, db_session: AsyncSession, db_user: User):
    analytics = BusinessAnalytics(db_session)
    client_data = await analytics.get_client_analytics(db_user.id)
    
    analytics_text = (
        "👥 <b>Клиентская аналитика</b>\n\n"
        f"📊 <b>Всего клиентов:</b> {client_data['total_clients']}\n"
        f"📈 <b>Среднее посещений:</b> {client_data['avg_visits']:.1f}\n"
        f"💰 <b>Средние траты:</b> {client_data['avg_spent']:.2f} руб.\n\n"
    )
    
    if client_data['top_clients']:
        analytics_text += "<b>Топ-5 клиентов по доходам:</b>\n"
        for i, client in enumerate(client_data['top_clients'][:5], 1):
            analytics_text += (
                f"{i}. <b>{client.name}</b>\n"
                f"   🎯 Посещений: {client.visits}\n"
                f"   💰 Потратил: {client.total_spent:.2f} руб.\n"
                f"   📊 В среднем: {client.total_spent/client.visits:.2f} руб./визит\n\n"
            )
    
    await message.answer(analytics_text)

# ===== АНАЛИЗ ТОВАРОВ =====
@router.message(F.text == "📦 Анализ товаров")
async def product_analytics(message: Message, db_session: AsyncSession, db_user: User):
    analytics = BusinessAnalytics(db_session)
    product_data = await analytics.get_product_analytics(db_user.id)
    
    analytics_text = "📦 <b>Анализ товаров</b>\n\n"
    
    if not product_data['products']:
        analytics_text += "📝 У вас пока нет товаров в справочнике."
        await message.answer(analytics_text)
        return
    
    # Общая информация
    analytics_text += (
        f"📊 <b>Всего товаров:</b> {len(product_data['products'])}\n"
        f"💰 <b>Стоимость запасов:</b> {product_data['total_inventory_value']:.2f} руб.\n\n"
    )
    
    # Товары с низким запасом
    if product_data['low_stock']:
        analytics_text += "⚠️ <b>Товары с низким запасом:</b>\n"
        for product in product_data['low_stock']:
            profit = product.selling_price - product.purchase_price if product.purchase_price else 0
            profit_margin = (profit / product.selling_price * 100) if product.selling_price > 0 else 0
            
            analytics_text += (
                f"• <b>{product.name}</b>\n"
                f"   📦 Остаток: {product.quantity} шт.\n"
                f"   💰 Цена: {product.selling_price} руб.\n"
                f"   📈 Маржа: {profit_margin:.1f}%\n\n"
            )
    
    # Отсутствующие товары
    if product_data['out_of_stock']:
        analytics_text += "🚨 <b>Товары нет в наличии:</b>\n"
        for product in product_data['out_of_stock'][:5]:
            analytics_text += f"• {product.name}\n"
        analytics_text += "\n"
    
    # Самые прибыльные товары
    profitable_products = [p for p in product_data['products'] if p.purchase_price and p.selling_price > p.purchase_price]
    if profitable_products:
        profitable_products.sort(key=lambda x: (x.selling_price - x.purchase_price) * x.quantity, reverse=True)
        
        analytics_text += "💰 <b>Самые прибыльные товары:</b>\n"
        for product in profitable_products[:3]:
            total_profit = (product.selling_price - product.purchase_price) * product.quantity
            analytics_text += (
                f"• <b>{product.name}</b>\n"
                f"   💰 Прибыль: {total_profit:.2f} руб.\n"
                f"   📦 На складе: {product.quantity} шт.\n\n"
            )
    
    await message.answer(analytics_text)

# ===== АНАЛИЗ УСЛУГ =====
@router.message(F.text == "🛠️ Анализ услуг")
async def service_analytics(message: Message, db_session: AsyncSession, db_user: User):
    analytics = BusinessAnalytics(db_session)
    service_data = await analytics.get_service_analytics(db_user.id)
    
    analytics_text = "🛠️ <b>Анализ услуг</b>\n\n"
    
    if not service_data['services']:
        analytics_text += "📝 У вас пока нет завершенных записей на услуги."
        await message.answer(analytics_text)
        return
    
    analytics_text += (
        f"📊 <b>Всего услуг:</b> {len(service_data['services'])}\n"
        f"💰 <b>Общий доход:</b> {service_data['total_income']:.2f} руб.\n\n"
    )
    
    # Топ услуг
    analytics_text += "<b>Топ услуг по доходности:</b>\n"
    for i, service in enumerate(service_data['services'][:5], 1):
        analytics_text += (
            f"{i}. <b>{service.name}</b>\n"
            f"   💰 Цена: {service.price} руб.\n"
            f"   📊 Заказов: {service.bookings_count}\n"
            f"   📈 Доход: {service.total_income:.2f} руб.\n\n"
        )
    
    # Самая популярная услуга
    if service_data['most_popular']:
        popular = service_data['most_popular']
        analytics_text += (
            f"🏆 <b>Самая популярная услуга:</b>\n"
            f"   {popular.name} - {popular.total_income:.2f} руб.\n\n"
        )
    
    await message.answer(analytics_text)

# ===== РЕКОМЕНДАЦИИ =====
@router.message(F.text == "💡 Рекомендации")
async def business_recommendations(message: Message, db_session: AsyncSession, db_user: User):
    analytics = BusinessAnalytics(db_session)
    recommendations = await analytics.generate_recommendations(db_user.id)
    
    recommendations_text = "💡 <b>Рекомендации для вашего бизнеса</b>\n\n"
    
    for i, recommendation in enumerate(recommendations, 1):
        recommendations_text += f"{i}. {recommendation}\n\n"
    
    # Общая оценка
    health = await analytics.get_financial_health(db_user.id)
    recommendations_text += f"📊 <b>Общая оценка:</b> {health['status']} ({health['score']}/7 баллов)"
    
    await message.answer(recommendations_text)

# ===== ОБЩАЯ СТАТИСТИКА =====
@router.message(F.text == "📈 Общая статистика")
async def general_statistics(message: Message, db_session: AsyncSession, db_user: User):
    # Собираем статистику из разных модулей
    stats_text = "📈 <b>Общая статистика бизнеса</b>\n\n"
    
    # Клиенты
    clients_stmt = select(func.count(Client.id)).where(Client.user_id == db_user.id)
    clients_result = await db_session.execute(clients_stmt)
    clients_count = clients_result.scalar() or 0
    stats_text += f"👥 <b>Клиенты:</b> {clients_count}\n"
    
    # Товары
    products_stmt = select(func.count(Product.id)).where(Product.user_id == db_user.id)
    products_result = await db_session.execute(products_stmt)
    products_count = products_result.scalar() or 0
    stats_text += f"📦 <b>Товары:</b> {products_count}\n"
    
    # Услуги
    services_stmt = select(func.count(Service.id)).where(Service.user_id == db_user.id)
    services_result = await db_session.execute(services_stmt)
    services_count = services_result.scalar() or 0
    stats_text += f"🛠️ <b>Услуги:</b> {services_count}\n"
    
    # Активные записи
    bookings_stmt = select(func.count(Booking.id)).where(
        Booking.user_id == db_user.id,
        Booking.status == 'confirmed',
        Booking.booking_time >= datetime.now()
    )
    bookings_result = await db_session.execute(bookings_stmt)
    active_bookings = bookings_result.scalar() or 0
    stats_text += f"📅 <b>Активные записи:</b> {active_bookings}\n\n"
    
    # Финансы (30 дней)
    income_stmt = select(func.sum(Transaction.amount)).where(
        Transaction.user_id == db_user.id,
        Transaction.type == 'income',
        Transaction.transaction_date >= datetime.now() - timedelta(days=30)
    )
    income_result = await db_session.execute(income_stmt)
    monthly_income = income_result.scalar() or 0
    
    expense_stmt = select(func.sum(Transaction.amount)).where(
        Transaction.user_id == db_user.id,
        Transaction.type == 'expense',
        Transaction.transaction_date >= datetime.now() - timedelta(days=30)
    )
    expense_result = await db_session.execute(expense_stmt)
    monthly_expenses = expense_result.scalar() or 0
    
    stats_text += (
        "💰 <b>Финансы (30 дней):</b>\n"
        f"   📈 Доходы: {monthly_income:.2f} руб.\n"
        f"   📊 Расходы: {monthly_expenses:.2f} руб.\n"
        f"   💵 Прибыль: {monthly_income - monthly_expenses:.2f} руб.\n"
    )
    
    await message.answer(stats_text)

# ===== ОБРАБОТЧИК НАЗАД =====
@router.message(F.text == "🔙 Назад")
async def back_to_reports(message: Message, state: FSMContext, db_user: User, db_session: AsyncSession):
    await state.clear()
    await cmd_reports(message, db_user, db_session)
