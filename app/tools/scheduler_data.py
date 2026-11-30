"""
Модели данных для планировщика задач.
"""
from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class TaskType(str, Enum):
    """Типы задач планировщика."""
    TIMER = "timer"  # Таймер (через N минут)
    ALARM = "alarm"  # Будильник (в конкретное время)
    RECURRING = "recurring"  # Регулярное напоминание


class TaskStatus(str, Enum):
    """Статус задачи."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class SchedulerTask(BaseModel):
    """Задача планировщика."""
    id: str = Field(default_factory=lambda: f"task_{datetime.now().timestamp()}")
    task_type: TaskType
    title: str = Field(description="Краткое описание задачи")
    scheduled_time: datetime = Field(description="Время выполнения")
    message: str = Field(description="Сообщение/текст для озвучки при срабатывании")
    audio_track: Optional[str] = Field(default=None, description="Путь к аудиофайлу для будильника")
    status: TaskStatus = Field(default=TaskStatus.PENDING)
    created_at: datetime = Field(default_factory=datetime.now)
    # Для регулярных задач
    interval_minutes: Optional[int] = Field(default=None, description="Интервал в минутах для recurring задач")
    # Для таймеров
    duration_seconds: Optional[int] = Field(default=None, description="Длительность таймера в секундах")
    # Метаданные
    metadata: dict = Field(default_factory=dict, description="Дополнительные данные")

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if isinstance(other, SchedulerTask):
            return self.id == other.id
        return False
