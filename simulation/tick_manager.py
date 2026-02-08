"""
Менеджер тиков симуляции.
"""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from simulation.time_manager import TimeManager
    from characters.manager import CharacterManager
    from ai.decision_engine import DecisionEngine
    from logging_.sim_logger import SimLogger
    from core.event_bus import EventBus


class TickManager:
    """Управляет порядком обработки тика (FR-0.2.2)."""
    
    def __init__(
        self,
        time_manager: TimeManager,
        character_manager: CharacterManager,
        decision_engine: DecisionEngine,
        sim_logger: SimLogger,
        event_bus: EventBus,
    ) -> None:
        """Инициализирует менеджер тиков.
        
        Args:
            time_manager: Менеджер времени.
            character_manager: Менеджер персонажей.
            decision_engine: Движок принятия решений.
            sim_logger: Логгер симуляции.
            event_bus: Шина событий.
        """
        self.time_manager = time_manager
        self.character_manager = character_manager
        self.decision_engine = decision_engine
        self.sim_logger = sim_logger
        self.event_bus = event_bus
        
        self._tick_count = 0
    
    def tick(self, real_delta: float) -> float:
        """Выполняет один тик симуляции.
        
        Порядок:
        1. time_manager.advance(real_delta) -> game_delta
        2. character_manager.update_states(game_delta) — голод, HP, стамина
        3. decision_engine.evaluate_all(game_delta) — пересчёт приоритетов
        4. decision_engine.execute_all(game_delta) — выполнение действий
        5. sim_logger.flush_tick() — запись событий
        6. event_bus.process_pending() — синхронизация
        
        Args:
            real_delta: Реальное время кадра в секундах.
            
        Returns:
            game_delta — продвижение игрового времени.
        """
        # 1. Продвинуть игровое время
        game_delta = self.time_manager.advance(real_delta)
        
        # 2. Обновить состояния персонажей (голод, HP, стамина, радиация)
        game_time = self.time_manager.game_time
        self.character_manager.update_all(game_delta, game_time)
        
        # 3. Пересчитать приоритеты и выбрать задачи
        self.decision_engine.evaluate_all(game_delta)
        
        # 4. Выполнить действия
        self.decision_engine.execute_all(game_delta)
        
        # 5. Финализировать записи лога
        self.sim_logger.flush_tick()
        
        # 6. Обработать отложенные события
        self.event_bus.process_pending()
        
        # Увеличить счётчик тиков
        self._tick_count += 1
        
        return game_delta
    
    @property
    def tick_count(self) -> int:
        """Общее количество выполненных тиков.
        
        Returns:
            Количество тиков.
        """
        return self._tick_count
