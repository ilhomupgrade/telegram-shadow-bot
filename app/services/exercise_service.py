"""
Сервис для работы с упражнениями
"""
import json
import logging
from typing import Optional, List
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.database import AsyncSessionLocal
from app.database.models import Exercise
from app.config import settings

logger = logging.getLogger(__name__)

class ExerciseService:
    """Сервис для управления упражнениями"""

    async def get_exercise_by_day(self, day_number: int) -> Optional[Exercise]:
        """Получить упражнение по номеру дня"""
        async with AsyncSessionLocal() as session:
            stmt = select(Exercise).where(Exercise.day_number == day_number)
            result = await session.execute(stmt)
            return result.scalar_one_or_none()

    async def get_exercise_by_id(self, exercise_id: int) -> Optional[Exercise]:
        """Получить упражнение по ID"""
        async with AsyncSessionLocal() as session:
            return await session.get(Exercise, exercise_id)

    async def get_exercises_by_category(self, category: str) -> List[Exercise]:
        """Получить упражнения по категории"""
        async with AsyncSessionLocal() as session:
            stmt = select(Exercise).where(Exercise.category == category).order_by(Exercise.day_number)
            result = await session.execute(stmt)
            return result.scalars().all()

    async def get_exercises_by_week(self, week_number: int) -> List[Exercise]:
        """Получить упражнения определенной недели"""
        async with AsyncSessionLocal() as session:
            stmt = select(Exercise).where(Exercise.week_number == week_number).order_by(Exercise.day_number)
            result = await session.execute(stmt)
            return result.scalars().all()

    async def get_exercises_by_month(self, month_number: int) -> List[Exercise]:
        """Получить упражнения определенного месяца"""
        async with AsyncSessionLocal() as session:
            stmt = select(Exercise).where(Exercise.month_number == month_number).order_by(Exercise.day_number)
            result = await session.execute(stmt)
            return result.scalars().all()

    async def get_all_exercises(self) -> List[Exercise]:
        """Получить все упражнения"""
        async with AsyncSessionLocal() as session:
            stmt = select(Exercise).order_by(Exercise.day_number)
            result = await session.execute(stmt)
            return result.scalars().all()

    async def load_exercises_from_json(self, json_path: str = None) -> int:
        """Загрузить упражнения из JSON файла"""
        if not json_path:
            json_path = settings.EXERCISES_JSON_PATH

        try:
            with open(json_path, 'r', encoding='utf-8') as file:
                data = json.load(file)

            exercises_data = data.get('exercises', [])
            loaded_count = 0

            async with AsyncSessionLocal() as session:
                for exercise_data in exercises_data:
                    # Проверяем, существует ли уже упражнение
                    stmt = select(Exercise).where(Exercise.day_number == exercise_data['day'])
                    result = await session.execute(stmt)
                    existing_exercise = result.scalar_one_or_none()

                    if existing_exercise:
                        # Обновляем существующее упражнение
                        existing_exercise.title = exercise_data['title']
                        existing_exercise.description = exercise_data['description']
                        existing_exercise.exercise_text = exercise_data['exerciseText']
                        existing_exercise.reflection_prompt = exercise_data['reflectionPrompt']
                        existing_exercise.category = exercise_data['category']
                        existing_exercise.week_number = exercise_data.get('week', (exercise_data['day'] - 1) // 7 + 1)
                        existing_exercise.month_number = exercise_data.get('month', (exercise_data['day'] - 1) // 30 + 1)
                        existing_exercise.jung_quote = exercise_data.get('jungQuote')
                    else:
                        # Создаем новое упражнение
                        exercise = Exercise(
                            day_number=exercise_data['day'],
                            title=exercise_data['title'],
                            description=exercise_data['description'],
                            exercise_text=exercise_data['exerciseText'],
                            reflection_prompt=exercise_data['reflectionPrompt'],
                            category=exercise_data['category'],
                            week_number=exercise_data.get('week', (exercise_data['day'] - 1) // 7 + 1),
                            month_number=exercise_data.get('month', (exercise_data['day'] - 1) // 30 + 1),
                            jung_quote=exercise_data.get('jungQuote')
                        )
                        session.add(exercise)

                    loaded_count += 1

                await session.commit()

            logger.info(f"Loaded {loaded_count} exercises from {json_path}")
            return loaded_count

        except FileNotFoundError:
            logger.error(f"Exercises file not found: {json_path}")
            raise
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in exercises file: {e}")
            raise
        except Exception as e:
            logger.error(f"Error loading exercises: {e}")
            raise

    async def create_sample_exercises(self) -> int:
        """Создать образцы упражнений для тестирования"""
        sample_exercises = [
            {
                "day": 1,
                "title": "Распознание триггеров",
                "description": "Что вызывает у вас сильные эмоциональные реакции?",
                "category": "awareness",
                "exerciseText": "Вспомните последнюю ситуацию, когда вы отреагировали слишком эмоционально. Что именно вас задело? Какая часть вашей личности была затронута? Проанализируйте: был ли это страх быть отвергнутым, непонятым, или что-то другое?",
                "reflectionPrompt": "Опишите ситуацию и ваши чувства. Что это говорит о ваших скрытых страхах или потребностях? Какие паттерны поведения вы заметили?",
                "jungQuote": "Всё, что нас раздражает в других, может привести нас к пониманию себя"
            },
            {
                "day": 2,
                "title": "Зависть как учитель",
                "description": "Исследуйте свою зависть к качествам других людей",
                "category": "awareness",
                "exerciseText": "Подумайте о человеке, которому вы завидуете. Что именно в нем вызывает зависть? Это качество, успех, образ жизни? Возможно, это качество, которое вы подавляете в себе или мечтаете развить?",
                "reflectionPrompt": "Как вы можете развить это качество в себе вместо того, чтобы завидовать? Что мешает вам проявлять эту сторону себя?",
                "jungQuote": "Наша тень содержит в себе 90% чистого золота"
            },
            {
                "day": 3,
                "title": "Внутренний критик",
                "description": "Познакомьтесь со своим внутренним голосом осуждения",
                "category": "awareness",
                "exerciseText": "Прислушайтесь к своему внутреннему диалогу в течение дня. Какие фразы повторяются? Откуда этот голос? Чей это может быть голос - родителей, учителей, общества?",
                "reflectionPrompt": "Чей голос вы слышите? Как этот голос влияет на ваши решения? Что бы вы сказали этому критику?",
                "jungQuote": "Депрессия — это застывшая ярость"
            }
        ]

        loaded_count = 0
        async with AsyncSessionLocal() as session:
            for exercise_data in sample_exercises:
                # Проверяем, существует ли уже упражнение
                stmt = select(Exercise).where(Exercise.day_number == exercise_data['day'])
                result = await session.execute(stmt)
                existing_exercise = result.scalar_one_or_none()

                if not existing_exercise:
                    exercise = Exercise(
                        day_number=exercise_data['day'],
                        title=exercise_data['title'],
                        description=exercise_data['description'],
                        exercise_text=exercise_data['exerciseText'],
                        reflection_prompt=exercise_data['reflectionPrompt'],
                        category=exercise_data['category'],
                        week_number=(exercise_data['day'] - 1) // 7 + 1,
                        month_number=(exercise_data['day'] - 1) // 30 + 1,
                        jung_quote=exercise_data.get('jungQuote')
                    )
                    session.add(exercise)
                    loaded_count += 1

            await session.commit()

        logger.info(f"Created {loaded_count} sample exercises")
        return loaded_count

    async def get_exercise_statistics(self) -> dict:
        """Получить статистику упражнений"""
        async with AsyncSessionLocal() as session:
            # Общее количество упражнений
            total_stmt = select(Exercise)
            total_result = await session.execute(total_stmt)
            total_exercises = len(total_result.scalars().all())

            # Статистика по категориям
            categories_stats = {}
            for category in ['awareness', 'acceptance', 'transformation']:
                category_stmt = select(Exercise).where(Exercise.category == category)
                category_result = await session.execute(category_stmt)
                categories_stats[category] = len(category_result.scalars().all())

            return {
                "total_exercises": total_exercises,
                "categories": categories_stats,
                "expected_total": 90
            }

    async def search_exercises(self, query: str) -> List[Exercise]:
        """Поиск упражнений по тексту"""
        async with AsyncSessionLocal() as session:
            search_pattern = f"%{query.lower()}%"
            stmt = select(Exercise).where(
                Exercise.title.ilike(search_pattern) |
                Exercise.description.ilike(search_pattern) |
                Exercise.exercise_text.ilike(search_pattern)
            ).order_by(Exercise.day_number)

            result = await session.execute(stmt)
            return result.scalars().all()