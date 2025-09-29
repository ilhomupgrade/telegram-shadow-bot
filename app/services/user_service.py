"""
Сервис для работы с пользователями
"""
import logging
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.database import AsyncSessionLocal
from app.database.models import User, Progress

logger = logging.getLogger(__name__)

class UserService:
    """Сервис для управления пользователями"""

    async def get_or_create_user(self, telegram_user) -> User:
        """Получить или создать пользователя"""
        async with AsyncSessionLocal() as session:
            # Пытаемся найти существующего пользователя
            stmt = select(User).where(User.telegram_id == telegram_user.id)
            result = await session.execute(stmt)
            user = result.scalar_one_or_none()

            if not user:
                # Создаем нового пользователя
                user = User(
                    telegram_id=telegram_user.id,
                    username=telegram_user.username,
                    first_name=telegram_user.first_name,
                    language_code=telegram_user.language_code or "ru",
                    created_at=datetime.utcnow(),
                    last_active=datetime.utcnow()
                )
                session.add(user)
                await session.commit()
                await session.refresh(user)
                logger.info(f"Created new user: {user.telegram_id}")
            else:
                # Обновляем время последней активности
                user.last_active = datetime.utcnow()
                if telegram_user.username:
                    user.username = telegram_user.username
                if telegram_user.first_name:
                    user.first_name = telegram_user.first_name
                await session.commit()

            return user

    async def get_user_by_telegram_id(self, telegram_id: int) -> Optional[User]:
        """Получить пользователя по Telegram ID"""
        async with AsyncSessionLocal() as session:
            stmt = select(User).where(User.telegram_id == telegram_id)
            result = await session.execute(stmt)
            return result.scalar_one_or_none()

    async def get_user_by_id(self, user_id: int) -> Optional[User]:
        """Получить пользователя по ID"""
        async with AsyncSessionLocal() as session:
            stmt = select(User).where(User.id == user_id)
            result = await session.execute(stmt)
            return result.scalar_one_or_none()

    async def complete_onboarding(
        self,
        telegram_id: int,
        timezone: str,
        reminder_time: Optional[str],
        reminder_enabled: bool
    ) -> User:
        """Завершить онбординг пользователя"""
        async with AsyncSessionLocal() as session:
            stmt = select(User).where(User.telegram_id == telegram_id)
            result = await session.execute(stmt)
            user = result.scalar_one_or_none()

            if user:
                user.timezone = timezone
                user.reminder_time = reminder_time
                user.reminder_enabled = reminder_enabled
                user.program_started_at = datetime.utcnow()
                user.current_day = 1

                await session.commit()
                await session.refresh(user)
                logger.info(f"User {user.telegram_id} completed onboarding")

            return user

    async def advance_user_day(self, user_id: int) -> User:
        """Перейти к следующему дню программы"""
        async with AsyncSessionLocal() as session:
            stmt = select(User).where(User.id == user_id)
            result = await session.execute(stmt)
            user = result.scalar_one_or_none()

            if user and user.current_day < 90:
                user.current_day += 1

                # Если достигли 90 дня, помечаем программу как завершенную
                if user.current_day == 90:
                    user.program_completed_at = datetime.utcnow()

                await session.commit()
                await session.refresh(user)
                logger.info(f"User {user.telegram_id} advanced to day {user.current_day}")

            return user

    async def get_user_progress_stats(self, user_id: int) -> dict:
        """Получить статистику прогресса пользователя"""
        async with AsyncSessionLocal() as session:
            user = await session.get(User, user_id)
            if not user:
                return {}

            # Подсчитываем завершенные упражнения
            completed_stmt = select(func.count(Progress.id)).where(
                Progress.user_id == user_id,
                Progress.is_skipped == False
            )
            completed_result = await session.execute(completed_stmt)
            completed_exercises = completed_result.scalar() or 0

            # Подсчитываем общее количество попыток
            total_stmt = select(func.count(Progress.id)).where(
                Progress.user_id == user_id
            )
            total_result = await session.execute(total_stmt)
            total_attempts = total_result.scalar() or 0

            # Подсчитываем среднее настроение
            mood_stmt = select(
                func.avg(Progress.mood_before),
                func.avg(Progress.mood_after)
            ).where(
                Progress.user_id == user_id,
                Progress.mood_before.isnot(None),
                Progress.mood_after.isnot(None)
            )
            mood_result = await session.execute(mood_stmt)
            mood_data = mood_result.first()

            avg_mood_before = round(mood_data[0], 1) if mood_data[0] else 0
            avg_mood_after = round(mood_data[1], 1) if mood_data[1] else 0

            # Подсчитываем текущую серию
            streak = await self._calculate_streak(user_id, session)

            # Дни в программе
            days_in_program = 0
            if user.program_started_at:
                days_in_program = (datetime.utcnow() - user.program_started_at).days + 1

            return {
                "current_day": user.current_day,
                "completed_exercises": completed_exercises,
                "total_attempts": total_attempts,
                "total_days": 90,
                "completion_percentage": round((completed_exercises / 90) * 100, 1),
                "streak": streak,
                "days_in_program": days_in_program,
                "avg_mood_before": avg_mood_before,
                "avg_mood_after": avg_mood_after,
                "mood_improvement": round(avg_mood_after - avg_mood_before, 1),
                "started_at": user.program_started_at,
                "completed_at": user.program_completed_at,
                "timezone": user.timezone,
                "reminder_time": user.reminder_time,
                "reminder_enabled": user.reminder_enabled
            }

    async def _calculate_streak(self, user_id: int, session: AsyncSession) -> int:
        """Подсчитать текущую серию выполненных дней"""
        # Получаем последние записи прогресса, упорядоченные по дате
        stmt = select(Progress).where(
            Progress.user_id == user_id
        ).order_by(Progress.completed_at.desc()).limit(90)

        result = await session.execute(stmt)
        progress_records = result.scalars().all()

        if not progress_records:
            return 0

        # Подсчитываем серию с последнего дня
        streak = 0
        current_date = datetime.utcnow().date()

        for progress in progress_records:
            progress_date = progress.completed_at.date()

            # Проверяем, что запись относится к ожидаемому дню
            expected_date = current_date - timedelta(days=streak)

            if progress_date == expected_date and not progress.is_skipped:
                streak += 1
            else:
                break

        return streak

    async def update_user_settings(
        self,
        user_id: int,
        timezone: Optional[str] = None,
        reminder_time: Optional[str] = None,
        reminder_enabled: Optional[bool] = None
    ) -> User:
        """Обновить настройки пользователя"""
        async with AsyncSessionLocal() as session:
            user = await session.get(User, user_id)

            if user:
                if timezone is not None:
                    user.timezone = timezone
                if reminder_time is not None:
                    user.reminder_time = reminder_time
                if reminder_enabled is not None:
                    user.reminder_enabled = reminder_enabled

                await session.commit()
                await session.refresh(user)
                logger.info(f"Updated settings for user {user.telegram_id}")

            return user

    async def get_users_for_reminders(self, target_time: str) -> list[User]:
        """Получить пользователей для отправки напоминаний в определенное время"""
        async with AsyncSessionLocal() as session:
            stmt = select(User).where(
                User.reminder_enabled == True,
                User.reminder_time == target_time,
                User.program_started_at.isnot(None),
                User.program_completed_at.is_(None),  # Программа не завершена
                User.is_active == True
            )

            result = await session.execute(stmt)
            return result.scalars().all()

    async def deactivate_user(self, user_id: int):
        """Деактивировать пользователя"""
        async with AsyncSessionLocal() as session:
            user = await session.get(User, user_id)
            if user:
                user.is_active = False
                await session.commit()
                logger.info(f"Deactivated user {user.telegram_id}")

    async def get_user_statistics(self) -> dict:
        """Получить общую статистику пользователей"""
        async with AsyncSessionLocal() as session:
            # Общее количество пользователей
            total_users_stmt = select(func.count(User.id))
            total_users_result = await session.execute(total_users_stmt)
            total_users = total_users_result.scalar() or 0

            # Активные пользователи
            active_users_stmt = select(func.count(User.id)).where(User.is_active == True)
            active_users_result = await session.execute(active_users_stmt)
            active_users = active_users_result.scalar() or 0

            # Пользователи, начавшие программу
            started_program_stmt = select(func.count(User.id)).where(
                User.program_started_at.isnot(None)
            )
            started_program_result = await session.execute(started_program_stmt)
            started_program = started_program_result.scalar() or 0

            # Пользователи, завершившие программу
            completed_program_stmt = select(func.count(User.id)).where(
                User.program_completed_at.isnot(None)
            )
            completed_program_result = await session.execute(completed_program_stmt)
            completed_program = completed_program_result.scalar() or 0

            return {
                "total_users": total_users,
                "active_users": active_users,
                "started_program": started_program,
                "completed_program": completed_program,
                "completion_rate": round((completed_program / started_program * 100), 1) if started_program > 0 else 0
            }