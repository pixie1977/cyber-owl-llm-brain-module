"""
Планировщик задач для системы.
Поддерживает таймеры, будильники и регулярные напоминания.
"""
import asyncio
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable, Any

from app.core.logger import get_logger
from app.tools.scheduler_data import SchedulerTask, TaskType, TaskStatus

log = get_logger(__name__)


class Scheduler:
    """Планировщик задач с поддержкой таймеров, будильников и регулярных напоминаний."""

    def __init__(self):
        self.tasks: Dict[str, SchedulerTask] = {}
        self.callbacks: Dict[str, List[Callable]] = {}
        self._running = False
        self._scheduler_task: Optional[asyncio.Task] = None
        self._next_check_time = 0

    async def start(self) -> None:
        """Запуск планировщика."""
        if self._running:
            return
        self._running = True
        self._scheduler_task = asyncio.create_task(self._scheduler_loop())
        log.info("Планировщик запущен")

        # Добавляем callback для запуска будильников через TTS
        self.add_callback("any", self._on_alarm_triggered)

    async def stop(self) -> None:
        """Остановка планировщика."""
        self._running = False
        if self._scheduler_task:
            self._scheduler_task.cancel()
            try:
                await self._scheduler_task
            except asyncio.CancelledError:
                pass
        log.info("Планировщик остановлен")

    async def add_task(
        self,
        task_type: TaskType,
        message: str,
        scheduled_time: Optional[datetime] = None,
        audio_track: Optional[str] = None,
        duration_seconds: Optional[int] = None,
        interval_minutes: Optional[int] = None,
        title: str = "",
        metadata: Optional[dict] = None,
    ) -> SchedulerTask:
        """
        Добавить задачу в планировщик.

        Args:
            task_type: Тип задачи (timer, alarm, recurring)
            message: Сообщение для озвучки при срабатывании
            scheduled_time: Время выполнения (если None, рассчитывается автоматически)
            audio_track: Путь к аудиофайлу для будильника
            duration_seconds: Длительность таймера в секундах
            interval_minutes: Интервал для регулярных задач
            title: Краткое описание
            metadata: Дополнительные данные

        Returns:
            Созданная задача
        """
        task = SchedulerTask(
            id=f"task_{uuid.uuid4().hex[:8]}",
            task_type=task_type,
            title=title or self._generate_title(task_type),
            scheduled_time=scheduled_time or datetime.now(),
            message=message,
            audio_track=audio_track,
            duration_seconds=duration_seconds,
            interval_minutes=interval_minutes,
            metadata=metadata or {},
        )

        self.tasks[task.id] = task
        self.callbacks[task.id] = []

        log.info(
            f"Добавлена задача: {task.id}, type={task_type.value}, "
            f"time={task.scheduled_time}, message={message[:50]}"
        )

        return task

    def add_callback(self, task_id: str, callback: Callable) -> None:
        """Добавить callback для задачи."""
        if task_id in self.callbacks:
            self.callbacks[task_id].append(callback)

    async def cancel_task(self, task_id: str) -> bool:
        """Отменить задачу по ID."""
        if task_id in self.tasks:
            task = self.tasks[task_id]
            if task.status == TaskStatus.PENDING:
                task.status = TaskStatus.CANCELLED
                log.info(f"Задача отменена: {task_id}")
                return True
        return False

    async def cancel_all_tasks(self) -> int:
        """Отменить все pending задачи."""
        cancelled = 0
        for task in self.tasks.values():
            if task.status == TaskStatus.PENDING:
                task.status = TaskStatus.CANCELLED
                cancelled += 1
        log.info(f"Отменено {cancelled} задач")
        return cancelled

    def get_active_tasks(self) -> List[SchedulerTask]:
        """Получить все активные (pending) задачи."""
        return [t for t in self.tasks.values() if t.status == TaskStatus.PENDING]

    def get_task(self, task_id: str) -> Optional[SchedulerTask]:
        """Получить задачу по ID."""
        return self.tasks.get(task_id)

    def _generate_title(self, task_type: TaskType) -> str:
        """Генерировать заголовок для задачи."""
        titles = {
            TaskType.TIMER: "Таймер",
            TaskType.ALARM: "Будильник",
            TaskType.RECURRING: "Напоминание",
        }
        return titles.get(task_type, "Задача")

    async def _scheduler_loop(self) -> None:
        """Основной цикл планировщика."""
        while self._running:
            try:
                now = datetime.now()
                tasks_to_execute = []

                for task in self.tasks.values():
                    if task.status == TaskStatus.PENDING and task.scheduled_time <= now:
                        tasks_to_execute.append(task)

                for task in tasks_to_execute:
                    await self._execute_task(task)

                # Проверяем каждые 10 секунд
                await asyncio.sleep(10)

            except asyncio.CancelledError:
                break
            except Exception as e:
                log.error(f"Ошибка в планировщике: {e}", exc_info=True)
                await asyncio.sleep(5)

    async def _execute_task(self, task: SchedulerTask) -> None:
        """Выполнить задачу."""
        task.status = TaskStatus.RUNNING
        log.info(f"Выполнение задачи: {task.id}, type={task.task_type.value}")

        try:
            # Вызываем все registered callbacks
            if task.id in self.callbacks:
                for callback in self.callbacks[task.id]:
                    try:
                        if asyncio.iscoroutinefunction(callback):
                            await callback(task)
                        else:
                            callback(task)
                    except Exception as e:
                        log.error(f"Ошибка в callback для задачи {task.id}: {e}")

            # Специальная обработка для таймеров
            if task.task_type == TaskType.TIMER:
                await self._execute_timer(task)
            # Для будильников
            elif task.task_type == TaskType.ALARM:
                await self._execute_alarm(task)
            # Для регулярных напоминаний
            elif task.task_type == TaskType.RECURRING:
                await self._execute_recurring(task)

            task.status = TaskStatus.COMPLETED

        except Exception as e:
            log.error(f"Ошибка при выполнении задачи {task.id}: {e}", exc_info=True)
            task.status = TaskStatus.CANCELLED

    async def _on_alarm_triggered(self, task: SchedulerTask) -> None:
        """Callback для запуска будильника через TTS."""
        if task.task_type == TaskType.ALARM:
            log.info(f"Запуск будильника через TTS: {task.message}, track={task.audio_track}")
            # Здесь можно добавить запуск аудиофайла
            # await self._play_audio(task.audio_track)
            # И озвучку сообщения
            # await send_to_tts(task.message)

    async def _execute_timer(self, task: SchedulerTask) -> None:
        """Выполнить таймер."""
        log.info(f"Таймер сработал: {task.message}")

    async def _execute_alarm(self, task: SchedulerTask) -> None:
        """Выполнить будильник."""
        log.info(f"Будильник сработал: {task.message}, track={task.audio_track}")

    async def _execute_recurring(self, task: SchedulerTask) -> None:
        """Выполнить регулярное напоминание."""
        log.info(f"Регулярное напоминание: {task.message}")

        # Планируем следующее выполнение
        if task.interval_minutes and task.status != TaskStatus.CANCELLED:
            next_time = task.scheduled_time + timedelta(minutes=task.interval_minutes)
            task.scheduled_time = next_time
            task.status = TaskStatus.PENDING
            log.info(f"Следующее выполнение: {next_time}")
