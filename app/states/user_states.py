"""
FSM состояния для управления диалогами
"""
from aiogram.fsm.state import State, StatesGroup

class OnboardingStates(StatesGroup):
    """Состояния для онбординга новых пользователей"""
    welcome = State()
    theory = State()
    timezone = State()
    reminder_time = State()
    ready = State()

class ExerciseStates(StatesGroup):
    """Состояния для выполнения упражнений"""
    show_exercise = State()
    mood_before = State()
    reading_exercise = State()
    reflection = State()
    mood_after = State()
    insights = State()
    completed = State()

class SettingsStates(StatesGroup):
    """Состояния для настроек пользователя"""
    main_menu = State()
    timezone = State()
    reminder_time = State()
    reminder_enabled = State()

class ProgressStates(StatesGroup):
    """Состояния для просмотра прогресса"""
    main_view = State()
    detailed_stats = State()
    achievements = State()
    journal = State()
    export_data = State()