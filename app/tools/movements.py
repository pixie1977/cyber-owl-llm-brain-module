"""
Контроллер физических движений для робота-совы.
Поддерживает команды почесать живот, помахать крылом и обняться.
"""
import asyncio
import random
from typing import Dict, Optional

from app.config.config import SERVO_URL
from app.core.logger import get_logger
from app.integration.client import PostClient

# --- Константы позиций сервоприводов ---
# hv = head vertical, hh = head horizontal, lw = left wing, rw = right wing
DEFAULT_POSITION = {"hv": 50, "hh": 50, "lw": 50, "rw": 50}
WINGS_FULL_OPEN = {"hv": 50, "hh": 50, "lw": 95, "rw": 95}
WINGS_HALF_OPEN = {"hv": 50, "hh": 50, "lw": 70, "rw": 70}
WINGS_CLOSED = {"hv": 50, "hh": 50, "lw": 5, "rw": 5}
HEAD_CENTER = {"hv": 50, "hh": 50, "lw": 50, "rw": 50}
HEAD_TILT_LEFT = {"hv": 65, "hh": 30, "lw": 50, "rw": 50}
HEAD_TILT_RIGHT = {"hv": 35, "hh": 70, "lw": 50, "rw": 50}

# Малые движения для "прикосновений" (10% от полного диапазона)
SMALL_MOVEMENT = 10

log = get_logger(__name__)


class MovementController:
    """Контроллер физических движений через сервоприводы."""

    def __init__(self, servo_url: Optional[str] = None):
        self.servo_url = servo_url or SERVO_URL
        self.set_positions_endpoint = f"{self.servo_url}/set_positions"

    async def _send_positions(self, positions: Dict[str, int]) -> None:
        """Отправить позиции сервоприводов."""
        try:
            async with PostClient(self.set_positions_endpoint) as client:
                result = await client.post_json(json=positions)
            log.debug("Отправлены позиции сервоприводов: %s -> %s", self.set_positions_endpoint, result)
        except Exception as e:
            log.error("Ошибка при отправке позиций сервоприводов: %s", e)

    async def _delay(self, min_delay: float = 0.3, max_delay: float = 0.5) -> None:
        """Случайная задержка между движениями (0.3-0.5s)."""
        await asyncio.sleep(random.uniform(min_delay, max_delay))

    async def _oscillate_wing(self, from_pos: int, to_pos: int, count: int, intensity: int = 10) -> None:
        """Выполнить осцилляции крыла заданное количество раз."""
        step = intensity  # шаг в градусах (10% от полного диапазона)
        for _ in range(count):
            # Двигаем вверх
            pos = {"hv": 50, "hh": 50, "lw": from_pos + step, "rw": 50}
            await self._send_positions(pos)
            await self._delay()
            # Двигаем вниз
            pos = {"hv": 50, "hh": 50, "lw": from_pos - step, "rw": 50}
            await self._send_positions(pos)
            await self._delay()

    async def scratch_belly(self) -> None:
        """
        Почесать живот:
        1. Опустить левое крыло
        2. 3 осцилляции при 10% интенсивности
        3. Полностью открыть левое крыло
        """
        log.info("Выполнение движения: почесать живот")

        # Шаг 1: Опустить левое крыло
        await self._send_positions({"hv": 50, "hh": 50, "lw": 10, "rw": 50})
        await self._delay()

        # Шаг 2: 3 осцилляции при 10% интенсивности
        await self._oscillate_wing(from_pos=50, to_pos=10, count=3, intensity=10)

        # Шаг 3: Полностью открыть левое крыло
        await self._send_positions({"hv": 50, "hh": 50, "lw": 95, "rw": 50})
        await self._delay()

        # Вернуть в нейтральное положение
        await self._send_positions(DEFAULT_POSITION)
        log.info("Движение 'почесать живот' выполнено")

    async def wave_wing(self) -> None:
        """
        Помахать крылом:
        1. Случайное махание крылом (несколько движений вверх-вниз)
        2. Сложить крылья
        """
        log.info("Выполнение движения: помахать крылом")

        # Шаг 1: Случайное махание (3-5 движений)
        wave_count = random.randint(3, 5)
        for _ in range(wave_count):
            # Случайная интенсивность махания
            intensity = random.randint(20, 40)
            pos = {"hv": 50, "hh": 50, "lw": 50 + intensity, "rw": 50}
            await self._send_positions(pos)
            await self._delay()
            pos = {"hv": 50, "hh": 50, "lw": 50 - intensity, "rw": 50}
            await self._send_positions(pos)
            await self._delay()

        # Шаг 2: Сложить крылья
        await self._send_positions(WINGS_CLOSED)
        await self._delay()

        # Вернуть в нейтральное положение
        await self._send_positions(DEFAULT_POSITION)
        log.info("Движение 'помахать крылом' выполнено")

    async def hugs(self) -> None:
        """
        Обняться:
        1. Открыть крылья
        2. Наклонить голову
        3. Помахать 2 раза при 10% интенсивности
        4. Вернуть голову в центр
        5. Сложить крылья
        """
        log.info("Выполнение движения: обняться")

        # Шаг 1: Открыть крылья
        await self._send_positions(WINGS_FULL_OPEN)
        await self._delay()

        # Шаг 2: Наклонить голову
        await self._send_positions(HEAD_TILT_LEFT)
        await self._delay()

        # Шаг 3: Помахать 2 раза при 10% интенсивности
        await self._oscillate_wing(from_pos=50, to_pos=50, count=2, intensity=10)

        # Шаг 4: Вернуть голову в центр
        await self._send_positions(HEAD_CENTER)
        await self._delay()

        # Шаг 5: Сложить крылья
        await self._send_positions(WINGS_CLOSED)
        await self._delay()

        # Вернуть в нейтральное положение
        await self._send_positions(DEFAULT_POSITION)
        log.info("Движение 'обняться' выполнено")

    async def execute_movement(self, movement_name: str) -> bool:
        """
        Выполнить движение по названию.

        Args:
            movement_name: Название движения ('scratch_belly', 'wave_wing', 'hugs')

        Returns:
            True, если движение выполнено успешно
        """
        movements = {
            "scratch_belly": self.scratch_belly,
            "wave_wing": self.wave_wing,
            "hugs": self.hugs,
        }

        movement_func = movements.get(movement_name)
        if not movement_func:
            log.warning("Неизвестное движение: %s", movement_name)
            return False

        try:
            await movement_func()
            return True
        except Exception as e:
            log.error("Ошибка при выполнении движения '%s': %s", movement_name, e)
            return False
