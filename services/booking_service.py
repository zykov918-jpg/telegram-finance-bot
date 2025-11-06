from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from database.models import Booking, Client, Service

class BookingService:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session
    
    async def get_available_clients(self, user_id: int):
        """Получить список клиентов пользователя"""
        stmt = select(Client).where(Client.user_id == user_id).order_by(Client.name)
        result = await self.db_session.execute(stmt)
        return result.scalars().all()
    
    async def get_available_services(self, user_id: int):
        """Получить список услуг пользователя"""
        stmt = select(Service).where(Service.user_id == user_id).order_by(Service.name)
        result = await self.db_session.execute(stmt)
        return result.scalars().all()
    
    async def check_time_availability(self, user_id: int, booking_time: datetime, duration: int = 60):
        """Проверить доступность времени для записи"""
        end_time = booking_time + timedelta(minutes=duration)
        
        stmt = select(Booking).where(
            and_(
                Booking.user_id == user_id,
                Booking.status == "confirmed",
                Booking.booking_time < end_time,
                Booking.booking_time + timedelta(minutes=60) > booking_time
            )
        )
        
        result = await self.db_session.execute(stmt)
        existing_booking = result.scalar_one_or_none()
        
        return existing_booking is None
    
    async def create_booking(self, user_id: int, client_id: int, service_id: int, booking_time: datetime):
        """Создать новую запись"""
        new_booking = Booking(
            user_id=user_id,
            client_id=client_id,
            service_id=service_id,
            booking_time=booking_time,
            status="confirmed"
        )
        
        self.db_session.add(new_booking)
        await self.db_session.commit()
        await self.db_session.refresh(new_booking)
        
        return new_booking
    
    async def get_user_bookings(self, user_id: int, status: str = None, future_only: bool = True):
        """Получить записи пользователя"""
        stmt = select(Booking).join(Client).join(Service).where(Booking.user_id == user_id)
        
        if status:
            stmt = stmt.where(Booking.status == status)
        
        if future_only:
            stmt = stmt.where(Booking.booking_time >= datetime.now())
        
        stmt = stmt.order_by(Booking.booking_time)
        
        result = await self.db_session.execute(stmt)
        return result.scalars().all()
    
    async def update_booking_status(self, booking_id: int, status: str):
        """Обновить статус записи"""
        stmt = select(Booking).where(Booking.id == booking_id)
        result = await self.db_session.execute(stmt)
        booking = result.scalar_one_or_none()
        
        if booking:
            booking.status = status
            await self.db_session.commit()
            return True
        
        return False
