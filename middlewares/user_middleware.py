from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, User
from sqlalchemy.ext.asyncio import AsyncSession
from database.engine import get_db_session
from database.models import User as DBUser
from sqlalchemy import select
from typing import Callable, Dict, Any, Awaitable


class UserMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        telegram_user: User = data.get("event_from_user")
        
        if not telegram_user:
            return await handler(event, data)
        
        # Получаем сессию БД
        session_generator = get_db_session()
        session = await session_generator.__anext__()
        
        try:
            # Ищем пользователя в БД
            stmt = select(DBUser).where(DBUser.telegram_id == telegram_user.id)
            result = await session.execute(stmt)
            db_user = result.scalar_one_or_none()
            
            # Если пользователя нет - создаем
            if not db_user:
                db_user = DBUser(
                    telegram_id=telegram_user.id,
                    username=telegram_user.username,
                    first_name=telegram_user.first_name,
                    last_name=telegram_user.last_name
                )
                session.add(db_user)
                await session.commit()
                await session.refresh(db_user)
            
            # Добавляем пользователя в data для handlers
            data["db_user"] = db_user
            data["db_session"] = session
            
            return await handler(event, data)
            
        except Exception as e:
            await session.close()
            raise e
