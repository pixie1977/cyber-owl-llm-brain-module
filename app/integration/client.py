"""
Клиент для взаимодействия со STT-сервером.
Отправляет запросы на распознавание и получает результаты.
"""

import asyncio
from typing import Optional

import aiohttp

from app.core.logger import get_logger

log = get_logger(__name__)


class PostClient:
    """
    Асинхронный post-клиент для работы с API.
    """

    def __init__(self, url: str):
        """
        Инициализация клиента.

        :param url: URL сервера.
        """
        self.url = url
        self.session: Optional[aiohttp.ClientSession] = None

    async def __aenter__(self) -> "PostClient":
        """
        Контекстный менеджер: открывает сессию.
        """
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """
        Контекстный менеджер: закрывает сессию.
        """
        if self.session:
            await self.session.close()

    def _ensure_session(self) -> bool:
        """Проверяет, что сессия открыта (контекстный менеджер)."""
        if not self.session:
            log.error("Сессия не открыта. Используйте контекстный менеджер.")
            return False
        return True

    async def post(self, text: str) -> bool:
        """
        Отправляет текстовую строку на сервер через POST-запрос.

        :param text: текст для отправки.
        :return: True, если запрос успешен.
        """
        if not self._ensure_session():
            return False

        try:
            async with self.session.post(
                f"{self.url}",
                json={"text": text}
            ) as resp:
                return resp.status == 200
        except Exception as e:
            log.error("Ошибка при отправке текста: %s", e)
            return False

    async def post_json(self, json: dict) -> bool:
        """
        Отправляет JSON-данные на сервер через POST-запрос.

        :param json:
        :return: True, если запрос успешен.
        """
        if not self._ensure_session():
            return False

        try:
            async with self.session.post(
                f"{self.url}",
                json=json
            ) as resp:
                return resp.status == 200
        except Exception as e:
            log.error("Ошибка при отправке JSON: %s", e)
            return False

    async def stop_tts(self) -> bool:
        """
        Отправляет команду остановки озвучки на TTS-сервер.

        :return: True, если запрос успешен.
        """
        if not self._ensure_session():
            return False

        try:
            async with self.session.get(f"{self.url}") as resp:
                return resp.status == 200
        except Exception as e:
            log.error("Ошибка при остановке TTS: %s", e)
            return False

    async def post_register(self, json: dict) -> bool:
        """
        Отправляет данные для регистрации лица на видеомодуль.

        :param json: Словарь с данными регистрации (например, {"username": "ivan"}).
        :return: True, если запрос успешен.
        """
        if not self._ensure_session():
            return False

        try:
            async with self.session.post(f"{self.url}", json=json) as resp:
                log.info("post_register status: %s", resp.status)
                return resp.status in (200, 201)
        except Exception as e:
            log.error("Ошибка при регистрации лица: %s", e)
            return False

    async def get_latest_transcript(self) -> str:
        """
        Получает последнюю распознанную фразу с сервера.

        :return: Текст транскрипции или пустая строка.
        """
        if not self._ensure_session():
            return ""

        try:
            async with self.session.get(f"{self.url}/latest") as resp:
                if resp.status == 200:
                    data = await resp.json()
                    return data.get("transcript", "").strip()
                return ""
        except Exception as e:
            log.error("Ошибка при получении транскрипции: %s", e)
            return ""

    async def poll_transcripts(self, interval: float = 2.0):
        """
        Периодически опрашивает сервер и возвращает новые распознанные фразы.

        :param interval: интервал опроса в секундах.
        :yields: распознанный текст (не пустой).
        """
        last_text = ""
        while True:
            transcript = await self.get_latest_transcript()
            if transcript and transcript != last_text:
                last_text = transcript
                yield transcript
            await asyncio.sleep(interval)


# Пример использования
async def main():
    """
    Пример асинхронного использования клиента.
    """
    async with PostClient("http://127.0.0.1:8082/api/tts/json") as client:
        success = await client.post("Это тестовое сообщение от клиента.")
        print("Сообщение отправлено" if success else "Не удалось отправить сообщение")

        print("Начинаем опрос сервера каждые 1.5 секунды...")
        async for text in client.poll_transcripts(interval=1.5):
            print(f"Получено: {text}")


if __name__ == "__main__":
    asyncio.run(main())
