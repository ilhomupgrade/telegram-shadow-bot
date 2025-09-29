"""
Настройка подключения к базе данных
"""
import logging
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import declarative_base
from app.config import settings

logger = logging.getLogger(__name__)

# Создаем базовый класс для моделей
Base = declarative_base()

# Создаем асинхронный движок базы данных
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,  # Логируем SQL запросы в режиме отладки
    future=True
)

# Создаем фабрику сессий
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)

async def init_db():
    """Инициализация базы данных"""
    try:
        async with engine.begin() as conn:
            # Создаем все таблицы
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Database initialized successfully")

        # Загружаем упражнения
        await load_initial_exercises()
    except Exception as e:
        logger.error(f"Error initializing database: {e}")
        raise

async def load_initial_exercises():
    """Загрузить начальные упражнения"""
    try:
        from app.services.exercise_service import ExerciseService
        exercise_service = ExerciseService()

        # Сначала пытаемся загрузить из JSON файла
        try:
            count = await exercise_service.load_exercises_from_json()
            logger.info(f"Loaded {count} exercises from JSON file")
        except (FileNotFoundError, Exception) as e:
            logger.warning(f"Could not load from JSON file: {e}")
            # Если не получилось, создаем образцы
            count = await exercise_service.create_sample_exercises()
            logger.info(f"Created {count} sample exercises")

    except Exception as e:
        logger.error(f"Error loading initial exercises: {e}")
        # Не падаем, если упражнения не загрузились

async def get_session() -> AsyncSession:
    """Получить сессию базы данных"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

async def close_db():
    """Закрыть соединение с базой данных"""
    await engine.dispose()
    logger.info("Database connection closed")