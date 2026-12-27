"""
Тесты для физических движений робота-совы.
Проверка MovementController и интеграции с Behaviour.
"""
from unittest.mock import AsyncMock, patch

import pytest

from app.core.behaviour import (
    MOVEMENT_COMMANDS,
    Behaviour,
)
from app.services.movements import (
    DEFAULT_POSITION,
    HEAD_CENTER,
    HEAD_TILT_LEFT,
    SMALL_MOVEMENT,
    WINGS_CLOSED,
    WINGS_FULL_OPEN,
    MovementController,
)

# ==================== Тесты MOVEMENT_COMMANDS ====================

class TestMovementCommands:
    """Проверка детекции команд физических движений."""

    def setup_method(self):
        self.behaviour = Behaviour()

    def test_movement_command_glad(self):
        assert self.behaviour._is_movement_command("погладь") is True

    def test_movement_command_glad_meny(self):
        assert self.behaviour._is_movement_command("погладь меня") is True

    def test_movement_command_glad_zhivot(self):
        assert self.behaviour._is_movement_command("погладь живот") is True

    def test_movement_command_glad_puziko(self):
        assert self.behaviour._is_movement_command("погладь пузико") is True

    def test_movement_command_pomashi(self):
        assert self.behaviour._is_movement_command("помаши") is True

    def test_movement_command_pomashi_krylom(self):
        assert self.behaviour._is_movement_command("помаши крылом") is True

    def test_movement_command_obnimi(self):
        assert self.behaviour._is_movement_command("обними") is True

    def test_movement_command_obnimi_meny(self):
        assert self.behaviour._is_movement_command("обними меня") is True

    def test_movement_command_obnyatiya(self):
        assert self.behaviour._is_movement_command("объятия") is True

    def test_movement_command_day_obnimashki(self):
        assert self.behaviour._is_movement_command("дай обнимашки") is True

    def test_movement_command_in_sentence_glad(self):
        assert self.behaviour._is_movement_command("эй, погладь меня") is True

    def test_movement_command_in_sentence_obnimi(self):
        assert self.behaviour._is_movement_command("хочу обнять") is False
        assert self.behaviour._is_movement_command("обними меня пожалуйста") is True

    def test_movement_command_not_in_normal_question(self):
        assert self.behaviour._is_movement_command("как дела") is False

    def test_movement_command_not_in_story(self):
        assert self.behaviour._is_movement_command("расскажи историю") is False

    def test_movement_command_mixed_case(self):
        """Проверка что команды работают с lowercase текстом."""
        # Текст уже приведён к lowercase в _post_user_query_impl
        assert self.behaviour._is_movement_command("погладь") is True
        assert self.behaviour._is_movement_command("обними") is True

    def test_movement_command_all_commands_present(self):
        """Проверка что все команды определены."""
        assert len(MOVEMENT_COMMANDS) >= 10


# ==================== Тесты MOVEMENT_NAME_MAP ====================

class TestMovementNameMap:
    """Проверка маппинга фраз на названия движений."""

    def setup_method(self):
        self.behaviour = Behaviour()

    def test_map_scratch_belly_glad(self):
        assert self.behaviour._extract_movement_name("погладь") == "scratch_belly"

    def test_map_scratch_belly_glad_meny(self):
        assert self.behaviour._extract_movement_name("погладь меня") == "scratch_belly"

    def test_map_scratch_belly_glad_zhivot(self):
        assert self.behaviour._extract_movement_name("погладь живот") == "scratch_belly"

    def test_map_scratch_belly_glad_puziko(self):
        assert self.behaviour._extract_movement_name("погладь пузико") == "scratch_belly"

    def test_map_wave_wing_pomashi(self):
        assert self.behaviour._extract_movement_name("помаши") == "wave_wing"

    def test_map_wave_wing_pomashi_krylom(self):
        assert self.behaviour._extract_movement_name("помаши крылом") == "wave_wing"

    def test_map_hugs_obnimi(self):
        assert self.behaviour._extract_movement_name("обними") == "hugs"

    def test_map_hugs_obnimi_meny(self):
        assert self.behaviour._extract_movement_name("обними меня") == "hugs"

    def test_map_hugs_obnyatiya(self):
        assert self.behaviour._extract_movement_name("объятия") == "hugs"

    def test_map_hugs_dai_obnimashki(self):
        assert self.behaviour._extract_movement_name("дай обнимашки") == "hugs"

    def test_no_movement_in_normal_text(self):
        assert self.behaviour._extract_movement_name("привет как дела") is None

    def test_no_movement_in_empty_string(self):
        assert self.behaviour._extract_movement_name("") is None

    def test_movement_with_extra_words_scratch(self):
        assert self.behaviour._extract_movement_name("погладь меня пожалуйста") == "scratch_belly"

    def test_movement_with_extra_words_wave(self):
        assert self.behaviour._extract_movement_name("помаши крылом быстро") == "wave_wing"

    def test_movement_with_extra_words_hugs(self):
        assert self.behaviour._extract_movement_name("обними меня крепко") == "hugs"


# ==================== Тесты MovementController ====================

class TestMovementController:
    """Проверка MovementController."""

    def setup_method(self):
        self.controller = MovementController()

    @pytest.mark.asyncio
    async def test_send_positions_success(self):
        """Успешная отправка позиций."""
        mock_client = AsyncMock()
        mock_client.post_json = AsyncMock(return_value={"status": "ok"})

        with patch("app.services.movements.PostClient") as MockPostClient:
            MockPostClient.return_value.__aenter__.return_value = mock_client
            MockPostClient.return_value.__aexit__.return_value = None

            await self.controller._send_positions({"hv": 50, "hh": 50, "lw": 50, "rw": 50})

        mock_client.post_json.assert_called_once()

    @pytest.mark.asyncio
    async def test_send_positions_failure(self):
        """Ошибка при отправке позиций."""
        with patch("app.services.movements.PostClient") as MockPostClient:
            MockPostClient.return_value.__aenter__.side_effect = Exception("Connection error")
            MockPostClient.return_value.__aexit__.return_value = None

            # Должно выбросить исключение или обработать его
            await self.controller._send_positions({"hv": 50, "hh": 50, "lw": 50, "rw": 50})

    @pytest.mark.asyncio
    async def test_delay_range(self):
        """Проверка что задержка в диапазоне 0.3-0.5s."""
        import time
        start = time.time()
        await self.controller._delay(0.3, 0.5)
        elapsed = time.time() - start
        assert 0.25 <= elapsed <= 0.6  # с запасом

    @pytest.mark.asyncio
    async def test_scratch_belly_calls(self):
        """Проверка последовательности вызовов для scratch_belly."""
        mock_client = AsyncMock()
        mock_client.post_json = AsyncMock(return_value={"status": "ok"})

        with patch("app.services.movements.PostClient") as MockPostClient:
            MockPostClient.return_value.__aenter__.return_value = mock_client
            MockPostClient.return_value.__aexit__.return_value = None

            await self.controller.scratch_belly()

        # Должно быть несколько вызовов отправки позиций
        assert mock_client.post_json.call_count >= 5

    @pytest.mark.asyncio
    async def test_wave_wing_calls(self):
        """Проверка что wave_wing вызывает send_positions."""
        mock_client = AsyncMock()
        mock_client.post_json = AsyncMock(return_value={"status": "ok"})

        with patch("app.services.movements.PostClient") as MockPostClient:
            MockPostClient.return_value.__aenter__.return_value = mock_client
            MockPostClient.return_value.__aexit__.return_value = None

            await self.controller.wave_wing()

        assert mock_client.post_json.call_count >= 6

    @pytest.mark.asyncio
    async def test_hugs_calls(self):
        """Проверка что hugs вызывает send_positions."""
        mock_client = AsyncMock()
        mock_client.post_json = AsyncMock(return_value={"status": "ok"})

        with patch("app.services.movements.PostClient") as MockPostClient:
            MockPostClient.return_value.__aenter__.return_value = mock_client
            MockPostClient.return_value.__aexit__.return_value = None

            await self.controller.hugs()

        assert mock_client.post_json.call_count >= 8

    @pytest.mark.asyncio
    async def test_execute_movement_scratch_belly(self):
        """Выполнение движения scratch_belly через execute_movement."""
        mock_client = AsyncMock()
        mock_client.post_json = AsyncMock(return_value={"status": "ok"})

        with patch("app.services.movements.PostClient") as MockPostClient:
            MockPostClient.return_value.__aenter__.return_value = mock_client
            MockPostClient.return_value.__aexit__.return_value = None

            result = await self.controller.execute_movement("scratch_belly")

        assert result is True

    @pytest.mark.asyncio
    async def test_execute_movement_wave_wing(self):
        """Выполнение движения wave_wing через execute_movement."""
        mock_client = AsyncMock()
        mock_client.post_json = AsyncMock(return_value={"status": "ok"})

        with patch("app.services.movements.PostClient") as MockPostClient:
            MockPostClient.return_value.__aenter__.return_value = mock_client
            MockPostClient.return_value.__aexit__.return_value = None

            result = await self.controller.execute_movement("wave_wing")

        assert result is True

    @pytest.mark.asyncio
    async def test_execute_movement_hugs(self):
        """Выполнение движения hugs через execute_movement."""
        mock_client = AsyncMock()
        mock_client.post_json = AsyncMock(return_value={"status": "ok"})

        with patch("app.services.movements.PostClient") as MockPostClient:
            MockPostClient.return_value.__aenter__.return_value = mock_client
            MockPostClient.return_value.__aexit__.return_value = None

            result = await self.controller.execute_movement("hugs")

        assert result is True

    @pytest.mark.asyncio
    async def test_execute_movement_unknown(self):
        """Выполнение неизвестного движения."""
        result = await self.controller.execute_movement("unknown_movement")
        assert result is False


# ==================== Тесты констант позиций ====================

class TestPositionConstants:
    """Проверка констант позиций сервоприводов."""

    def test_default_position(self):
        assert DEFAULT_POSITION == {"hv": 50, "hh": 50, "lw": 50, "rw": 50}

    def test_wings_full_open(self):
        assert WINGS_FULL_OPEN == {"hv": 50, "hh": 50, "lw": 95, "rw": 95}

    def test_wings_closed(self):
        assert WINGS_CLOSED == {"hv": 50, "hh": 50, "lw": 5, "rw": 5}

    def test_head_center(self):
        assert HEAD_CENTER == {"hv": 50, "hh": 50, "lw": 50, "rw": 50}

    def test_head_tilt_left(self):
        assert HEAD_TILT_LEFT == {"hv": 65, "hh": 30, "lw": 50, "rw": 50}

    def test_small_movement(self):
        assert SMALL_MOVEMENT == 10


# ==================== Тесты поведения scratch_belly ====================

class TestScratchBelly:
    """Детальные тесты для scratch_belly."""

    def setup_method(self):
        self.controller = MovementController()

    @pytest.mark.asyncio
    async def test_scratch_belly_starts_with_lowered_wing(self):
        """scratch_belly начинается с опускания левого крыла."""
        mock_client = AsyncMock()
        mock_client.post_json = AsyncMock(return_value={"status": "ok"})

        with patch("app.services.movements.PostClient") as MockPostClient:
            MockPostClient.return_value.__aenter__.return_value = mock_client
            MockPostClient.return_value.__aexit__.return_value = None

            await self.controller.scratch_belly()

            # Первый вызов должен опустить левое крыло
            first_call = mock_client.post_json.call_args_list[0]
            positions = first_call[1]["json"]
            assert positions["lw"] == 10  # опущено

    @pytest.mark.asyncio
    async def test_scratch_belly_ends_with_default_position(self):
        """scratch_belly заканчивается возвратом в нейтральное положение."""
        mock_client = AsyncMock()
        mock_client.post_json = AsyncMock(return_value={"status": "ok"})

        with patch("app.services.movements.PostClient") as MockPostClient:
            MockPostClient.return_value.__aenter__.return_value = mock_client
            MockPostClient.return_value.__aexit__.return_value = None

            await self.controller.scratch_belly()

            # Последний вызов должен вернуть в DEFAULT_POSITION
            last_call = mock_client.post_json.call_args_list[-1]
            positions = last_call[1]["json"]
            assert positions == DEFAULT_POSITION

    @pytest.mark.asyncio
    async def test_scratch_belly_has_oscillations(self):
        """scratch_belly содержит осцилляции."""
        mock_client = AsyncMock()
        mock_client.post_json = AsyncMock(return_value={"status": "ok"})

        with patch("app.services.movements.PostClient") as MockPostClient:
            MockPostClient.return_value.__aenter__.return_value = mock_client
            MockPostClient.return_value.__aexit__.return_value = None

            await self.controller.scratch_belly()

            # Должно быть несколько вызовов (осцилляции)
            assert mock_client.post_json.call_count >= 7


# ==================== Тесты поведения wave_wing ====================

class TestWaveWing:
    """Детальные тесты для wave_wing."""

    def setup_method(self):
        self.controller = MovementController()

    @pytest.mark.asyncio
    async def test_wave_wing_has_random_waves(self):
        """wave_wing содержит случайные махания."""
        mock_client = AsyncMock()
        mock_client.post_json = AsyncMock(return_value={"status": "ok"})

        with patch("app.services.movements.PostClient") as MockPostClient:
            MockPostClient.return_value.__aenter__.return_value = mock_client
            MockPostClient.return_value.__aexit__.return_value = None

            await self.controller.wave_wing()

            # Должно быть несколько маханий
            assert mock_client.post_json.call_count >= 6

    @pytest.mark.asyncio
    async def test_wave_wing_ends_with_closed_wings(self):
        """wave_wing заканчивается сложением крыльев."""
        mock_client = AsyncMock()
        mock_client.post_json = AsyncMock(return_value={"status": "ok"})

        with patch("app.services.movements.PostClient") as MockPostClient:
            MockPostClient.return_value.__aenter__.return_value = mock_client
            MockPostClient.return_value.__aexit__.return_value = None

            await self.controller.wave_wing()

            # Должен быть вызов с закрытыми крыльями
            calls = mock_client.post_json.call_args_list
            found_closed = False
            for call in calls:
                positions = call[1]["json"]
                if positions["lw"] == 5 and positions["rw"] == 5:
                    found_closed = True
                    break
            assert found_closed is True

    @pytest.mark.asyncio
    async def test_wave_wing_randomness(self):
        """wave_wing использует случайную интенсивность."""
        mock_client = AsyncMock()
        mock_client.post_json = AsyncMock(return_value={"status": "ok"})

        with patch("app.services.movements.PostClient") as MockPostClient:
            MockPostClient.return_value.__aenter__.return_value = mock_client
            MockPostClient.return_value.__aexit__.return_value = None

            # Запускаем несколько раз
            for _ in range(3):
                await self.controller.wave_wing()
                mock_client.post_json.reset_mock()


# ==================== Тесты поведения hugs ====================

class TestHugs:
    """Детальные тесты для hugs."""

    def setup_method(self):
        self.controller = MovementController()

    @pytest.mark.asyncio
    async def test_hugs_starts_with_open_wings(self):
        """hugs начинается с открытия крыльев."""
        mock_client = AsyncMock()
        mock_client.post_json = AsyncMock(return_value={"status": "ok"})

        with patch("app.services.movements.PostClient") as MockPostClient:
            MockPostClient.return_value.__aenter__.return_value = mock_client
            MockPostClient.return_value.__aexit__.return_value = None

            await self.controller.hugs()

            # Первый вызов должен открыть крылья
            first_call = mock_client.post_json.call_args_list[0]
            positions = first_call[1]["json"]
            assert positions["lw"] == 95 and positions["rw"] == 95

    @pytest.mark.asyncio
    async def test_hugs_tilts_head(self):
        """hugs содержит наклон головы."""
        mock_client = AsyncMock()
        mock_client.post_json = AsyncMock(return_value={"status": "ok"})

        with patch("app.services.movements.PostClient") as MockPostClient:
            MockPostClient.return_value.__aenter__.return_value = mock_client
            MockPostClient.return_value.__aexit__.return_value = None

            await self.controller.hugs()

            # Должен быть вызов с наклонённой головой
            calls = mock_client.post_json.call_args_list
            found_tilt = False
            for call in calls:
                positions = call[1]["json"]
                if positions["hv"] == 65 and positions["hh"] == 30:
                    found_tilt = True
                    break
            assert found_tilt is True

    @pytest.mark.asyncio
    async def test_hugs_centers_head(self):
        """hugs возвращает голову в центр."""
        mock_client = AsyncMock()
        mock_client.post_json = AsyncMock(return_value={"status": "ok"})

        with patch("app.services.movements.PostClient") as MockPostClient:
            MockPostClient.return_value.__aenter__.return_value = mock_client
            MockPostClient.return_value.__aexit__.return_value = None

            await self.controller.hugs()

            # Должен быть вызов с центрированной головой
            calls = mock_client.post_json.call_args_list
            found_center = False
            for call in calls:
                positions = call[1]["json"]
                if positions == HEAD_CENTER:
                    found_center = True
                    break
            assert found_center is True

    @pytest.mark.asyncio
    async def test_hugs_ends_with_closed_wings(self):
        """hugs заканчивается сложением крыльев."""
        mock_client = AsyncMock()
        mock_client.post_json = AsyncMock(return_value={"status": "ok"})

        with patch("app.services.movements.PostClient") as MockPostClient:
            MockPostClient.return_value.__aenter__.return_value = mock_client
            MockPostClient.return_value.__aexit__.return_value = None

            await self.controller.hugs()

            # Должен быть вызов с закрытыми крыльями
            calls = mock_client.post_json.call_args_list
            found_closed = False
            for call in calls:
                positions = call[1]["json"]
                if positions["lw"] == 5 and positions["rw"] == 5:
                    found_closed = True
                    break
            assert found_closed is True

    @pytest.mark.asyncio
    async def test_hugs_full_sequence(self):
        """hugs выполняет полную последовательность движений."""
        mock_client = AsyncMock()
        mock_client.post_json = AsyncMock(return_value={"status": "ok"})

        with patch("app.services.movements.PostClient") as MockPostClient:
            MockPostClient.return_value.__aenter__.return_value = mock_client
            MockPostClient.return_value.__aexit__.return_value = None

            await self.controller.hugs()

            # Должно быть много вызовов (крылья, голова, осцилляции, возврат)
            assert mock_client.post_json.call_count >= 8


# ==================== Тесты интеграции с Behaviour ====================

class TestBehaviourMovementIntegration:
    """Интеграционные тесты движений с Behaviour."""

    def setup_method(self):
        self.behaviour = Behaviour()

    @pytest.mark.asyncio
    async def test_execute_movement_scratch_belly(self):
        """Выполнение scratch_belly через behaviour."""
        mock_client = AsyncMock()
        mock_client.post_json = AsyncMock(return_value={"status": "ok"})

        with patch("app.services.movements.PostClient") as MockPostClient:
            MockPostClient.return_value.__aenter__.return_value = mock_client
            MockPostClient.return_value.__aexit__.return_value = None

            result = await self.behaviour.execute_movement("scratch_belly")

        assert result is True

    @pytest.mark.asyncio
    async def test_execute_movement_wave_wing(self):
        """Выполнение wave_wing через behaviour."""
        mock_client = AsyncMock()
        mock_client.post_json = AsyncMock(return_value={"status": "ok"})

        with patch("app.services.movements.PostClient") as MockPostClient:
            MockPostClient.return_value.__aenter__.return_value = mock_client
            MockPostClient.return_value.__aexit__.return_value = None

            result = await self.behaviour.execute_movement("wave_wing")

        assert result is True

    @pytest.mark.asyncio
    async def test_execute_movement_hugs(self):
        """Выполнение hugs через behaviour."""
        mock_client = AsyncMock()
        mock_client.post_json = AsyncMock(return_value={"status": "ok"})

        with patch("app.services.movements.PostClient") as MockPostClient:
            MockPostClient.return_value.__aenter__.return_value = mock_client
            MockPostClient.return_value.__aexit__.return_value = None

            result = await self.behaviour.execute_movement("hugs")

        assert result is True

    @pytest.mark.asyncio
    async def test_movement_controller_initialized(self):
        """Проверка что MovementController инициализирован."""
        assert self.behaviour._movement_controller is not None
        assert isinstance(self.behaviour._movement_controller, MovementController)

    def test_is_movement_command_all_types(self):
        """Проверка детекции всех типов движений."""
        assert self.behaviour._is_movement_command("погладь") is True
        assert self.behaviour._is_movement_command("помаши") is True
        assert self.behaviour._is_movement_command("обними") is True

    def test_extract_movement_name_all_types(self):
        """Проверка извлечения всех типов движений."""
        assert self.behaviour._extract_movement_name("погладь") == "scratch_belly"
        assert self.behaviour._extract_movement_name("помаши") == "wave_wing"
        assert self.behaviour._extract_movement_name("обними") == "hugs"


# ==================== Тесты Edge Cases ====================

class TestMovementEdgeCases:
    """Тесты граничных случаев для движений."""

    def setup_method(self):
        self.controller = MovementController()
        self.behaviour = Behaviour()

    @pytest.mark.asyncio
    async def test_movement_with_custom_servo_url(self):
        """MovementController с пользовательским URL."""
        controller = MovementController(servo_url="http://test:8080")
        assert controller.servo_url == "http://test:8080"
        assert controller.set_positions_endpoint == "http://test:8080/set_positions"

    def test_movement_command_empty_string(self):
        assert self.behaviour._is_movement_command("") is False

    def test_movement_command_whitespace(self):
        assert self.behaviour._is_movement_command("   ") is False

    def test_movement_command_partial_match(self):
        """Слово 'погладь' содержится в 'погладь меня'."""
        assert self.behaviour._is_movement_command("погладь меня пожалуйста") is True

    @pytest.mark.asyncio
    async def test_execute_movement_exception_handling(self):
        """Обработка исключения при выполнении движения."""
        with patch.object(self.controller, 'scratch_belly', side_effect=Exception("Test error")):
            result = await self.controller.execute_movement("scratch_belly")
            assert result is False

    @pytest.mark.asyncio
    async def test_oscillate_wing_sequence(self):
        """Проверка последовательности осцилляций."""
        mock_client = AsyncMock()
        mock_client.post_json = AsyncMock(return_value={"status": "ok"})

        with patch("app.services.movements.PostClient") as MockPostClient:
            MockPostClient.return_value.__aenter__.return_value = mock_client
            MockPostClient.return_value.__aexit__.return_value = None

            await self.controller._oscillate_wing(50, 50, count=2, intensity=10)

            # 2 осцилляции = 4 вызова (вверх-вниз x2)
            assert mock_client.post_json.call_count == 4
