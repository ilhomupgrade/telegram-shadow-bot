#!/usr/bin/env python3
"""
Простой тест бота для проверки базовой функциональности
"""
import asyncio
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = "8007047531:AAHN_SBRuFSwACPTHjvMuIoJEy0I_X1zkXk"

# Создаем бота и диспетчер
bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

@dp.message(Command("start"))
async def start_command(message: types.Message):
    """Обработчик команды /start"""
    logger.info(f"Получена команда /start от пользователя {message.from_user.id}")
    await message.answer(
        "🌙 <b>Привет! Тестовый бот работает!</b>\n\n"
        "Это простая проверка функциональности."
    )

@dp.message(Command("test"))
async def test_command(message: types.Message):
    """Обработчик команды /test"""
    logger.info(f"Получена команда /test от пользователя {message.from_user.id}")
    await message.answer("✅ Тест прошел успешно!")

@dp.message()
async def echo_handler(message: types.Message):
    """Обработчик всех остальных сообщений"""
    logger.info(f"Получено сообщение: {message.text} от пользователя {message.from_user.id}")
    await message.answer(f"Вы написали: {message.text}")

async def main():
    """Основная функция"""
    logger.info("Запуск тестового бота...")

    try:
        # Получаем информацию о боте
        me = await bot.get_me()
        logger.info(f"Бот запущен: @{me.username} ({me.first_name})")

        # Запускаем polling
        await dp.start_polling(bot)
    except Exception as e:
        logger.error(f"Ошибка: {e}")
    finally:
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())