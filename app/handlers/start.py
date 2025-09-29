"""
Обработчик команды /start и онбординга
"""
import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext

from app.keyboards.inline import (
    get_start_keyboard,
    get_timezone_keyboard,
    get_reminder_time_keyboard
)
from app.services.user_service import UserService
from app.states.user_states import OnboardingStates
from app.utils.texts import WELCOME_TEXT, ONBOARDING_TEXTS
from app.utils.constants import EMOJI

router = Router()
logger = logging.getLogger(__name__)

async def safe_callback_answer(callback: CallbackQuery):
    """Безопасный ответ на callback с обработкой ошибок"""
    try:
        await safe_callback_answer(callback)
    except Exception as e:
        logger.warning(f"Failed to answer callback: {e}")

@router.message(CommandStart())
async def start_command(message: Message, state: FSMContext):
    """Обработчик команды /start"""
    user_service = UserService()
    user = await user_service.get_or_create_user(message.from_user)

    logger.info(f"User {user.telegram_id} started the bot")

    if user.program_started_at:
        # Пользователь уже зарегистрирован
        await message.answer(
            f"{EMOJI['moon']} <b>Добро пожаловать обратно!</b>\n\n"
            f"Вы на дне {user.current_day} из 90.\n"
            f"Готовы продолжить путешествие к себе?",
            reply_markup=get_start_keyboard()
        )
    else:
        # Новый пользователь - онбординг
        await message.answer(
            WELCOME_TEXT,
            reply_markup=get_start_keyboard(is_new_user=True)
        )
        await state.set_state(OnboardingStates.welcome)

@router.callback_query(F.data == "start_onboarding")
async def start_onboarding(callback: CallbackQuery, state: FSMContext):
    """Начало онбординга"""
    await callback.message.edit_text(
        ONBOARDING_TEXTS["theory"],
        reply_markup=get_start_keyboard(step="theory")
    )
    await state.set_state(OnboardingStates.theory)
    try:
        await safe_callback_answer(callback)
    except Exception as e:
        logger.warning(f"Failed to answer callback: {e}")

@router.callback_query(F.data == "accept_theory")
async def accept_theory(callback: CallbackQuery, state: FSMContext):
    """Принятие теории, переход к настройке часового пояса"""
    await callback.message.edit_text(
        ONBOARDING_TEXTS["timezone"],
        reply_markup=get_timezone_keyboard()
    )
    await state.set_state(OnboardingStates.timezone)
    await safe_callback_answer(callback)

@router.callback_query(F.data.startswith("tz_"))
async def timezone_selected(callback: CallbackQuery, state: FSMContext):
    """Выбор часового пояса"""
    timezone = callback.data[3:]  # Убираем "tz_"
    await state.update_data(timezone=timezone)

    await callback.message.edit_text(
        ONBOARDING_TEXTS["reminder_time"],
        reply_markup=get_reminder_time_keyboard()
    )
    await state.set_state(OnboardingStates.reminder_time)
    await safe_callback_answer(callback)

@router.callback_query(F.data.startswith("reminder_time_"))
async def reminder_time_selected(callback: CallbackQuery, state: FSMContext):
    """Выбор времени напоминаний"""
    time_data = callback.data[14:]  # Убираем "reminder_time_"

    if time_data == "disabled":
        reminder_time = None
        reminder_enabled = False
    else:
        reminder_time = time_data
        reminder_enabled = True

    # Получаем данные из состояния
    state_data = await state.get_data()
    timezone = state_data.get("timezone", "UTC")

    # Сохраняем пользователя с настройками
    user_service = UserService()
    user = await user_service.complete_onboarding(
        telegram_id=callback.from_user.id,
        timezone=timezone,
        reminder_time=reminder_time,
        reminder_enabled=reminder_enabled
    )

    logger.info(f"User {user.telegram_id} completed onboarding")

    await callback.message.edit_text(
        ONBOARDING_TEXTS["ready"],
        reply_markup=get_start_keyboard(step="ready")
    )
    await state.set_state(OnboardingStates.ready)
    await safe_callback_answer(callback)

@router.callback_query(F.data == "first_exercise")
async def first_exercise(callback: CallbackQuery, state: FSMContext):
    """Переход к первому упражнению"""
    # Переадресуем на обработчик упражнений
    from app.handlers.daily import show_today_exercise
    await show_today_exercise(callback, state)
    await safe_callback_answer(callback)

@router.callback_query(F.data == "main_menu")
async def main_menu(callback: CallbackQuery, state: FSMContext):
    """Возврат в главное меню"""
    await state.clear()

    user_service = UserService()
    user = await user_service.get_user_by_telegram_id(callback.from_user.id)

    if user and user.program_started_at:
        await callback.message.edit_text(
            f"{EMOJI['home']} <b>Главное меню</b>\n\n"
            f"День {user.current_day} из 90\n"
            f"Добро пожаловать в ваше пространство для роста!",
            reply_markup=get_start_keyboard()
        )
    else:
        await callback.message.edit_text(
            WELCOME_TEXT,
            reply_markup=get_start_keyboard(is_new_user=True)
        )

    await safe_callback_answer(callback)

@router.callback_query(F.data == "daily_quote")
async def daily_quote(callback: CallbackQuery):
    """Показать цитату дня"""
    from app.utils.texts import get_random_jung_quote

    quote = get_random_jung_quote()

    await callback.message.edit_text(
        f"{EMOJI['lightbulb']} <b>Цитата дня</b>\n\n"
        f"<i>\"{quote}\"</i>\n\n"
        f"— К.Г. Юнг",
        reply_markup=get_start_keyboard()
    )
    await safe_callback_answer(callback)