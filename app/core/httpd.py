#!/usr/bin/env python3
"""
HTTP-сервер на FastAPI для STT с поддержкой GET и POST.
"""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import List

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.config.config import MBB_DOC_ROOT
from app.core.behaviour import Behaviour
from app.core.data.data import TextRequest, FaceDetection
from app.core.logger import get_logger
from app.integration.integration_adapter import stop_tts, send_to_tts
from app.tools.scheduler_tool import get_scheduler

# --- Настройка логирования ---
log = get_logger(__name__)


behaviour:Behaviour = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    # ---- 1. ЭТО вызовется ПРИ ЗАВЕРШЕНИИ СОЗДАНИЯ (СТАРТЕ) ----
    global behaviour
    behaviour = Behaviour()
    behaviour.start()
    # Запускаем _loop() в текущем event loop (тот же, что у FastAPI)
    asyncio.create_task(behaviour._loop())

    # Запускаем планировщик
    scheduler = get_scheduler()
    asyncio.create_task(scheduler.start())
    print("Поведенческий модуль запущен!")
    yield
    # ---- 2. ЭТО вызовется ПРИ ЗАВЕРШЕНИИ РАБОТЫ (СТОПЕ) ----
    scheduler = get_scheduler()
    asyncio.create_task(scheduler.stop())
    behaviour.stop()
    print("Поведенческий модуль останавливается...")

app = FastAPI(title="STT API Server", lifespan=lifespan)

# Подключаем статические файлы
print(f"MBB_DOC_ROOT={MBB_DOC_ROOT}")
app.mount("/static", StaticFiles(directory=MBB_DOC_ROOT), name="static")


@app.post("/json")
async def receive_text(request: TextRequest) -> dict:
    """
    Принимает текст через POST-запрос и сохраняет его.
    Обработка запускается как фоновая задача, чтобы /api/stop мог
    прервать её в любой момент.

    Args:
        request: Объект с полем `text`.

    Returns:
        JSON с подтверждением.
    """
    global behaviour
    question = request.text.strip()
    # Запускаем обработку как фоновую задачу — не блокируем endpoint
    asyncio.create_task(behaviour.post_user_query(question))
    return {"status": "success", "received_text": question}

@app.post("/image_detect")
async def receive_image_detect(request: list[FaceDetection]) -> dict:

    raw_data = [item.model_dump() for item in request]

    log.debug(f"Received image detect: {raw_data}")

    # Запускаем как фоновую задачу, чтобы не блокировать endpoint
    asyncio.create_task(behaviour.post_faces(request))

    return {"status": "success"}

@app.get("/latest")
async def get_latest_transcript() -> dict:
    global latest_question
    """
    Возвращает последний полученный текст.

    Returns:
        JSON с полем `transcript` (или пустой строкой, если текста нет).
    """
    return {"transcript": latest_question or ""}


@app.get("/api/stop")
async def api_stop_tts() -> dict:
    """
    Останавливает текущую озвучку TTS.
    Вызывается: curl http://localhost:8000/api/stop
    """
    try:
        # Отменяем текущую задачу TTS на уровне Python
        await behaviour.cancel_current_tts()
        # Отправляем команду остановки на TTS-сервер
        await stop_tts()
        return {"status": "stopped"}
    except Exception as e:
        log.error("Ошибка при остановке TTS через /api/stop: %s", e)
        return {"status": "error", "detail": str(e)}


@app.get("/api/scheduler/tasks")
async def api_get_scheduler_tasks() -> dict:
    """
    Получает список активных задач планировщика.
    Вызывается: curl http://localhost:8000/api/scheduler/tasks
    """
    try:
        scheduler = get_scheduler()
        tasks = scheduler.get_active_tasks()
        return {
            "status": "success",
            "tasks": [
                {
                    "id": task.id,
                    "type": task.task_type.value,
                    "message": task.message,
                    "scheduled_time": task.scheduled_time.isoformat(),
                    "status": task.status.value,
                }
                for task in tasks
            ],
        }
    except Exception as e:
        log.error("Ошибка при получении задач планировщика: %s", e)
        return {"status": "error", "detail": str(e)}


@app.delete("/api/scheduler/tasks/{task_id}")
async def api_cancel_scheduler_task(task_id: str) -> dict:
    """
    Отменяет задачу планировщика.
    Вызывается: curl -X DELETE http://localhost:8000/api/scheduler/tasks/task_123
    """
    try:
        scheduler = get_scheduler()
        success = await scheduler.cancel_task(task_id)
        if success:
            return {"status": "cancelled", "task_id": task_id}
        else:
            return {"status": "not_found", "task_id": task_id}
    except Exception as e:
        log.error("Ошибка при отмене задачи: %s", e)
        return {"status": "error", "detail": str(e)}