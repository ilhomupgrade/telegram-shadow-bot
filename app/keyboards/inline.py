"""
Inline клавиатуры для бота
"""
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from app.utils.constants import EMOJI, TIMEZONES, REMINDER_TIMES, MOOD_EMOJI

def get_start_keyboard(is_new_user: bool = False, step: str = None) -> InlineKeyboardMarkup:
    """Главная клавиатура стартового меню"""
    if is_new_user:
        return InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"{EMOJI['growth']} Начать путешествие", callback_data="start_onboarding")]
        ])

    if step == "theory":
        return InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"{EMOJI['check']} Понятно, продолжим", callback_data="accept_theory")]
        ])

    if step == "ready":
        return InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"{EMOJI['target']} Первое упражнение", callback_data="first_exercise")],
            [InlineKeyboardButton(text=f"{EMOJI['settings']} Настройки", callback_data="settings")]
        ])

    # Главное меню для зарегистрированных пользователей
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"{EMOJI['calendar']} Сегодняшнее упражнение", callback_data="today_exercise")],
        [
            InlineKeyboardButton(text=f"{EMOJI['progress']} Прогресс", callback_data="view_progress"),
            InlineKeyboardButton(text=f"{EMOJI['book']} Журнал", callback_data="view_journal")
        ],
        [
            InlineKeyboardButton(text=f"{EMOJI['trophy']} Достижения", callback_data="view_achievements"),
            InlineKeyboardButton(text=f"{EMOJI['settings']} Настройки", callback_data="settings")
        ],
        [InlineKeyboardButton(text=f"{EMOJI['lightbulb']} Цитата дня", callback_data="daily_quote")]
    ])

def get_exercise_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для упражнения"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"{EMOJI['target']} Начать упражнение", callback_data="start_exercise")],
        [InlineKeyboardButton(text=f"{EMOJI['book']} Теория упражнения", callback_data="show_theory")],
        [InlineKeyboardButton(text=f"{EMOJI['home']} Главное меню", callback_data="main_menu")]
    ])

def get_mood_keyboard(mood_type: str = "before") -> InlineKeyboardMarkup:
    """Клавиатура для оценки настроения"""
    keyboard = []

    # Добавляем заголовок
    header_text = "До упражнения" if mood_type == "before" else "После упражнения"

    # Создаем кнопки по строкам (по 5 в ряд)
    row1 = []
    row2 = []

    for i in range(1, 11):
        emoji = MOOD_EMOJI.get(i, "😐")
        button = InlineKeyboardButton(
            text=f"{emoji} {i}",
            callback_data=f"mood_{mood_type}_{i}"
        )

        if i <= 5:
            row1.append(button)
        else:
            row2.append(button)

    keyboard.append(row1)
    keyboard.append(row2)

    # Кнопка назад
    keyboard.append([
        InlineKeyboardButton(text=f"{EMOJI['arrow_back']} Назад", callback_data="back_to_exercise")
    ])

    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def get_timezone_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для выбора часового пояса"""
    keyboard = []

    for name, tz in TIMEZONES:
        keyboard.append([
            InlineKeyboardButton(text=name, callback_data=f"tz_{tz}")
        ])

    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def get_reminder_time_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для выбора времени напоминаний"""
    keyboard = []

    # Группируем по 3 кнопки в ряд
    for i in range(0, len(REMINDER_TIMES), 3):
        row = []
        for j in range(3):
            if i + j < len(REMINDER_TIMES):
                time = REMINDER_TIMES[i + j]
                row.append(
                    InlineKeyboardButton(
                        text=f"{EMOJI['bell']} {time}",
                        callback_data=f"reminder_time_{time}"
                    )
                )
        keyboard.append(row)

    # Кнопка "Без напоминаний"
    keyboard.append([
        InlineKeyboardButton(
            text=f"{EMOJI['cross']} Без напоминаний",
            callback_data="reminder_time_disabled"
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def get_progress_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для просмотра прогресса"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text=f"{EMOJI['calendar']} По дням", callback_data="progress_daily"),
            InlineKeyboardButton(text=f"{EMOJI['heart']} Настроение", callback_data="progress_mood")
        ],
        [
            InlineKeyboardButton(text=f"{EMOJI['trophy']} Достижения", callback_data="progress_achievements"),
            InlineKeyboardButton(text=f"{EMOJI['fire']} Статистика", callback_data="progress_stats")
        ],
        [InlineKeyboardButton(text=f"{EMOJI['home']} Главное меню", callback_data="main_menu")]
    ])

def get_settings_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура настроек"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text=f"{EMOJI['bell']} Напоминания", callback_data="settings_reminders"),
            InlineKeyboardButton(text=f"🌍 Часовой пояс", callback_data="settings_timezone")
        ],
        [
            InlineKeyboardButton(text=f"{EMOJI['book']} Экспорт данных", callback_data="settings_export"),
            InlineKeyboardButton(text=f"{EMOJI['info']} О программе", callback_data="settings_about")
        ],
        [InlineKeyboardButton(text=f"{EMOJI['home']} Главное меню", callback_data="main_menu")]
    ])

def get_confirmation_keyboard(action: str) -> InlineKeyboardMarkup:
    """Клавиатура подтверждения действия"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text=f"{EMOJI['check']} Да", callback_data=f"confirm_{action}"),
            InlineKeyboardButton(text=f"{EMOJI['cross']} Нет", callback_data=f"cancel_{action}")
        ]
    ])

def get_skip_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для пропуска упражнения"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"{EMOJI['arrow_forward']} Пропустить", callback_data="skip_exercise")],
        [InlineKeyboardButton(text=f"{EMOJI['arrow_back']} Назад", callback_data="back_to_exercise")]
    ])

def get_navigation_keyboard(current_day: int, total_days: int = 90) -> InlineKeyboardMarkup:
    """Клавиатура навигации по дням"""
    keyboard = []

    # Навигация
    nav_row = []
    if current_day > 1:
        nav_row.append(
            InlineKeyboardButton(text=f"{EMOJI['arrow_back']} День {current_day - 1}",
                               callback_data=f"goto_day_{current_day - 1}")
        )
    if current_day < total_days:
        nav_row.append(
            InlineKeyboardButton(text=f"День {current_day + 1} {EMOJI['arrow_forward']}",
                               callback_data=f"goto_day_{current_day + 1}")
        )

    if nav_row:
        keyboard.append(nav_row)

    # Возврат в меню
    keyboard.append([
        InlineKeyboardButton(text=f"{EMOJI['home']} Главное меню", callback_data="main_menu")
    ])

    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def get_exercise_completed_keyboard(user_current_day: int) -> InlineKeyboardMarkup:
    """Клавиатура после завершения упражнения"""
    keyboard = []

    # Проверяем, есть ли следующее упражнение (максимум 90 дней)
    if user_current_day <= 90:
        keyboard.append([
            InlineKeyboardButton(
                text=f"{EMOJI['arrow_forward']} Следующее упражнение",
                callback_data="next_exercise"
            )
        ])

    keyboard.extend([
        [
            InlineKeyboardButton(text=f"{EMOJI['progress']} Мой прогресс", callback_data="view_progress"),
            InlineKeyboardButton(text=f"{EMOJI['book']} Журнал", callback_data="view_journal")
        ],
        [InlineKeyboardButton(text=f"{EMOJI['home']} Главное меню", callback_data="main_menu")]
    ])

    return InlineKeyboardMarkup(inline_keyboard=keyboard)