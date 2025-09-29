"""
SQLAlchemy модели для бота Тень
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, BigInteger, ForeignKey, Float
from sqlalchemy.orm import relationship
from app.database.database import Base

class User(Base):
    """Модель пользователя"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    telegram_id = Column(BigInteger, unique=True, nullable=False, index=True)
    username = Column(String(255), nullable=True)
    first_name = Column(String(255), nullable=True)
    language_code = Column(String(10), default="ru")
    timezone = Column(String(50), default="UTC")
    created_at = Column(DateTime, default=datetime.utcnow)
    last_active = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)

    # Прогресс программы
    current_day = Column(Integer, default=1)
    program_started_at = Column(DateTime, nullable=True)
    program_completed_at = Column(DateTime, nullable=True)

    # Настройки напоминаний
    reminder_time = Column(String(5), default="09:00")  # "HH:MM"
    reminder_enabled = Column(Boolean, default=True)

    # Relationships
    progress = relationship("Progress", back_populates="user", cascade="all, delete-orphan")
    achievements = relationship("UserAchievement", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User(id={self.id}, telegram_id={self.telegram_id}, current_day={self.current_day})>"

class Exercise(Base):
    """Модель упражнения"""
    __tablename__ = "exercises"

    id = Column(Integer, primary_key=True, index=True)
    day_number = Column(Integer, unique=True, nullable=False, index=True)
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=False)
    exercise_text = Column(Text, nullable=False)
    reflection_prompt = Column(Text, nullable=False)
    category = Column(String(100), nullable=False)  # awareness, acceptance, transformation
    week_number = Column(Integer, nullable=False)
    month_number = Column(Integer, nullable=False)
    jung_quote = Column(Text, nullable=True)

    # Relationships
    progress = relationship("Progress", back_populates="exercise")

    def __repr__(self):
        return f"<Exercise(day={self.day_number}, title={self.title[:30]}...)>"

class Progress(Base):
    """Модель прогресса пользователя"""
    __tablename__ = "progress"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    exercise_id = Column(Integer, ForeignKey("exercises.id"), nullable=False)
    completed_at = Column(DateTime, default=datetime.utcnow)

    # Данные упражнения
    reflection_text = Column(Text, nullable=True)
    mood_before = Column(Integer, nullable=True)  # 1-10
    mood_after = Column(Integer, nullable=True)   # 1-10
    insights = Column(Text, nullable=True)
    is_skipped = Column(Boolean, default=False)

    # Время выполнения (в минутах)
    duration_minutes = Column(Integer, nullable=True)

    # Relationships
    user = relationship("User", back_populates="progress")
    exercise = relationship("Exercise", back_populates="progress")

    def __repr__(self):
        return f"<Progress(user_id={self.user_id}, exercise_id={self.exercise_id}, completed={not self.is_skipped})>"

class Achievement(Base):
    """Модель достижения"""
    __tablename__ = "achievements"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    condition_type = Column(String(100), nullable=False)  # days_completed, streak, month_completed
    condition_value = Column(Integer, nullable=False)
    badge_emoji = Column(String(10), nullable=False)
    points = Column(Integer, default=0)  # Очки за достижение

    # Relationships
    user_achievements = relationship("UserAchievement", back_populates="achievement")

    def __repr__(self):
        return f"<Achievement(name={self.name}, condition={self.condition_type}={self.condition_value})>"

class UserAchievement(Base):
    """Модель достижений пользователя"""
    __tablename__ = "user_achievements"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    achievement_id = Column(Integer, ForeignKey("achievements.id"), nullable=False)
    earned_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="achievements")
    achievement = relationship("Achievement", back_populates="user_achievements")

    def __repr__(self):
        return f"<UserAchievement(user_id={self.user_id}, achievement_id={self.achievement_id})>"

class DailyStats(Base):
    """Модель ежедневной статистики"""
    __tablename__ = "daily_stats"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    date = Column(DateTime, nullable=False)

    # Статистика настроения
    avg_mood_before = Column(Float, nullable=True)
    avg_mood_after = Column(Float, nullable=True)
    mood_improvement = Column(Float, nullable=True)

    # Статистика активности
    exercises_completed = Column(Integer, default=0)
    reflection_words_count = Column(Integer, default=0)
    session_duration_minutes = Column(Integer, default=0)

    def __repr__(self):
        return f"<DailyStats(user_id={self.user_id}, date={self.date.date()})>"