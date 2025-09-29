#!/usr/bin/env python3
"""
Тест подключения к Telegram API
"""
import asyncio
import sys
from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

BOT_TOKEN = "8007047531:AAHN_SBRuFSwACPTHjvMuIoJEy0I_X1zkXk"

async def test_connection():
    """Тест подключения"""
    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))

    try:
        # Проверяем подключение
        me = await bot.get_me()
        print(f"✅ Бот подключен: @{me.username}")
        print(f"   Имя: {me.first_name}")
        print(f"   ID: {me.id}")

        # Проверяем команды
        commands = await bot.get_my_commands()
        print(f"✅ Команд установлено: {len(commands)}")
        for cmd in commands:
            print(f"   /{cmd.command} - {cmd.description}")

        return True

    except Exception as e:
        print(f"❌ Ошибка подключения: {e}")
        return False
    finally:
        await bot.session.close()

if __name__ == "__main__":
    success = asyncio.run(test_connection())
    sys.exit(0 if success else 1)