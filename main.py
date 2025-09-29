"""
Основной файл запуска Telegram бота "Тень"
"""
import asyncio
import logging
import sys
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from app.config import settings
from app.database.database import init_db, close_db
from app.handlers import start, daily, progress, settings as settings_handler

# Настройка логирования
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('logs/bot.log') if not settings.DEBUG else logging.NullHandler()
    ]
)

logger = logging.getLogger(__name__)

async def setup_bot_commands(bot: Bot):
    """Настройка команд бота"""
    from app.utils.constants import COMMANDS
    from aiogram.types import BotCommand

    commands = [BotCommand(command=cmd["command"], description=cmd["description"]) for cmd in COMMANDS]
    await bot.set_my_commands(commands)
    logger.info("Bot commands set successfully")

async def main():
    """Основная функция запуска бота"""
    logger.info("Starting Shadow Bot...")

    # Инициализация бота
    bot = Bot(
        token=settings.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )

    # Инициализация диспетчера с хранилищем состояний
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)

    # Регистрация роутеров
    dp.include_router(start.router)
    dp.include_router(daily.router)
    dp.include_router(progress.router)
    dp.include_router(settings_handler.router)

    try:
        # Инициализация базы данных
        await init_db()
        logger.info("Database initialized")

        # Настройка команд бота
        await setup_bot_commands(bot)

        # Уведомление о запуске (если есть админы)
        if settings.ADMIN_IDS:
            for admin_id in settings.ADMIN_IDS:
                try:
                    await bot.send_message(
                        admin_id,
                        "🤖 <b>Shadow Bot запущен!</b>\n\n"
                        f"🔧 Режим: {'Production' if settings.is_production else 'Development'}\n"
                        f"💾 База данных: подключена\n"
                        f"⏰ Время запуска: {asyncio.get_event_loop().time()}"
                    )
                except Exception as e:
                    logger.warning(f"Could not notify admin {admin_id}: {e}")

        logger.info("Starting polling...")
        # Запуск polling
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())

    except Exception as e:
        logger.error(f"Error starting bot: {e}")
        raise
    finally:
        # Закрытие соединений
        await close_db()
        await bot.session.close()
        logger.info("Bot stopped")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.critical(f"Critical error: {e}")
        sys.exit(1)