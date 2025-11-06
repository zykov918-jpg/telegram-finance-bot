from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from database.models import Transaction, Client, Booking, Product, Service

class BusinessAnalytics:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session
    
    async def get_financial_health(self, user_id: int):
        """Оценка финансового здоровья бизнеса"""
        # Статистика за разные периоды
        current_month = await self._get_period_stats(user_id, 30)
        previous_month = await self._get_period_stats(user_id, 60, 30)
        
        if not current_month['total_income']:
            return {
                'score': 0,
                'status': 'Нет данных',
                'message': 'У вас пока нет финансовых операций. Начните вести учет!'
            }
        
        # Расчет показателей
        profit_margin = (current_month['profit'] / current_month['total_income'] * 100) if current_month['total_income'] > 0 else 0
        growth_rate = self._calculate_growth_rate(current_month['total_income'], previous_month['total_income'])
        
        # Оценка здоровья
        score = 0
        messages = []
        
        # Прибыльность
        if profit_margin > 20:
            score += 3
            messages.append("✅ Отличная рентабельность!")
        elif profit_margin > 10:
            score += 2
            messages.append("⚠️ Нормальная рентабельность")
        elif profit_margin > 0:
            score += 1
            messages.append("❌ Низкая рентабельность")
        else:
            messages.append("🚨 Убыточность! Срочно примите меры")
        
        # Рост
        if growth_rate > 20:
            score += 2
            messages.append("📈 Быстрый рост доходов!")
        elif growth_rate > 0:
            score += 1
            messages.append("📈 Доходы растут")
        else:
            messages.append("📉 Доходы снижаются")
        
        # Стабильность доходов
        income_consistency = await self._get_income_consistency(user_id, 30)
        if income_consistency > 0.7:
            score += 2
            messages.append("💪 Стабильные доходы")
        elif income_consistency > 0.4:
            score += 1
            messages.append("⚠️ Нестабильные доходы")
        else:
            messages.append("🎢 Очень нестабильные доходы")
        
        # Определение статуса
        if score >= 5:
            status = "Отличное"
        elif score >= 3:
            status = "Хорошее" 
        elif score >= 1:
            status = "Удовлетворительное"
        else:
            status = "Критическое"
        
        return {
            'score': score,
            'status': status,
            'profit_margin': profit_margin,
            'growth_rate': growth_rate,
            'messages': messages,
            'current_month': current_month,
            'previous_month': previous_month
        }
    
    async def get_client_analytics(self, user_id: int, days: int = 90):
        """Аналитика по клиентам"""
        start_date = datetime.now() - timedelta(days=days)
        
        # Топ клиентов по доходам
        stmt = select(
            Client.name,
            Client.id,
            func.count(Booking.id).label('visits'),
            func.sum(Service.price).label('total_spent')
        ).select_from(Booking).join(Client).join(Service).where(
            Booking.user_id == user_id,
            Booking.status == 'completed',
            Booking.booking_time >= start_date
        ).group_by(Client.id, Client.name).order_by(func.sum(Service.price).desc())
        
        result = await self.db_session.execute(stmt)
        top_clients = result.all()
        
        # Общая статистика
        total_clients = len(top_clients)
        avg_visits = sum(client.visits for client in top_clients) / total_clients if total_clients > 0 else 0
        avg_spent = sum(client.total_spent for client in top_clients) / total_clients if total_clients > 0 else 0
        
        return {
            'top_clients': top_clients[:10],  # Топ-10 клиентов
            'total_clients': total_clients,
            'avg_visits': avg_visits,
            'avg_spent': avg_spent
        }
    
    async def get_service_analytics(self, user_id: int, days: int = 90):
        """Аналитика по услугам"""
        start_date = datetime.now() - timedelta(days=days)
        
        stmt = select(
            Service.name,
            Service.price,
            func.count(Booking.id).label('bookings_count'),
            func.sum(Service.price).label('total_income')
        ).select_from(Booking).join(Service).where(
            Booking.user_id == user_id,
            Booking.status == 'completed', 
            Booking.booking_time >= start_date
        ).group_by(Service.id, Service.name, Service.price).order_by(func.sum(Service.price).desc())
        
        result = await self.db_session.execute(stmt)
        services_data = result.all()
        
        total_income = sum(service.total_income for service in services_data)
        
        return {
            'services': services_data,
            'total_income': total_income,
            'most_popular': services_data[0] if services_data else None,
            'least_popular': services_data[-1] if services_data else None
        }
    
    async def get_product_analytics(self, user_id: int):
        """Аналитика по товарам"""
        stmt = select(Product).where(Product.user_id == user_id).order_by(Product.quantity)
        result = await self.db_session.execute(stmt)
        products = result.scalars().all()
        
        low_stock = [p for p in products if p.quantity <= 3 and p.quantity > 0]
        out_of_stock = [p for p in products if p.quantity == 0]
        
        total_inventory_value = sum(p.quantity * p.purchase_price for p in products if p.purchase_price)
        
        return {
            'products': products,
            'low_stock': low_stock,
            'out_of_stock': out_of_stock,
            'total_inventory_value': total_inventory_value
        }
    
    async def generate_recommendations(self, user_id: int):
        """Генерация умных рекомендаций"""
        recommendations = []
        
        # Финансовые рекомендации
        financial_health = await self.get_financial_health(user_id)
        if financial_health['profit_margin'] < 10:
            recommendations.append("💡 <b>Повысьте рентабельность:</b> Увеличьте цены или сократите расходы")
        
        if financial_health['growth_rate'] < 0:
            recommendations.append("📈 <b>Стимулируйте рост:</b> Запустите акцию или улучшите маркетинг")
        
        # Клиентские рекомендации
        client_analytics = await self.get_client_analytics(user_id)
        if client_analytics['avg_visits'] < 2:
            recommendations.append("👥 <b>Программа лояльности:</b> Предложите скидки постоянным клиентам")
        
        # Товарные рекомендации
        product_analytics = await self.get_product_analytics(user_id)
        if product_analytics['low_stock']:
            recommendations.append("📦 <b>Пополните запасы:</b> Следующие товары заканчиваются: " + 
                                 ", ".join(p.name for p in product_analytics['low_stock'][:3]))
        
        if product_analytics['out_of_stock']:
            recommendations.append("🚨 <b>Срочно закупите:</b> Эти товары закончились: " + 
                                 ", ".join(p.name for p in product_analytics['out_of_stock'][:3]))
        
        # Сервисные рекомендации
        service_analytics = await self.get_service_analytics(user_id)
        if service_analytics['services']:
            most_popular = service_analytics['most_popular']
            least_popular = service_analytics['least_popular']
            
            recommendations.append(f"🛠️ <b>Популярная услуга:</b> '{most_popular.name}' приносит {most_popular.total_income:.0f} руб.")
            
            if len(service_analytics['services']) > 1:
                recommendations.append(f"💡 <b>Улучшите услугу:</b> '{least_popular.name}' приносит всего {least_popular.total_income:.0f} руб.")
        
        # Общие рекомендации
        if len(recommendations) == 0:
            recommendations.append("🎉 <b>Отличная работа!</b> Ваш бизнес в хорошей форме. Продолжайте в том же духе!")
        
        return recommendations
    
    async def _get_period_stats(self, user_id: int, days: int, offset: int = 0):
        """Получить статистику за период"""
        end_date = datetime.now() - timedelta(days=offset)
        start_date = end_date - timedelta(days=days)
        
        # Доходы
        income_stmt = select(func.sum(Transaction.amount)).where(
            Transaction.user_id == user_id,
            Transaction.type == 'income',
            Transaction.transaction_date >= start_date,
            Transaction.transaction_date < end_date
        )
        income_result = await self.db_session.execute(income_stmt)
        total_income = income_result.scalar() or 0
        
        # Расходы
        expense_stmt = select(func.sum(Transaction.amount)).where(
            Transaction.user_id == user_id,
            Transaction.type == 'expense', 
            Transaction.transaction_date >= start_date,
            Transaction.transaction_date < end_date
        )
        expense_result = await self.db_session.execute(expense_stmt)
        total_expenses = expense_result.scalar() or 0
        
        return {
            'total_income': total_income,
            'total_expenses': total_expenses,
            'profit': total_income - total_expenses
        }
    
    def _calculate_growth_rate(self, current, previous):
        """Рассчитать темп роста"""
        if previous == 0:
            return 100 if current > 0 else 0
        return ((current - previous) / previous) * 100
    
    async def _get_income_consistency(self, user_id: int, days: int):
        """Оценить стабильность доходов"""
        # Простая реализация - считаем дни с доходами
        start_date = datetime.now() - timedelta(days=days)
        
        stmt = select(func.count(func.distinct(func.date(Transaction.transaction_date)))).where(
            Transaction.user_id == user_id,
            Transaction.type == 'income',
            Transaction.transaction_date >= start_date
        )
        
        result = await self.db_session.execute(stmt)
        days_with_income = result.scalar() or 0
        
        return days_with_income / days
