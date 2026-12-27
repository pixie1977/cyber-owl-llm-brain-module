"""
Конфигурационный файл приложения STT.
Загружает переменные окружения и устанавливает значения по умолчанию.
"""

import os

from dotenv import load_dotenv


def _parse_bool(value: str) -> bool:
    """Преобразует строковое представление булева значения в bool."""
    return value.strip().lower() in ("true", "1", "yes", "on")


# Определяем текущую директорию
CURRENT_DIRECTORY = os.path.dirname(os.path.abspath(__file__))

# Загружаем .env файл
load_dotenv()


# Проверка обязательной переменной
MBB_USE_TORCH_MODEL_MANAGER_STR = os.getenv("MBB_USE_TORCH_MODEL_MANAGER_STR")
if not MBB_USE_TORCH_MODEL_MANAGER_STR:
    raise ValueError("Не задан MBB_USE_TORCH_MODEL_MANAGER_STR в .env")

MBB_USE_TORCH_MODEL_MANAGER_STR = _parse_bool(MBB_USE_TORCH_MODEL_MANAGER_STR)

# Настройки сервера
MBB_PORT = os.getenv("MBB_PORT")
if not MBB_PORT:
    raise ValueError("Не задан MBB_PORT в .env")
MBB_PORT = int(MBB_PORT)

MBB_HOST = os.getenv("MBB_HOST")
if not MBB_HOST:
    raise ValueError("Не задан MBB_HOST в .env")

MBB_LOG_LEVEL = os.getenv("MBB_LOG_LEVEL")
if not MBB_LOG_LEVEL:
    raise ValueError("Не задан MBB_LOG_LEVEL в .env")

MBB_URL_TO_TEXT_TRANSMIT = os.getenv("MBB_URL_TO_TEXT_TRANSMIT")

MBB_LOGS_DIR = os.getenv("MBB_LOGS_DIR")

MBB_DOC_ROOT = os.getenv("MBB_DOC_ROOT")

MBB_OLLAMA_MODEL_NAME = os.getenv("MBB_OLLAMA_MODEL_NAME")

MBB_PRINT_THINKING_LOG = os.environ.get('MBB_PRINT_THINKING_LOG')
if not MBB_PRINT_THINKING_LOG:
    MBB_PRINT_THINKING_LOG = False
else:
    MBB_PRINT_THINKING_LOG = _parse_bool(MBB_PRINT_THINKING_LOG)

TTS_URL = os.getenv("TTS_URL")
if not TTS_URL:
    raise ValueError("Не задан TTS_URL в .env")

TTS_STOP_URL = os.getenv("TTS_STOP_URL")
if not TTS_STOP_URL:
    raise ValueError("Не задан TTS_STOP_URL в .env")

SERVO_URL = os.getenv("SERVO_URL")
if not SERVO_URL:
    raise ValueError("Не задан SERVO_URL в .env")

FACE_URL = os.getenv("FACE_URL")
if not FACE_URL:
    raise ValueError("Не задан FACE_URL в .env")
