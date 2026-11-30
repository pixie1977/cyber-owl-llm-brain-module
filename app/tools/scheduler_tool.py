"""
Tool для планирования задач: таймеры, будильники, регулярные напоминания.
Интегрируется с LLM-агентом для обработки запросов пользователя.
"""
import re
from datetime import datetime, timedelta
from typing import Optional

from langchain_core.tools import tool

from app.core.logger import get_logger
from app.tools.scheduler import Scheduler
from app.tools.scheduler_data import TaskType, TaskStatus

log = get_logger(__name__)

# Глобальный экземпляр планировщика
_scheduler: Optional[Scheduler] = None

# Список доступных треков для будильников
ALARM_TRACKS = [
    {"name": "классический", "file": "alarm_classic.mp3", "description": "Классический будильник"},
    {"name": "мягкий", "file": "alarm_soft.mp3", "description": "Мягкое пробуждение"},
    {"name": "природа", "file": "alarm_nature.mp3", "description": "Звуки природы"},
    {"name": "электронный", "file": "alarm_electronic.mp3", "description": "Электронный сигнал"},
    {"name": "нейтральный", "file": "alarm_default.mp3", "description": "Звук по умолчанию"},
]


def get_scheduler() -> Scheduler:
    """Получить глобальный экземпляр планировщика."""
    global _scheduler
    if _scheduler is None:
        _scheduler = Scheduler()
    return _scheduler


def set_scheduler(scheduler: Scheduler) -> None:
    """Установить пользовательский экземпляр планировщика."""
    global _scheduler
    _scheduler = scheduler


def _parse_task_type(task_type: str) -> TaskType:
    """Определить тип задачи из строки."""
    task_type_lower = task_type.lower()

    if any(word in task_type_lower for word in ["timer", "таймер", "секунд", "минут"]):
        return TaskType.TIMER
    elif any(word in task_type_lower for word in ["alarm", "будильник", "wake", "проснуться"]):
        return TaskType.ALARM
    elif any(word in task_type_lower for word in ["recurring", "напоминание", "regular", "каждый"]):
        return TaskType.RECURRING
    else:
        return TaskType.TIMER  # По умолчанию таймер


def _parse_time_string(time_str: str) -> Optional[datetime]:
    """Распарсить строку времени (ЧЧ:ММ или описание)."""
    if not time_str:
        return None

    time_str = time_str.strip()

    # Формат ЧЧ:ММ
    match = re.match(r"(\d{1,2}):(\d{2})", time_str)
    if match:
        hour, minute = int(match.group(1)), int(match.group(2))
        now = datetime.now()
        return now.replace(hour=hour, minute=minute, second=0, microsecond=0)

    # Текстовые описания
    time_descriptions = {
        "час": 1, "два": 2, "три": 3, "четыре": 4, "пять": 5,
        "шесть": 6, "семь": 7, "восемь": 8, "девять": 9, "десять": 10,
        "одиннадцать": 11, "двенадцать": 12,
    }

    for text, value in time_descriptions.items():
        if text in time_str.lower():
            now = datetime.now()
            return now + timedelta(hours=value)

    return None


def _select_track(track_name: str) -> Optional[str]:
    """Выбрать трек для будильника."""
    if not track_name or track_name == "нейтральный":
        return "alarm_default.mp3"

    for track in ALARM_TRACKS:
        if track_name.lower() in track["name"].lower():
            return track["file"]

    # Если трек не найден, используем нейтральный
    log.warning(f"Трек '{track_name}' не найден, используем нейтральный")
    return "alarm_default.mp3"


def _generate_title(task_type: TaskType, message: str) -> str:
    """Сгенерировать заголовок для задачи."""
    titles = {
        TaskType.TIMER: "Таймер",
        TaskType.ALARM: "Будильник",
        TaskType.RECURRING: "Напоминание",
    }
    return titles.get(task_type, "Задача")


def _format_response(task, task_type: TaskType, scheduled_time: datetime) -> str:
    """Сформировать ответ пользователю."""
    now = datetime.now()
    delta = scheduled_time - now
    minutes = delta.total_seconds() / 60

    if task_type == TaskType.TIMER:
        return f"Таймер установлен на {int(minutes)} минут. Сообщение: {task.message}"
    elif task_type == TaskType.ALARM:
        time_str = scheduled_time.strftime("%H:%M")
        return f"Будильник установлен на {time_str}. Сообщение: {task.message}"
    elif task_type == TaskType.RECURRING:
        interval = task.interval_minutes or 0
        return f"Напоминание установлено каждые {interval} минут. Сообщение: {task.message}"

    return f"Задача запланирована: {task.message}"


@tool
def schedule_task(
    task_type: str = "timer",
    message: str = "",
    time: str = "",
    duration_minutes: int = 0,
    interval_minutes: int = 0,
    track: str = "нейтральный",
) -> str:
    """
    Планирует задачу: таймер, будильник или регулярное напоминание.

    Вызывай ТОЛЬКО при явной просьбе пользователя установить таймер, будильник
    или напоминание. Не вызывай для простых вопросов о времени.

    Args:
        task_type: Тип задачи - "timer" (таймер), "alarm" (будильник), "recurring" (напоминание)
        message: Сообщение/текст для озвучки при срабатывании
        time: Время в формате ЧЧ:ММ (для будильника) или описание (для таймера)
        duration_minutes: Длительность в минутах (для таймера)
        interval_minutes: Интервал в минутах (для регулярных напоминаний)
        track: Название трека для будильника (по умолчанию "нейтральный")

    Returns:
        str: Подтверждение планирования или ошибка
    """
    try:
        scheduler = get_scheduler()

        # Определяем тип задачи
        task_type_enum = _parse_task_type(task_type)

        # Определяем время выполнения
        now = datetime.now()

        if task_type_enum == TaskType.TIMER:
            # Таймер: текущее время + длительность
            if duration_minutes > 0:
                scheduled_time = now + timedelta(minutes=duration_minutes)
            else:
                # Пытаемся распарсить время из строки
                parsed = _parse_time_string(time)
                if parsed:
                    scheduled_time = parsed
                else:
                    scheduled_time = now + timedelta(minutes=5)  # По умолчанию 5 минут

        elif task_type_enum == TaskType.ALARM:
            # Будильник: сегодня или завтра
            parsed = _parse_time_string(time)
            if parsed:
                if parsed < now:
                    # Если время уже прошло, ставим на завтра
                    scheduled_time = parsed + timedelta(days=1)
                else:
                    scheduled_time = parsed
            else:
                scheduled_time = now + timedelta(hours=1)  # По умолчанию через час

        elif task_type_enum == TaskType.RECURRING:
            # Регулярное: начинаем с текущего времени
            scheduled_time = now

        else:
            scheduled_time = now + timedelta(minutes=5)

        # Выбираем трек
        audio_track = _select_track(track)

        # Создаём задачу
        task = scheduler.add_task(
            task_type=task_type_enum,
            message=message,
            scheduled_time=scheduled_time,
            audio_track=audio_track,
            duration_seconds=duration_minutes * 60 if duration_minutes else None,
            interval_minutes=interval_minutes if interval_minutes else None,
            title=_generate_title(task_type_enum, message),
        )

        # Формируем ответ
        response = _format_response(task, task_type_enum, scheduled_time)

        log.info(f"Задача запланирована: {task.id}, response={response}")
        return response

    except Exception as e:
        error_msg = f"Ошибка при планировании задачи: {str(e)}"
        log.error(error_msg, exc_info=True)
        return error_msg
