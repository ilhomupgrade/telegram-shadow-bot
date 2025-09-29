"""
Обработчики ежедневных упражнений
"""
import logging
from datetime import datetime
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext

from app.keyboards.inline import (
    get_exercise_keyboard,
    get_mood_keyboard,
    get_start_keyboard,
    get_skip_keyboard,
    get_exercise_completed_keyboard
)
from app.services.user_service import UserService
from app.services.exercise_service import ExerciseService
from app.services.progress_service import ProgressService
from app.states.user_states import ExerciseStates
from app.utils.texts import format_exercise_text, REFLECTION_TEXT, ERROR_MESSAGES
from app.utils.constants import EMOJI, MIN_REFLECTION_LENGTH

router = Router()
logger = logging.getLogger(__name__)

@router.message(Command("today"))
async def today_exercise_command(message: Message, state: FSMContext):
    """Команда /today для показа сегодняшнего упражнения"""
    await show_today_exercise(message, state)

@router.callback_query(F.data == "today_exercise")
async def today_exercise_callback(callback: CallbackQuery, state: FSMContext):
    """Callback для показа сегодняшнего упражнения"""
    await show_today_exercise(callback, state)
    await callback.answer()

async def show_today_exercise(update, state: FSMContext):
    """Показать сегодняшнее упражнение"""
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
    exercise_service = ExerciseService()
    progress_service = ProgressService()

    user = await user_service.get_user_by_telegram_id(user_id)

    if not user or not user.program_started_at:
        text = f"{EMOJI['warning']} Сначала пройдите регистрацию через /start"
        if is_callback:
            await message.edit_text(text)
        else:
            await message.answer(text)
        return

    # Проверяем, не выполнено ли уже упражнение сегодня
    today_progress = await progress_service.get_today_progress(user.id)
    if today_progress and not today_progress.is_skipped:
        text = (
            f"{EMOJI['check']} <b>Упражнение уже выполнено!</b>\n\n"
            f"Вы завершили упражнение дня {user.current_day}.\n"
            f"Увидимся завтра для нового упражнения!"
        )
        keyboard = get_start_keyboard()
        if is_callback:
            await message.edit_text(text, reply_markup=keyboard)
        else:
            await message.answer(text, reply_markup=keyboard)
        return

    # Получаем упражнение
    exercise = await exercise_service.get_exercise_by_day(user.current_day)
    if not exercise:
        text = ERROR_MESSAGES["exercise_not_found"]
        if is_callback:
            await message.edit_text(text)
        else:
            await message.answer(text)
        return

    # Сохраняем данные в состоянии
    await state.update_data(
        exercise_id=exercise.id,
        user_id=user.id,
        start_time=datetime.utcnow().isoformat()
    )

    # Форматируем и отправляем упражнение
    exercise_text = format_exercise_text(exercise, user.current_day, user.first_name)

    keyboard = get_exercise_keyboard()
    if is_callback:
        await message.edit_text(exercise_text, reply_markup=keyboard)
    else:
        await message.answer(exercise_text, reply_markup=keyboard)

    await state.set_state(ExerciseStates.show_exercise)

@router.callback_query(F.data == "start_exercise")
async def start_exercise(callback: CallbackQuery, state: FSMContext):
    """Начать выполнение упражнения"""
    await callback.message.edit_text(
        f"{EMOJI['heart']} <b>Оценка настроения</b>\n\n"
        f"Перед началом упражнения оцените ваше текущее настроение от 1 до 10:",
        reply_markup=get_mood_keyboard("before")
    )
    await state.set_state(ExerciseStates.mood_before)
    await callback.answer()

@router.callback_query(F.data.startswith("mood_before_"))
async def mood_before_selected(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора настроения ДО упражнения"""
    mood = int(callback.data.split("_")[-1])
    await state.update_data(mood_before=mood)

    state_data = await state.get_data()
    exercise_service = ExerciseService()
    exercise = await exercise_service.get_exercise_by_id(state_data["exercise_id"])

    if not exercise:
        await callback.message.edit_text(ERROR_MESSAGES["exercise_not_found"])
        await callback.answer()
        return

    # Показываем задание для размышления
    reflection_text = REFLECTION_TEXT.format(reflection_prompt=exercise.reflection_prompt)

    await callback.message.edit_text(
        reflection_text,
        reply_markup=get_skip_keyboard()
    )
    await state.set_state(ExerciseStates.reflection)
    await callback.answer()

@router.message(ExerciseStates.reflection)
async def save_reflection(message: Message, state: FSMContext):
    """Сохранение размышлений пользователя"""
    reflection_text = message.text.strip()

    # Валидация длины
    if len(reflection_text) < MIN_REFLECTION_LENGTH:
        await message.answer(
            ERROR_MESSAGES["reflection_too_short"],
            reply_markup=get_skip_keyboard()
        )
        return

    await state.update_data(reflection_text=reflection_text)

    await message.answer(
        f"{EMOJI['sparkles']} <b>Спасибо за ваши размышления!</b>\n\n"
        f"Теперь оцените ваше настроение после упражнения от 1 до 10:",
        reply_markup=get_mood_keyboard("after")
    )
    await state.set_state(ExerciseStates.mood_after)

@router.callback_query(F.data.startswith("mood_after_"))
async def complete_exercise(callback: CallbackQuery, state: FSMContext):
    """Завершение упражнения"""
    mood_after = int(callback.data.split("_")[-1])
    state_data = await state.get_data()

    # Вычисляем продолжительность
    start_time = datetime.fromisoformat(state_data.get("start_time"))
    duration_minutes = int((datetime.utcnow() - start_time).total_seconds() / 60)

    # Сохраняем прогресс
    progress_service = ProgressService()
    progress = await progress_service.save_progress(
        user_id=state_data["user_id"],
        exercise_id=state_data["exercise_id"],
        reflection_text=state_data.get("reflection_text"),
        mood_before=state_data["mood_before"],
        mood_after=mood_after,
        duration_minutes=duration_minutes
    )

    # Обновляем день пользователя
    user_service = UserService()
    user = await user_service.advance_user_day(state_data["user_id"])

    # Рассчитываем изменение настроения
    mood_change = mood_after - state_data["mood_before"]
    mood_change_text = (
        f"+{mood_change}" if mood_change > 0
        else str(mood_change) if mood_change < 0
        else "без изменений"
    )

    # Проверяем достижения
    achievements_text = await check_achievements(user, progress)

    completion_text = (
        f"{EMOJI['check']} <b>Упражнение завершено!</b>\n\n"
        f"{EMOJI['progress']} <b>Ваш прогресс:</b>\n"
        f"• Настроение до: {state_data['mood_before']}/10\n"
        f"• Настроение после: {mood_after}/10\n"
        f"• Изменение: {mood_change_text}\n"
        f"• Время выполнения: {duration_minutes} мин\n\n"
        f"{achievements_text}"
        f"{EMOJI['moon']} <i>Отлично проделанная работа! Каждый шаг приближает вас к пониманию себя.</i>\n\n"
        f"Увидимся завтра для нового упражнения! {EMOJI['star']}"
    )

    await callback.message.edit_text(
        completion_text,
        reply_markup=get_exercise_completed_keyboard(user.current_day)
    )

    await state.clear()
    await callback.answer()

    logger.info(f"User {state_data['user_id']} completed exercise {state_data['exercise_id']}")

@router.callback_query(F.data == "skip_exercise")
async def skip_exercise(callback: CallbackQuery, state: FSMContext):
    """Пропуск упражнения"""
    state_data = await state.get_data()

    # Сохраняем как пропущенное
    progress_service = ProgressService()
    await progress_service.save_progress(
        user_id=state_data["user_id"],
        exercise_id=state_data["exercise_id"],
        is_skipped=True
    )

    # Обновляем день пользователя
    user_service = UserService()
    await user_service.advance_user_day(state_data["user_id"])

    await callback.message.edit_text(
        f"{EMOJI['info']} <b>Упражнение пропущено</b>\n\n"
        f"Ничего страшного! Каждый день - новая возможность для роста.\n"
        f"Увидимся завтра! {EMOJI['moon']}",
        reply_markup=get_start_keyboard()
    )

    await state.clear()
    await callback.answer()

    logger.info(f"User {state_data['user_id']} skipped exercise {state_data['exercise_id']}")

@router.callback_query(F.data == "back_to_exercise")
async def back_to_exercise(callback: CallbackQuery, state: FSMContext):
    """Возврат к упражнению"""
    await show_today_exercise(callback, state)
    await callback.answer()

async def check_achievements(user, progress) -> str:
    """Проверка и выдача достижений"""
    # Пока простая заглушка, позже реализуем полную систему достижений
    achievements_text = ""

    if user.current_day == 1:
        achievements_text = f"{EMOJI['growth']} <b>Достижение:</b> Первый шаг! 🏆\n\n"
    elif user.current_day == 7:
        achievements_text = f"{EMOJI['fire']} <b>Достижение:</b> Неделя силы! 🏆\n\n"
    elif user.current_day == 30:
        achievements_text = f"{EMOJI['trophy']} <b>Достижение:</b> Месяц осознания! 🏆\n\n"
    elif user.current_day == 90:
        achievements_text = f"{EMOJI['crown']} <b>Достижение:</b> Мастер Тени! 👑\n\n"

    return achievements_text

@router.callback_query(F.data == "next_exercise")
async def next_exercise(callback: CallbackQuery, state: FSMContext):
    """Переход к следующему упражнению"""
    user_service = UserService()
    user = await user_service.get_user_by_telegram_id(callback.from_user.id)

    if not user:
        await callback.answer("Пользователь не найден", show_alert=True)
        return

    # Проверяем, есть ли следующее упражнение
    if user.current_day > 90:
        await callback.message.edit_text(
            f"{EMOJI['trophy']} <b>Поздравляем!</b>\n\n"
            f"Вы завершили все 90 упражнений программы \"Тень\"!\n"
            f"Это невероятное достижение в познании себя. 👑\n\n"
            f"{EMOJI['star']} Теперь вы можете:\n"
            f"• Просматривать свой журнал размышлений\n"
            f"• Экспортировать данные\n"
            f"• Повторять понравившиеся упражнения",
            reply_markup=get_start_keyboard()
        )
        await callback.answer()
        return

    # Переходим к следующему упражнению
    await show_today_exercise(callback, state)
    await callback.answer()

    logger.info(f"User {user.telegram_id} requested next exercise (day {user.current_day})")