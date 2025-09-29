"""
Обработчики для просмотра прогресса
"""
import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext

from app.keyboards.inline import get_progress_keyboard, get_start_keyboard
from app.services.user_service import UserService
from app.services.progress_service import ProgressService
from app.utils.constants import EMOJI

router = Router()
logger = logging.getLogger(__name__)

@router.message(Command("progress"))
async def progress_command(message: Message, state: FSMContext):
    """Команда /progress для показа прогресса"""
    await show_progress(message, state)

@router.callback_query(F.data == "view_progress")
async def progress_callback(callback: CallbackQuery, state: FSMContext):
    """Callback для показа прогресса"""
    await show_progress(callback, state)
    await callback.answer()

async def show_progress(update, state: FSMContext):
    """Показать основную статистику прогресса"""
    # Определяем тип update
    if hasattr(update, 'from_user'):
        user_id = update.from_user.id
        if hasattr(update, 'message'):
            # CallbackQuery
            message = update.message
            is_callback = True
        else:
            # Message
            message = update
            is_callback = False
    else:
        return

    user_service = UserService()
    user = await user_service.get_user_by_telegram_id(user_id)

    if not user or not user.program_started_at:
        text = f"{EMOJI['warning']} Сначала пройдите регистрацию через /start"
        if is_callback:
            await message.edit_text(text)
        else:
            await message.answer(text)
        return

    # Получаем статистику
    stats = await user_service.get_user_progress_stats(user.id)

    # Определяем текущую фазу программы
    current_phase = get_current_phase(stats["current_day"])

    # Формируем сообщение
    progress_text = (
        f"{EMOJI['progress']} <b>Ваш прогресс в программе \"Тень\"</b>\n\n"
        f"{EMOJI['calendar']} <b>День {stats['current_day']} из 90</b>\n"
        f"{EMOJI['target']} Прогресс: {stats['completion_percentage']}%\n\n"
        f"{EMOJI['fire']} <b>Статистика выполнения:</b>\n"
        f"• Упражнений завершено: {stats['completed_exercises']}\n"
        f"• Всего попыток: {stats['total_attempts']}\n"
        f"• Текущая серия: {stats['streak']} дней\n"
        f"• Дней в программе: {stats['days_in_program']}\n\n"
        f"{EMOJI['heart']} <b>Динамика настроения:</b>\n"
        f"• Среднее до упражнений: {stats['avg_mood_before']}/10\n"
        f"• Среднее после: {stats['avg_mood_after']}/10\n"
        f"• Общее улучшение: {'+' if stats['mood_improvement'] > 0 else ''}{stats['mood_improvement']}\n\n"
        f"{current_phase}\n"
        f"<i>\"Встреча с самим собой - это встреча со своей тенью.\"</i>\n"
        f"— К.Г. Юнг"
    )

    keyboard = get_progress_keyboard()
    if is_callback:
        await message.edit_text(progress_text, reply_markup=keyboard)
    else:
        await message.answer(progress_text, reply_markup=keyboard)

@router.callback_query(F.data == "progress_daily")
async def progress_daily(callback: CallbackQuery, state: FSMContext):
    """Показать ежедневный прогресс"""
    user_service = UserService()
    progress_service = ProgressService()

    user = await user_service.get_user_by_telegram_id(callback.from_user.id)
    if not user:
        await callback.answer("Пользователь не найден")
        return

    # Получаем последние 10 записей прогресса
    recent_progress = await progress_service.get_progress_with_exercise(user.id, limit=10)

    if not recent_progress:
        text = f"{EMOJI['info']} Упражнения еще не выполнялись"
    else:
        text = f"{EMOJI['calendar']} <b>Последние выполненные упражнения:</b>\n\n"

        for progress, exercise in recent_progress:
            status_emoji = EMOJI['check'] if not progress.is_skipped else EMOJI['cross']
            mood_change = ""

            if progress.mood_before and progress.mood_after:
                change = progress.mood_after - progress.mood_before
                mood_change = f" ({'+' if change > 0 else ''}{change})"

            date_str = progress.completed_at.strftime("%d.%m")

            text += (
                f"{status_emoji} <b>День {exercise.day_number}</b> ({date_str})\n"
                f"    {exercise.title}{mood_change}\n\n"
            )

    text += f"\n{EMOJI['home']} Главное меню"

    await callback.message.edit_text(text, reply_markup=get_start_keyboard())
    await callback.answer()

@router.callback_query(F.data == "progress_mood")
async def progress_mood(callback: CallbackQuery, state: FSMContext):
    """Показать статистику настроения"""
    user_service = UserService()
    progress_service = ProgressService()

    user = await user_service.get_user_by_telegram_id(callback.from_user.id)
    if not user:
        await callback.answer("Пользователь не найден")
        return

    # Получаем статистику настроения за последние 30 дней
    mood_stats = await progress_service.get_mood_statistics(user.id, days=30)

    if mood_stats["total_sessions"] == 0:
        text = f"{EMOJI['info']} Данных о настроении пока нет"
    else:
        text = (
            f"{EMOJI['heart']} <b>Анализ настроения (30 дней)</b>\n\n"
            f"📊 <b>Общая статистика:</b>\n"
            f"• Сессий проанализировано: {mood_stats['total_sessions']}\n"
            f"• Среднее настроение до: {mood_stats['avg_mood_before']}/10\n"
            f"• Среднее настроение после: {mood_stats['avg_mood_after']}/10\n"
            f"• Общее улучшение: {'+' if mood_stats['mood_improvement'] > 0 else ''}{mood_stats['mood_improvement']}\n\n"
        )

        # Добавляем последние изменения настроения
        if mood_stats["mood_data"]:
            text += f"📈 <b>Последние изменения:</b>\n"
            for data in mood_stats["mood_data"][-5:]:  # Последние 5 записей
                improvement = data["improvement"]
                emoji = "📈" if improvement > 0 else "📉" if improvement < 0 else "➡️"
                text += f"{emoji} {data['date']}: {data['mood_before']} → {data['mood_after']}\n"

    await callback.message.edit_text(text, reply_markup=get_start_keyboard())
    await callback.answer()

@router.callback_query(F.data == "progress_achievements")
async def progress_achievements(callback: CallbackQuery, state: FSMContext):
    """Показать достижения"""
    user_service = UserService()
    user = await user_service.get_user_by_telegram_id(callback.from_user.id)

    if not user:
        await callback.answer("Пользователь не найден")
        return

    stats = await user_service.get_user_progress_stats(user.id)

    # Простая система достижений для MVP
    achievements = []

    if stats["completed_exercises"] >= 1:
        achievements.append(f"{EMOJI['growth']} Первый шаг")

    if stats["streak"] >= 3:
        achievements.append(f"{EMOJI['fire']} Серия 3 дня")

    if stats["streak"] >= 7:
        achievements.append(f"💪 Неделя силы")

    if stats["completed_exercises"] >= 30:
        achievements.append(f"{EMOJI['trophy']} Месяц осознания")

    if stats["mood_improvement"] >= 2.0:
        achievements.append(f"😊 Мастер настроения")

    if stats["completed_exercises"] >= 90:
        achievements.append(f"👑 Мастер Тени")

    if achievements:
        text = (
            f"{EMOJI['trophy']} <b>Ваши достижения:</b>\n\n" +
            "\n".join(f"🏆 {achievement}" for achievement in achievements)
        )
    else:
        text = f"{EMOJI['info']} Продолжайте выполнять упражнения, чтобы получить первые достижения!"

    await callback.message.edit_text(text, reply_markup=get_start_keyboard())
    await callback.answer()

@router.callback_query(F.data == "progress_stats")
async def progress_stats(callback: CallbackQuery, state: FSMContext):
    """Показать детальную статистику"""
    user_service = UserService()
    progress_service = ProgressService()

    user = await user_service.get_user_by_telegram_id(callback.from_user.id)
    if not user:
        await callback.answer("Пользователь не найден")
        return

    # Получаем различную статистику
    streak_stats = await progress_service.get_streak_statistics(user.id)
    category_stats = await progress_service.get_category_progress(user.id)
    word_stats = await progress_service.get_reflection_word_count(user.id)

    text = (
        f"{EMOJI['fire']} <b>Детальная статистика</b>\n\n"
        f"📊 <b>Выполнение упражнений:</b>\n"
        f"• Текущая серия: {streak_stats['current_streak']} дней\n"
        f"• Лучшая серия: {streak_stats['longest_streak']} дней\n"
        f"• Завершено: {streak_stats['total_completed']}\n"
        f"• Пропущено: {streak_stats['total_skipped']}\n\n"
        f"🎯 <b>По категориям:</b>\n"
        f"• Осознание: {category_stats.get('awareness', 0)}\n"
        f"• Принятие: {category_stats.get('acceptance', 0)}\n"
        f"• Трансформация: {category_stats.get('transformation', 0)}\n\n"
        f"✍️ <b>Размышления:</b>\n"
        f"• Всего записей: {word_stats['total_reflections']}\n"
        f"• Всего слов: {word_stats['total_words']}\n"
        f"• Среднее слов: {word_stats['avg_words_per_reflection']}\n"
    )

    await callback.message.edit_text(text, reply_markup=get_start_keyboard())
    await callback.answer()

@router.callback_query(F.data == "view_journal")
async def view_journal(callback: CallbackQuery, state: FSMContext):
    """Показать журнал размышлений"""
    progress_service = ProgressService()
    user_service = UserService()

    user = await user_service.get_user_by_telegram_id(callback.from_user.id)
    if not user:
        await callback.answer("Пользователь не найден")
        return

    # Получаем последние 5 записей с размышлениями
    progress_with_exercises = await progress_service.get_progress_with_exercise(user.id, limit=5)

    if not progress_with_exercises:
        text = f"{EMOJI['info']} Записей в журнале пока нет"
    else:
        text = f"{EMOJI['book']} <b>Ваш журнал размышлений</b>\n\n"

        for progress, exercise in progress_with_exercises:
            if not progress.is_skipped and progress.reflection_text:
                date_str = progress.completed_at.strftime("%d.%m.%Y")
                text += (
                    f"📅 <b>{date_str}</b> - День {exercise.day_number}\n"
                    f"<b>{exercise.title}</b>\n\n"
                    f"<i>{progress.reflection_text[:200]}{'...' if len(progress.reflection_text) > 200 else ''}</i>\n\n"
                    f"{'─' * 30}\n\n"
                )

    await callback.message.edit_text(text, reply_markup=get_start_keyboard())
    await callback.answer()

def get_current_phase(day: int) -> str:
    """Получить описание текущей фазы программы"""
    if day <= 30:
        return (
            f"{EMOJI['target']} <b>Фаза 1: ОСОЗНАНИЕ</b>\n"
            f"Исследуем скрытые аспекты личности"
        )
    elif day <= 60:
        return (
            f"{EMOJI['heart']} <b>Фаза 2: ПРИНЯТИЕ</b>\n"
            f"Принимаем отвергнутые части себя"
        )
    else:
        return (
            f"{EMOJI['sparkles']} <b>Фаза 3: ИНТЕГРАЦИЯ</b>\n"
            f"Объединяем все стороны личности"
        )