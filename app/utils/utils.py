"""
Модуль утилит: время словами и генерация фраз.
"""

import datetime
import locale

from app.core.logger import get_logger
from app.utils.text.insult_phrase_generator import generate_insult_phrase
from app.utils.text.time_to_words import time_to_text

log = get_logger(__name__)


class Utils:
    """Класс утилит с набором статических методов."""

    @staticmethod
    def time_as_words() -> str:
        """
        Возвращает текущее время словами на русском языке.

        Returns:
            str: Время словами.
        """
        try:
            locale.setlocale(locale.LC_ALL, "ru_RU.UTF-8")
        except locale.Error:
            log.warning("Не удалось установить локаль 'ru_RU.UTF-8'. Используется стандартный вывод.")

        return time_to_text(datetime.datetime.now())

    @staticmethod
    def generate_insult_phrase() -> str:
        """
        Генерирует оскорбительную фразу.

        Returns:
            str: Сгенерированная фраза.
        """
        return generate_insult_phrase(3)
