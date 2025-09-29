"""
Сервис для работы с прогрессом пользователей
"""
import logging
from datetime import datetime, timedelta
from typing import Optional, List
from sqlalchemy import select, func, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.database import AsyncSessionLocal
from app.database.models import Progress, User, Exercise

logger = logging.getLogger(__name__)

class ProgressService:
    """Сервис для управления прогрессом пользователей"""

    async def save_progress(
        self,
        user_id: int,
        exercise_id: int,
        reflection_text: Optional[str] = None,
        mood_before: Optional[int] = None,
        mood_after: Optional[int] = None,
        insights: Optional[str] = None,
        is_skipped: bool = False,
        duration_minutes: Optional[int] = None
    ) -> Progress:
        """Сохранить прогресс выполнения упражнения"""
        async with AsyncSessionLocal() as session:
            progress = Progress(
                user_id=user_id,
                exercise_id=exercise_id,
                reflection_text=reflection_text,
                mood_before=mood_before,
                mood_after=mood_after,
                insights=insights,
                is_skipped=is_skipped,
                duration_minutes=duration_minutes,
                completed_at=datetime.utcnow()
            )

            session.add(progress)
            await session.commit()
            await session.refresh(progress)

            logger.info(f"Saved progress for user {user_id}, exercise {exercise_id}, skipped: {is_skipped}")
            return progress

    async def get_user_progress(self, user_id: int, limit: Optional[int] = None) -> List[Progress]:
        """Получить прогресс пользователя"""
        async with AsyncSessionLocal() as session:
            stmt = select(Progress).where(Progress.user_id == user_id).order_by(desc(Progress.completed_at))

            if limit:
                stmt = stmt.limit(limit)

            result = await session.execute(stmt)
            return result.scalars().all()

    async def get_today_progress(self, user_id: int) -> Optional[Progress]:
        """Получить прогресс пользователя за сегодня"""
        today = datetime.utcnow().date()
        tomorrow = today + timedelta(days=1)

        async with AsyncSessionLocal() as session:
            stmt = select(Progress).where(
                and_(
                    Progress.user_id == user_id,
                    Progress.completed_at >= today,
                    Progress.completed_at < tomorrow
                )
            ).order_by(desc(Progress.completed_at))

            result = await session.execute(stmt)
            return result.scalar_one_or_none()

    async def get_progress_by_exercise(self, user_id: int, exercise_id: int) -> Optional[Progress]:
        """Получить прогресс по конкретному упражнению"""
        async with AsyncSessionLocal() as session:
            stmt = select(Progress).where(
                and_(
                    Progress.user_id == user_id,
                    Progress.exercise_id == exercise_id
                )
            )

            result = await session.execute(stmt)
            return result.scalar_one_or_none()

    async def get_progress_with_exercise(self, user_id: int, limit: Optional[int] = None) -> List[tuple]:
        """Получить прогресс пользователя с информацией об упражнениях"""
        async with AsyncSessionLocal() as session:
            stmt = select(Progress, Exercise).join(Exercise).where(
                Progress.user_id == user_id
            ).order_by(desc(Progress.completed_at))

            if limit:
                stmt = stmt.limit(limit)

            result = await session.execute(stmt)
            return result.all()

    async def get_mood_statistics(self, user_id: int, days: Optional[int] = None) -> dict:
        """Получить статистику настроения пользователя"""
        async with AsyncSessionLocal() as session:
            stmt = select(Progress).where(
                and_(
                    Progress.user_id == user_id,
                    Progress.mood_before.isnot(None),
                    Progress.mood_after.isnot(None)
                )
            ).order_by(desc(Progress.completed_at))

            if days:
                cutoff_date = datetime.utcnow() - timedelta(days=days)
                stmt = stmt.where(Progress.completed_at >= cutoff_date)

            result = await session.execute(stmt)
            progress_records = result.scalars().all()

            if not progress_records:
                return {
                    "avg_mood_before": 0,
                    "avg_mood_after": 0,
                    "mood_improvement": 0,
                    "total_sessions": 0,
                    "mood_data": []
                }

            # Вычисляем статистику
            moods_before = [p.mood_before for p in progress_records]
            moods_after = [p.mood_after for p in progress_records]

            avg_mood_before = sum(moods_before) / len(moods_before)
            avg_mood_after = sum(moods_after) / len(moods_after)

            # Подготавливаем данные для графика
            mood_data = [
                {
                    "date": p.completed_at.date().isoformat(),
                    "mood_before": p.mood_before,
                    "mood_after": p.mood_after,
                    "improvement": p.mood_after - p.mood_before
                }
                for p in reversed(progress_records)  # Хронологический порядок
            ]

            return {
                "avg_mood_before": round(avg_mood_before, 1),
                "avg_mood_after": round(avg_mood_after, 1),
                "mood_improvement": round(avg_mood_after - avg_mood_before, 1),
                "total_sessions": len(progress_records),
                "mood_data": mood_data
            }

    async def get_streak_statistics(self, user_id: int) -> dict:
        """Получить статистику серий выполнения"""
        async with AsyncSessionLocal() as session:
            # Получаем все записи прогресса пользователя
            stmt = select(Progress).where(Progress.user_id == user_id).order_by(desc(Progress.completed_at))
            result = await session.execute(stmt)
            progress_records = result.scalars().all()

            if not progress_records:
                return {
                    "current_streak": 0,
                    "longest_streak": 0,
                    "total_completed": 0,
                    "total_skipped": 0
                }

            # Подсчитываем текущую серию
            current_streak = 0
            current_date = datetime.utcnow().date()

            for progress in progress_records:
                progress_date = progress.completed_at.date()
                expected_date = current_date - timedelta(days=current_streak)

                if progress_date == expected_date and not progress.is_skipped:
                    current_streak += 1
                else:
                    break

            # Подсчитываем самую длинную серию
            longest_streak = 0
            temp_streak = 0
            prev_date = None

            for progress in reversed(progress_records):  # Хронологический порядок
                progress_date = progress.completed_at.date()

                if not progress.is_skipped:
                    if prev_date is None or progress_date == prev_date + timedelta(days=1):
                        temp_streak += 1
                        longest_streak = max(longest_streak, temp_streak)
                    else:
                        temp_streak = 1
                else:
                    temp_streak = 0

                prev_date = progress_date

            # Подсчитываем общую статистику
            total_completed = sum(1 for p in progress_records if not p.is_skipped)
            total_skipped = sum(1 for p in progress_records if p.is_skipped)

            return {
                "current_streak": current_streak,
                "longest_streak": longest_streak,
                "total_completed": total_completed,
                "total_skipped": total_skipped
            }

    async def get_category_progress(self, user_id: int) -> dict:
        """Получить прогресс по категориям упражнений"""
        async with AsyncSessionLocal() as session:
            stmt = select(Progress, Exercise).join(Exercise).where(
                and_(
                    Progress.user_id == user_id,
                    Progress.is_skipped == False
                )
            )

            result = await session.execute(stmt)
            progress_with_exercises = result.all()

            categories = {"awareness": 0, "acceptance": 0, "transformation": 0}

            for progress, exercise in progress_with_exercises:
                if exercise.category in categories:
                    categories[exercise.category] += 1

            return categories

    async def get_reflection_word_count(self, user_id: int) -> dict:
        """Получить статистику количества слов в размышлениях"""
        async with AsyncSessionLocal() as session:
            stmt = select(Progress.reflection_text).where(
                and_(
                    Progress.user_id == user_id,
                    Progress.reflection_text.isnot(None),
                    Progress.is_skipped == False
                )
            )

            result = await session.execute(stmt)
            reflections = result.scalars().all()

            if not reflections:
                return {
                    "total_words": 0,
                    "avg_words_per_reflection": 0,
                    "total_reflections": 0
                }

            word_counts = []
            total_words = 0

            for reflection in reflections:
                word_count = len(reflection.split())
                word_counts.append(word_count)
                total_words += word_count

            return {
                "total_words": total_words,
                "avg_words_per_reflection": round(total_words / len(reflections), 1),
                "total_reflections": len(reflections),
                "min_words": min(word_counts),
                "max_words": max(word_counts)
            }

    async def export_user_data(self, user_id: int) -> dict:
        """Экспортировать все данные пользователя"""
        async with AsyncSessionLocal() as session:
            # Получаем информацию о пользователе
            user = await session.get(User, user_id)
            if not user:
                return {}

            # Получаем весь прогресс с упражнениями
            stmt = select(Progress, Exercise).join(Exercise).where(
                Progress.user_id == user_id
            ).order_by(Progress.completed_at)

            result = await session.execute(stmt)
            progress_with_exercises = result.all()

            # Формируем данные для экспорта
            export_data = {
                "user_info": {
                    "telegram_id": user.telegram_id,
                    "first_name": user.first_name,
                    "program_started_at": user.program_started_at.isoformat() if user.program_started_at else None,
                    "program_completed_at": user.program_completed_at.isoformat() if user.program_completed_at else None,
                    "current_day": user.current_day,
                    "timezone": user.timezone
                },
                "exercises": []
            }

            for progress, exercise in progress_with_exercises:
                exercise_data = {
                    "day": exercise.day_number,
                    "title": exercise.title,
                    "category": exercise.category,
                    "completed_at": progress.completed_at.isoformat(),
                    "reflection": progress.reflection_text,
                    "mood_before": progress.mood_before,
                    "mood_after": progress.mood_after,
                    "insights": progress.insights,
                    "is_skipped": progress.is_skipped,
                    "duration_minutes": progress.duration_minutes
                }
                export_data["exercises"].append(exercise_data)

            return export_data

    async def delete_user_progress(self, user_id: int) -> int:
        """Удалить весь прогресс пользователя"""
        async with AsyncSessionLocal() as session:
            stmt = select(Progress).where(Progress.user_id == user_id)
            result = await session.execute(stmt)
            progress_records = result.scalars().all()

            count = len(progress_records)

            for progress in progress_records:
                await session.delete(progress)

            await session.commit()

            logger.info(f"Deleted {count} progress records for user {user_id}")
            return count