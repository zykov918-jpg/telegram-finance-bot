from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from database.models import Transaction, Booking, User

class AccountingService:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session
    
    async def create_transaction(self, user_id: int, transaction_type: str, amount: float, 
                               description: str = None, category: str = None, booking_id: int = None):
        """Создать финансовую операцию"""
        transaction = Transaction(
            user_id=user_id,
            type=transaction_type,
            amount=amount,
            description=description,
            category=category,
            booking_id=booking_id,
            transaction_date=datetime.now()
        )
        
        self.db_session.add(transaction)
        await self.db_session.commit()
        await self.db_session.refresh(transaction)
        
        return transaction
    
    async def get_user_transactions(self, user_id: int, days: int = 30, transaction_type: str = None):
        """Получить операции пользователя за период"""
        start_date = datetime.now() - timedelta(days=days)
        
        stmt = select(Transaction).where(
            Transaction.user_id == user_id,
            Transaction.transaction_date >= start_date
        )
        
        if transaction_type:
            stmt = stmt.where(Transaction.type == transaction_type)
        
        stmt = stmt.order_by(Transaction.transaction_date.desc())
        
        result = await self.db_session.execute(stmt)
        return result.scalars().all()
    
    async def get_financial_stats(self, user_id: int, days: int = 30):
        """Получить финансовую статистику"""
        start_date = datetime.now() - timedelta(days=days)
        
        # Доходы
        income_stmt = select(func.sum(Transaction.amount)).where(
            Transaction.user_id == user_id,
            Transaction.type == 'income',
            Transaction.transaction_date >= start_date
        )
        income_result = await self.db_session.execute(income_stmt)
        total_income = income_result.scalar() or 0
        
        # Расходы
        expense_stmt = select(func.sum(Transaction.amount)).where(
            Transaction.user_id == user_id,
            Transaction.type == 'expense',
            Transaction.transaction_date >= start_date
        )
        expense_result = await self.db_session.execute(expense_stmt)
        total_expenses = expense_result.scalar() or 0
        
        # Прибыль
        profit = total_income - total_expenses
        
        # Количество операций
        transactions_count_stmt = select(func.count(Transaction.id)).where(
            Transaction.user_id == user_id,
            Transaction.transaction_date >= start_date
        )
        transactions_count_result = await self.db_session.execute(transactions_count_stmt)
        transactions_count = transactions_count_result.scalar() or 0
        
        return {
            'total_income': total_income,
            'total_expenses': total_expenses,
            'profit': profit,
            'transactions_count': transactions_count
        }
    
    async def create_income_from_completed_bookings(self, user_id: int):
        """Создать доходы из завершенных записей без транзакций"""
        # Находим завершенные записи без связанных транзакций
        stmt = select(Booking).join(Booking.service).where(
            Booking.user_id == user_id,
            Booking.status == 'completed',
            ~Booking.transaction.has()  # Нет связанной транзакции
        )
        
        result = await self.db_session.execute(stmt)
        completed_bookings = result.scalars().all()
        
        created_count = 0
        for booking in completed_bookings:
            # Создаем транзакцию дохода
            await self.create_transaction(
                user_id=user_id,
                transaction_type='income',
                amount=booking.service.price,
                description=f"Услуга: {booking.service.name} для {booking.client.name}",
                category='services',
                booking_id=booking.id
            )
            created_count += 1
        
        return created_count
    
    async def get_expense_categories_stats(self, user_id: int, days: int = 30):
        """Статистика по категориям расходов"""
        start_date = datetime.now() - timedelta(days=days)
        
        stmt = select(
            Transaction.category,
            func.sum(Transaction.amount).label('total')
        ).where(
            Transaction.user_id == user_id,
            Transaction.type == 'expense',
            Transaction.transaction_date >= start_date,
            Transaction.category.isnot(None)
        ).group_by(Transaction.category)
        
        result = await self.db_session.execute(stmt)
        return result.all()
