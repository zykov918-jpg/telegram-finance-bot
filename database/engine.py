from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base
from config import config

# Инициализация движка будет в функции, чтобы избежать циклических импортов
def create_engine():
    return create_async_engine(
        config.DATABASE_URL,
        echo=True,  # Логировать SQL запросы (отключить в продакшене)
        future=True
    )

# Создаем движок
engine = create_engine()

# Создаем фабрику сессий
AsyncSessionLocal = async_sessionmaker(
    engine,
    expire_on_commit=False,
    class_=AsyncSession
)

# Функция для получения сессии БД
async def get_db_session() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
