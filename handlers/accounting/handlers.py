from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timedelta

from database.models import User, Transaction
from services.accounting_service import AccountingService
from .states import IncomeStates, ExpenseStates, ManualTransactionStates
from .keyboards import (
    get_accounting_keyboard, get_back_keyboard, get_transaction_type_keyboard,
    get_expense_categories_keyboard, get_auto_accounting_keyboard
)

router = Router()

# ===== ГЛАВНОЕ МЕНЮ УЧЕТА =====
@router.message(F.text == "💰 Учет")
@router.message(Command("accounting"))
async def cmd_accounting(message: Message, db_user: User, db_session: AsyncSession):
    accounting_service = AccountingService(db_session)
    stats = await accounting_service.get_financial_stats(db_user.id, days=30)
    
    accounting_text = (
        "💰 <b>Финансовый учет</b>\n\n"
        f"📈 <b>Доходы за 30 дней:</b> {stats['total_income']:.2f} руб.\n"
        f"📊 <b>Расходы за 30 дней:</b> {stats['total_expenses']:.2f} руб.\n"
        f"💵 <b>Прибыль:</b> {stats['profit']:.2f} руб.\n"
        f"📋 <b>Операций:</b> {stats['transactions_count']}\n\n"
        "Выберите действие:"
    )
    await message.answer(accounting_text, reply_markup=get_accounting_keyboard())

# ===== ДОБАВЛЕНИЕ ДОХОДА =====
@router.message(F.text == "💰 Доход")
async def add_income_start(message: Message, state: FSMContext):
    await message.answer(
        "Введите сумму дохода:",
        reply_markup=get_back_keyboard()
    )
    await state.set_state(IncomeStates.waiting_for_amount)

@router.message(IncomeStates.waiting_for_amount, F.text)
async def process_income_amount(message: Message, state: FSMContext):
    if message.text == "🔙 Назад":
        await cmd_accounting(message)
        await state.clear()
        return
    
    try:
        amount = float(message.text)
        if amount <= 0:
            await message.answer("❌ Сумма должна быть больше 0. Попробуйте еще раз:")
            return
        
        await state.update_data(income_amount=amount)
        await message.answer("Введите описание дохода:")
        await state.set_state(IncomeStates.waiting_for_description)
        
    except ValueError:
        await message.answer("❌ Введите корректную сумму (число):")

@router.message(IncomeStates.waiting_for_description, F.text)
async def process_income_description(message: Message, state: FSMContext, db_session: AsyncSession, db_user: User):
    if message.text == "🔙 Назад":
        await cmd_accounting(message)
        await state.clear()
        return
    
    data = await state.get_data()
    
    accounting_service = AccountingService(db_session)
    transaction = await accounting_service.create_transaction(
        user_id=db_user.id,
        transaction_type='income',
        amount=data['income_amount'],
        description=message.text,
        category='other_income'
    )
    
    await message.answer(
        f"✅ <b>Доход добавлен!</b>\n\n"
        f"💰 <b>Сумма:</b> {data['income_amount']:.2f} руб.\n"
        f"📝 <b>Описание:</b> {message.text}\n"
        f"📅 <b>Дата:</b> {transaction.transaction_date.strftime('%d.%m.%Y %H:%M')}"
    )
    await state.clear()
    await cmd_accounting(message)

# ===== ДОБАВЛЕНИЕ РАСХОДА =====
@router.message(F.text == "📊 Расход")
async def add_expense_start(message: Message, state: FSMContext):
    await message.answer(
        "Введите сумму расхода:",
        reply_markup=get_back_keyboard()
    )
    await state.set_state(ExpenseStates.waiting_for_amount)

@router.message(ExpenseStates.waiting_for_amount, F.text)
async def process_expense_amount(message: Message, state: FSMContext):
    if message.text == "🔙 Назад":
        await cmd_accounting(message)
        await state.clear()
        return
    
    try:
        amount = float(message.text)
        if amount <= 0:
            await message.answer("❌ Сумма должна быть больше 0. Попробуйте еще раз:")
            return
        
        await state.update_data(expense_amount=amount)
        await message.answer("Введите описание расхода:")
        await state.set_state(ExpenseStates.waiting_for_description)
        
    except ValueError:
        await message.answer("❌ Введите корректную сумму (число):")

@router.message(ExpenseStates.waiting_for_description, F.text)
async def process_expense_description(message: Message, state: FSMContext):
    if message.text == "🔙 Назад":
        await cmd_accounting(message)
        await state.clear()
        return
    
    await state.update_data(expense_description=message.text)
    await message.answer("Выберите категорию расхода:", reply_markup=get_expense_categories_keyboard())
    await state.set_state(ExpenseStates.waiting_for_category)

@router.callback_query(F.data.startswith("category_"), ExpenseStates.waiting_for_category)
async def process_expense_category(callback: CallbackQuery, state: FSMContext, db_session: AsyncSession, db_user: User):
    category_map = {
        "category_purchases": "🛒 Закупки",
        "category_rent": "🏢 Аренда", 
        "category_salary": "💼 Зарплаты",
        "category_utilities": "⚡ Коммуналка",
        "category_transport": "🚗 Транспорт",
        "category_marketing": "📱 Реклама",
        "category_other": "📦 Прочие"
    }
    
    category = category_map.get(callback.data, "📦 Прочие")
    data = await state.get_data()
    
    accounting_service = AccountingService(db_session)
    transaction = await accounting_service.create_transaction(
        user_id=db_user.id,
        transaction_type='expense',
        amount=data['expense_amount'],
        description=data['expense_description'],
        category=category
    )
    
    await callback.message.answer(
        f"✅ <b>Расход добавлен!</b>\n\n"
        f"💰 <b>Сумма:</b> {data['expense_amount']:.2f} руб.\n"
        f"📝 <b>Описание:</b> {data['expense_description']}\n"
        f"🏷️ <b>Категория:</b> {category}\n"
        f"📅 <b>Дата:</b> {transaction.transaction_date.strftime('%d.%m.%Y %H:%M')}"
    )
    await state.clear()
    await cmd_accounting(callback.message)
    await callback.answer()

# ===== РУЧНАЯ ФИНАНСОВАЯ ОПЕРАЦИЯ =====
@router.message(F.text == "📈 Финансовая операция")
async def manual_transaction_start(message: Message, state: FSMContext):
    await message.answer(
        "Выберите тип операции:",
        reply_markup=get_transaction_type_keyboard()
    )
    await state.set_state(ManualTransactionStates.waiting_for_type)

@router.callback_query(F.data.startswith("transaction_"), ManualTransactionStates.waiting_for_type)
async def process_manual_type(callback: CallbackQuery, state: FSMContext):
    transaction_type = "income" if callback.data == "transaction_income" else "expense"
    await state.update_data(manual_type=transaction_type)
    
    type_text = "дохода" if transaction_type == "income" else "расхода"
    await callback.message.answer(f"Введите сумму {type_text}:", reply_markup=get_back_keyboard())
    await state.set_state(ManualTransactionStates.waiting_for_amount)
    await callback.answer()

@router.message(ManualTransactionStates.waiting_for_amount, F.text)
async def process_manual_amount(message: Message, state: FSMContext):
    if message.text == "🔙 Назад":
        await cmd_accounting(message)
        await state.clear()
        return
    
    try:
        amount = float(message.text)
        if amount <= 0:
            await message.answer("❌ Сумма должна быть больше 0. Попробуйте еще раз:")
            return
        
        await state.update_data(manual_amount=amount)
        await message.answer("Введите описание операции:")
        await state.set_state(ManualTransactionStates.waiting_for_description)
        
    except ValueError:
        await message.answer("❌ Введите корректную сумму (число):")

@router.message(ManualTransactionStates.waiting_for_description, F.text)
async def process_manual_description(message: Message, state: FSMContext, db_session: AsyncSession, db_user: User):
    if message.text == "🔙 Назад":
        await cmd_accounting(message)
        await state.clear()
        return
    
    data = await state.get_data()
    
    accounting_service = AccountingService(db_session)
    transaction = await accounting_service.create_transaction(
        user_id=db_user.id,
        transaction_type=data['manual_type'],
        amount=data['manual_amount'],
        description=message.text,
        category='manual'
    )
    
    type_text = "Доход" if data['manual_type'] == "income" else "Расход"
    await message.answer(
        f"✅ <b>{type_text} добавлен!</b>\n\n"
        f"💰 <b>Сумма:</b> {data['manual_amount']:.2f} руб.\n"
        f"📝 <b>Описание:</b> {message.text}\n"
        f"📅 <b>Дата:</b> {transaction.transaction_date.strftime('%d.%m.%Y %H:%M')}"
    )
    await state.clear()
    await cmd_accounting(message)

# ===== ИСТОРИЯ ОПЕРАЦИЙ =====
@router.message(F.text == "📋 История операций")
async def show_transaction_history(message: Message, db_session: AsyncSession, db_user: User):
    accounting_service = AccountingService(db_session)
    transactions = await accounting_service.get_user_transactions(db_user.id, days=30)
    
    if not transactions:
        await message.answer("📝 У вас нет операций за последние 30 дней.")
        return
    
    history_text = "📋 <b>История операций (30 дней):</b>\n\n"
    
    for i, transaction in enumerate(transactions[:10], 1):  # Показываем последние 10
        type_icon = "💰" if transaction.type == "income" else "📊"
        type_text = "Доход" if transaction.type == "income" else "Расход"
        
        history_text += (
            f"{i}. {type_icon} <b>{type_text}</b>\n"
            f"   💰 {transaction.amount:.2f} руб.\n"
            f"   📝 {transaction.description or 'Без описания'}\n"
        )
        
        if transaction.category and transaction.category != 'manual':
            history_text += f"   🏷️ {transaction.category}\n"
        
        history_text += f"   📅 {transaction.transaction_date.strftime('%d.%m.%Y')}\n\n"
    
    if len(transactions) > 10:
        history_text += f"<i>... и еще {len(transactions) - 10} операций</i>"
    
    await message.answer(history_text)

# ===== БАЛАНС =====
@router.message(F.text == "💳 Баланс")
async def show_balance(message: Message, db_session: AsyncSession, db_user: User):
    accounting_service = AccountingService(db_session)
    
    # Статистика за разные периоды
    stats_30 = await accounting_service.get_financial_stats(db_user.id, days=30)
    stats_7 = await accounting_service.get_financial_stats(db_user.id, days=7)
    
    # Статистика по категориям расходов
    categories_stats = await accounting_service.get_expense_categories_stats(db_user.id, days=30)
    
    balance_text = (
        "💳 <b>Финансовый баланс</b>\n\n"
        "📈 <b>За 7 дней:</b>\n"
        f"   💰 Доходы: {stats_7['total_income']:.2f} руб.\n"
        f"   📊 Расходы: {stats_7['total_expenses']:.2f} руб.\n"
        f"   💵 Прибыль: {stats_7['profit']:.2f} руб.\n\n"
        "📈 <b>За 30 дней:</b>\n"
        f"   💰 Доходы: {stats_30['total_income']:.2f} руб.\n"
        f"   📊 Расходы: {stats_30['total_expenses']:.2f} руб.\n"
        f"   💵 Прибыль: {stats_30['profit']:.2f} руб.\n"
    )
    
    if categories_stats:
        balance_text += "\n🏷️ <b>Расходы по категориям (30 дней):</b>\n"
        for category, total in categories_stats:
            balance_text += f"   {category}: {total:.2f} руб.\n"
    
    await message.answer(balance_text)

# ===== АВТО-УЧЕТ =====
@router.message(F.text == "🔄 Авто-учет")
async def show_auto_accounting(message: Message, db_session: AsyncSession, db_user: User):
    accounting_service = AccountingService(db_session)
    
    # Проверяем, есть ли завершенные записи без транзакций
    completed_without_transactions = await accounting_service.create_income_from_completed_bookings(db_user.id)
    
    auto_text = (
        "🔄 <b>Автоматический учет</b>\n\n"
        "Система может автоматически создавать доходы из завершенных записей клиентов.\n\n"
    )
    
    if completed_without_transactions > 0:
        auto_text += f"✅ <b>Создано {completed_without_transactions} доходов из завершенных записей!</b>\n\n"
    
    auto_text += "Выберите действие:"
    
    await message.answer(auto_text, reply_markup=get_auto_accounting_keyboard())

@router.callback_query(F.data == "create_income_from_bookings")
async def create_income_from_bookings(callback: CallbackQuery, db_session: AsyncSession, db_user: User):
    accounting_service = AccountingService(db_session)
    created_count = await accounting_service.create_income_from_completed_bookings(db_user.id)
    
    if created_count > 0:
        await callback.message.answer(f"✅ Создано {created_count} доходов из завершенных записей!")
    else:
        await callback.message.answer("ℹ️ Нет завершенных записей для создания доходов.")
    
    await callback.answer()

# ===== ОБРАБОТЧИК НАЗАД =====
@router.message(F.text == "🔙 Назад")
async def back_to_accounting(message: Message, state: FSMContext, db_user: User, db_session: AsyncSession):
    await state.clear()
    await cmd_accounting(message, db_user, db_session)
