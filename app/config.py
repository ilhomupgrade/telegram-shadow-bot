"""
Конфигурация бота
"""
import os
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

class Settings:
    # Telegram Bot
    BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")

    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./data/shadow_bot.db")

    # Redis (optional для MVP)
    REDIS_URL: Optional[str] = os.getenv("REDIS_URL")

    # Environment
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # Timezone
    DEFAULT_TIMEZONE: str = os.getenv("DEFAULT_TIMEZONE", "UTC")

    # Admin
    ADMIN_IDS: list[int] = [
        int(id.strip()) for id in os.getenv("ADMIN_IDS", "").split(",")
        if id.strip().isdigit()
    ]

    # Bot settings
    MAX_MESSAGE_LENGTH: int = 4000
    EXERCISES_JSON_PATH: str = "data/exercises.json"

    @property
    def is_production(self) -> bool:
        return not self.DEBUG

settings = Settings()

# Валидация обязательных настроек
if not settings.BOT_TOKEN:
    raise ValueError("BOT_TOKEN is required!")