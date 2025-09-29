"""
Обработчики настроек бота
"""
import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext

from app.keyboards.inline import (
    get_settings_keyboard,
    get_timezone_keyboard,
    get_reminder_time_keyboard,
    get_start_keyboard,
    get_confirmation_keyboard
)
from app.services.user_service import UserService
from app.services.progress_service import ProgressService
from app.states.user_states import SettingsStates
from app.utils.constants import EMOJI

router = Router()
logger = logging.getLogger(__name__)

@router.message(Command("settings"))
async def settings_command(message: Message, state: FSMContext):
    """Команда /settings для настроек"""
    await show_settings(message, state)

@router.callback_query(F.data == "settings")
async def settings_callback(callback: CallbackQuery, state: FSMContext):
    """Callback для показа настроек"""
    await show_settings(callback, state)
    await callback.answer()

async def show_settings(update, state: FSMContext):
    """Показать меню настроек"""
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

    if not user:
        text = f"{EMOJI['warning']} Пользователь не найден"
        if is_callback:
            await message.edit_text(text)
        else:
            await message.answer(text)
        return

    # Формируем информацию о текущих настройках
    reminder_status = "включены" if user.reminder_enabled else "выключены"
    reminder_time = user.reminder_time if user.reminder_time else "не установлено"

    settings_text = (
        f"{EMOJI['settings']} <b>Настройки</b>\n\n"
        f"🌍 <b>Часовой пояс:</b> {user.timezone}\n"
        f"{EMOJI['bell']} <b>Напоминания:</b> {reminder_status}\n"
        f"⏰ <b>Время напоминаний:</b> {reminder_time}\n\n"
        f"Выберите, что хотите изменить:"
    )

    keyboard = get_settings_keyboard()
    if is_callback:
        await message.edit_text(settings_text, reply_markup=keyboard)
    else:
        await message.answer(settings_text, reply_markup=keyboard)

    await state.set_state(SettingsStates.main_menu)

@router.callback_query(F.data == "settings_timezone")
async def settings_timezone(callback: CallbackQuery, state: FSMContext):
    """Настройка часового пояса"""
    await callback.message.edit_text(
        f"🌍 <b>Выбор часового пояса</b>\n\n"
        f"Выберите ваш часовой пояс для корректной работы напоминаний:",
        reply_markup=get_timezone_keyboard()
    )
    await state.set_state(SettingsStates.timezone)
    await callback.answer()

@router.callback_query(F.data.startswith("tz_"), SettingsStates.timezone)
async def timezone_updated(callback: CallbackQuery, state: FSMContext):
    """Обновление часового пояса"""
    new_timezone = callback.data[3:]  # Убираем "tz_"

    user_service = UserService()
    user = await user_service.update_user_settings(
        user_id=callback.from_user.id,
        timezone=new_timezone
    )

    if user:
        await callback.message.edit_text(
            f"{EMOJI['check']} <b>Часовой пояс обновлен!</b>\n\n"
            f"Новый часовой пояс: {new_timezone}",
            reply_markup=get_settings_keyboard()
        )
        logger.info(f"User {user.telegram_id} updated timezone to {new_timezone}")
    else:
        await callback.message.edit_text(
            f"{EMOJI['warning']} Ошибка при обновлении часового пояса",
            reply_markup=get_settings_keyboard()
        )

    await state.set_state(SettingsStates.main_menu)
    await callback.answer()

@router.callback_query(F.data == "settings_reminders")
async def settings_reminders(callback: CallbackQuery, state: FSMContext):
    """Настройка напоминаний"""
    user_service = UserService()
    user_data = await user_service.get_user_by_telegram_id(callback.from_user.id)

    current_time = user_data.reminder_time if user_data.reminder_time else "не установлено"
    status = "включены" if user_data.reminder_enabled else "выключены"

    await callback.message.edit_text(
        f"{EMOJI['bell']} <b>Настройка напоминаний</b>\n\n"
        f"Текущее состояние: {status}\n"
        f"Время: {current_time}\n\n"
        f"Выберите новое время для ежедневных напоминаний:",
        reply_markup=get_reminder_time_keyboard()
    )
    await state.set_state(SettingsStates.reminder_time)
    await callback.answer()

@router.callback_query(F.data.startswith("reminder_time_"), SettingsStates.reminder_time)
async def reminder_time_updated(callback: CallbackQuery, state: FSMContext):
    """Обновление времени напоминаний"""
    time_data = callback.data[14:]  # Убираем "reminder_time_"

    user_service = UserService()

    if time_data == "disabled":
        # Отключаем напоминания
        user = await user_service.update_user_settings(
            user_id=callback.from_user.id,
            reminder_enabled=False,
            reminder_time=None
        )
        message_text = f"{EMOJI['check']} Напоминания отключены"
    else:
        # Устанавливаем новое время
        user = await user_service.update_user_settings(
            user_id=callback.from_user.id,
            reminder_enabled=True,
            reminder_time=time_data
        )
        message_text = f"{EMOJI['check']} Напоминания установлены на {time_data}"

    if user:
        await callback.message.edit_text(
            f"{message_text}",
            reply_markup=get_settings_keyboard()
        )
        logger.info(f"User {user.telegram_id} updated reminders: {time_data}")
    else:
        await callback.message.edit_text(
            f"{EMOJI['warning']} Ошибка при обновлении напоминаний",
            reply_markup=get_settings_keyboard()
        )

    await state.set_state(SettingsStates.main_menu)
    await callback.answer()

@router.callback_query(F.data == "settings_export")
async def settings_export(callback: CallbackQuery, state: FSMContext):
    """Экспорт данных пользователя"""
    progress_service = ProgressService()
    user_service = UserService()

    user = await user_service.get_user_by_telegram_id(callback.from_user.id)
    if not user:
        await callback.answer("Пользователь не найден")
        return

    try:
        # Экспортируем данные
        export_data = await progress_service.export_user_data(user.id)

        if not export_data or not export_data.get("exercises"):
            await callback.message.edit_text(
                f"{EMOJI['info']} <b>Экспорт данных</b>\n\n"
                f"У вас пока нет данных для экспорта. "
                f"Выполните несколько упражнений, чтобы создать журнал размышлений.",
                reply_markup=get_settings_keyboard()
            )
            await callback.answer()
            return

        # Формируем краткую статистику
        total_exercises = len(export_data["exercises"])
        completed_exercises = len([e for e in export_data["exercises"] if not e["is_skipped"]])
        total_words = sum(
            len(e["reflection"].split()) if e["reflection"] else 0
            for e in export_data["exercises"]
        )

        stats_text = (
            f"{EMOJI['book']} <b>Ваши данные готовы к экспорту</b>\n\n"
            f"📊 <b>Статистика:</b>\n"
            f"• Всего упражнений: {total_exercises}\n"
            f"• Завершено: {completed_exercises}\n"
            f"• Слов в размышлениях: {total_words}\n"
            f"• Период: {export_data['user_info']['program_started_at'][:10] if export_data['user_info']['program_started_at'] else 'н/д'}\n\n"
            f"{EMOJI['info']} Данные будут отправлены в виде JSON файла."
        )

        await callback.message.edit_text(
            stats_text,
            reply_markup=get_confirmation_keyboard("export_data")
        )

    except Exception as e:
        logger.error(f"Error exporting data for user {user.telegram_id}: {e}")
        await callback.message.edit_text(
            f"{EMOJI['warning']} Ошибка при экспорте данных. Попробуйте позже.",
            reply_markup=get_settings_keyboard()
        )

    await callback.answer()

@router.callback_query(F.data == "confirm_export_data")
async def confirm_export_data(callback: CallbackQuery, state: FSMContext):
    """Подтверждение экспорта данных"""
    progress_service = ProgressService()
    user_service = UserService()

    user = await user_service.get_user_by_telegram_id(callback.from_user.id)
    if not user:
        await callback.answer("Пользователь не найден")
        return

    try:
        import json
        from datetime import datetime

        # Получаем данные для экспорта
        export_data = await progress_service.export_user_data(user.id)

        # Создаем JSON файл
        json_content = json.dumps(export_data, ensure_ascii=False, indent=2)

        # Отправляем файл пользователю
        from aiogram.types import BufferedInputFile

        filename = f"shadow_journal_{user.telegram_id}_{datetime.now().strftime('%Y%m%d')}.json"
        file = BufferedInputFile(json_content.encode('utf-8'), filename=filename)

        await callback.message.answer_document(
            file,
            caption=(
                f"{EMOJI['check']} <b>Экспорт завершен!</b>\n\n"
                f"Ваш журнал размышлений сохранен в файл.\n"
                f"Храните его в безопасном месте."
            )
        )

        await callback.message.edit_text(
            f"{EMOJI['check']} Данные успешно экспортированы!",
            reply_markup=get_settings_keyboard()
        )

        logger.info(f"User {user.telegram_id} exported their data")

    except Exception as e:
        logger.error(f"Error confirming export for user {user.telegram_id}: {e}")
        await callback.message.edit_text(
            f"{EMOJI['warning']} Ошибка при отправке файла",
            reply_markup=get_settings_keyboard()
        )

    await callback.answer()

@router.callback_query(F.data == "cancel_export_data")
async def cancel_export_data(callback: CallbackQuery, state: FSMContext):
    """Отмена экспорта данных"""
    await callback.message.edit_text(
        f"{EMOJI['info']} Экспорт отменен",
        reply_markup=get_settings_keyboard()
    )
    await callback.answer()

@router.callback_query(F.data == "settings_about")
async def settings_about(callback: CallbackQuery, state: FSMContext):
    """Информация о программе"""
    about_text = (
        f"{EMOJI['book']} <b>О программе \"Тень\"</b>\n\n"
        f"<b>Создано на основе работ К.Г. Юнга</b>\n\n"
        f"🎯 <b>Цель программы:</b>\n"
        f"Исследование и интеграция теневых аспектов личности для достижения психологической целостности.\n\n"
        f"📅 <b>Продолжительность:</b> 90 дней\n\n"
        f"🔬 <b>Методология:</b>\n"
        f"• Дни 1-30: Осознание теневых проявлений\n"
        f"• Дни 31-60: Принятие отвергнутых качеств\n"
        f"• Дни 61-90: Интеграция и трансформация\n\n"
        f"💡 <b>Принципы:</b>\n"
        f"• Честность с собой\n"
        f"• Регулярная практика\n"
        f"• Глубокая рефлексия\n"
        f"• Конфиденциальность\n\n"
        f"<i>\"Самое страшное - это принять себя полностью.\"</i>\n"
        f"— К.Г. Юнг"
    )

    await callback.message.edit_text(about_text, reply_markup=get_settings_keyboard())
    await callback.answer()

@router.message(Command("help"))
async def help_command(message: Message):
    """Команда помощи"""
    help_text = (
        f"{EMOJI['info']} <b>Справка по боту \"Тень\"</b>\n\n"
        f"🤖 <b>Основные команды:</b>\n"
        f"/start - Начать программу или главное меню\n"
        f"/today - Сегодняшнее упражнение\n"
        f"/progress - Посмотреть прогресс\n"
        f"/settings - Настройки бота\n"
        f"/help - Эта справка\n\n"
        f"💡 <b>Как пользоваться:</b>\n"
        f"• Выполняйте упражнения ежедневно\n"
        f"• Будьте честны в размышлениях\n"
        f"• Отслеживайте изменения настроения\n"
        f"• Не пропускайте дни для лучшего эффекта\n\n"
        f"🔒 <b>Конфиденциальность:</b>\n"
        f"Ваши размышления хранятся в зашифрованном виде и доступны только вам.\n\n"
        f"❓ <b>Вопросы?</b>\n"
        f"Обратитесь к администратору через настройки."
    )

    await message.answer(help_text, reply_markup=get_start_keyboard())