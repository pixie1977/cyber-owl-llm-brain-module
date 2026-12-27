"""
Модуль для получения текущего времени в текстовом виде.
"""

from langchain_core.tools import tool

from app.core.logger import get_logger
from app.utils.utils import Utils

# --- Настройка логирования ---
log = get_logger(__name__)


@tool
def time_tool(**kwargs) -> tuple[str, bool]:
    """
    Возвращает текущее время словами на русском языке.

    Вызывайте ТОЛЬКО при прямом вопросе: «который час?», «сколько времени?» и т.п.

    Args:
        **kwargs: Игнорируемые аргументы (совместимость с LangChain).

    Returns:
        tuple[str, bool]: Кортеж из текстового времени и флага завершения цепочки.
    """
    str_time = Utils.time_as_words()
    log.info("Инструмент вызван: get_current_time -> %s", str_time)
    return str_time, True
