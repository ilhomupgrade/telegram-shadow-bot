"""
Константы для бота
"""

# Эмодзи для интерфейса
EMOJI = {
    "moon": "🌙",
    "star": "⭐",
    "growth": "🌱",
    "mirror": "🪞",
    "heart": "❤️",
    "brain": "🧠",
    "lightbulb": "💡",
    "book": "📖",
    "writing": "✍️",
    "calendar": "📅",
    "progress": "📊",
    "trophy": "🏆",
    "fire": "🔥",
    "target": "🎯",
    "meditation": "🧘",
    "sparkles": "✨",
    "crystal": "🔮",
    "sun": "☀️",
    "crescent": "🌙",
    "new_moon": "🌑",
    "waxing": "🌒",
    "first_quarter": "🌓",
    "waxing_gibbous": "🌔",
    "full_moon": "🌕",
    "settings": "⚙️",
    "bell": "🔔",
    "home": "🏠",
    "arrow_back": "◀️",
    "arrow_forward": "▶️",
    "check": "✅",
    "cross": "❌",
    "warning": "⚠️",
    "info": "ℹ️"
}

# Настроения (для выбора)
MOOD_EMOJI = {
    1: "😭", 2: "😢", 3: "😔", 4: "🙁", 5: "😐",
    6: "🙂", 7: "😊", 8: "😄", 9: "😁", 10: "🤩"
}

# Часовые пояса для выбора
TIMEZONES = [
    ("🇷🇺 Москва (UTC+3)", "Europe/Moscow"),
    ("🇷🇺 Санкт-Петербург (UTC+3)", "Europe/Moscow"),
    ("🇷🇺 Екатеринбург (UTC+5)", "Asia/Yekaterinburg"),
    ("🇷🇺 Новосибирск (UTC+7)", "Asia/Novosibirsk"),
    ("🇷🇺 Владивосток (UTC+10)", "Asia/Vladivostok"),
    ("🇺🇦 Киев (UTC+2)", "Europe/Kiev"),
    ("🇰🇿 Алматы (UTC+6)", "Asia/Almaty"),
    ("🇧🇾 Минск (UTC+3)", "Europe/Minsk"),
    ("🇺🇸 Нью-Йорк (UTC-5)", "America/New_York"),
    ("🇬🇧 Лондон (UTC+0)", "Europe/London"),
    ("🇩🇪 Берлин (UTC+1)", "Europe/Berlin"),
]

# Время для напоминаний
REMINDER_TIMES = [
    "07:00", "08:00", "09:00", "10:00",
    "11:00", "12:00", "18:00", "19:00",
    "20:00", "21:00", "22:00"
]

# Категории упражнений
EXERCISE_CATEGORIES = {
    "awareness": {"name": "Осознание", "emoji": "👁️", "color": "🔵"},
    "acceptance": {"name": "Принятие", "emoji": "🤝", "color": "🟡"},
    "transformation": {"name": "Трансформация", "emoji": "🦋", "color": "🟢"}
}

# Типы достижений
ACHIEVEMENT_TYPES = {
    "first_day": {"name": "Первый шаг", "emoji": "🌱", "points": 10},
    "week_complete": {"name": "Неделя силы", "emoji": "💪", "points": 50},
    "month_complete": {"name": "Месяц осознания", "emoji": "🏆", "points": 200},
    "streak_7": {"name": "Недельная серия", "emoji": "🔥", "points": 75},
    "streak_30": {"name": "Месячная серия", "emoji": "⚡", "points": 300},
    "mood_improver": {"name": "Мастер настроения", "emoji": "😊", "points": 100},
    "deep_reflector": {"name": "Глубокий мыслитель", "emoji": "🤔", "points": 150},
    "program_complete": {"name": "Мастер Тени", "emoji": "👑", "points": 1000}
}

# Цитаты К.Г. Юнга
JUNG_QUOTES = [
    "Всё, что нас раздражает в других, может привести нас к пониманию себя.",
    "Наша тень содержит в себе 90% чистого золота.",
    "Встреча с самим собой - это встреча со своей тенью.",
    "Кто смотрит наружу - видит сны, кто смотрит внутрь - просыпается.",
    "Самое страшное - это принять себя полностью.",
    "Депрессия — это застывшая ярость.",
    "Мы не становимся просветленными, представляя себе световые фигуры, а делая осознанной тьму.",
    "Все зависит от того, как мы смотрим на вещи, а не от того, каковы они сами по себе.",
    "Ваше видение становится ясным, когда вы смотрите в свое сердце. Тот, кто смотрит наружу, видит сны. Тот, кто смотрит внутрь, пробуждается.",
    "Человек не может избежать своей судьбы, но может изменить свое отношение к ней."
]

# Лимиты
MAX_REFLECTION_LENGTH = 2000
MAX_INSIGHTS_LENGTH = 1000
MIN_REFLECTION_LENGTH = 10

# Команды бота
COMMANDS = [
    {"command": "start", "description": "🌙 Начать путешествие"},
    {"command": "today", "description": "📅 Сегодняшнее упражнение"},
    {"command": "progress", "description": "📊 Мой прогресс"},
    {"command": "menu", "description": "🏠 Главное меню"},
    {"command": "settings", "description": "⚙️ Настройки"},
    {"command": "help", "description": "❓ Помощь"},
]