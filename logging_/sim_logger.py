"""
Логгер событий симуляции.
"""
from __future__ import annotations
from typing import TYPE_CHECKING
from collections import deque
import time

from core.enums import LogEventType
from core.events import (
    CharacterMovedEvent, CharacterDiedEvent, CharacterStateChangedEvent,
    GoalStartedEvent, GoalCompletedEvent, GoalFailedEvent
)
from logging_.log_entry import LogEntry
from logging_.log_filter import LogFilter
from config.settings import LOG_MAX_ENTRIES, LOG_MOVEMENT_THROTTLE

if TYPE_CHECKING:
    from core.event_bus import EventBus


class SimLogger:
    """Логгер событий симуляции (FR-0.5.1, FR-0.5.3)."""
    
    def __init__(self, event_bus: EventBus, max_entries: int = LOG_MAX_ENTRIES) -> None:
        """Инициализирует логгер и подписывается на события EventBus.
        
        Args:
            event_bus: Шина событий.
            max_entries: Максимальное количество записей в логе.
        """
        self.event_bus = event_bus
        self.max_entries = max_entries
        
        # Хранилище записей (deque для эффективного добавления/удаления)
        self._entries: deque[LogEntry] = deque(maxlen=max_entries)
        
        # Throttling для частых событий
        self._last_movement_log: dict[int, float] = {}  # char_id -> timestamp
        
        # Подписаться на события
        self._subscribe_to_events()
    
    def _subscribe_to_events(self) -> None:
        """Подписывается на события EventBus."""
        self.event_bus.subscribe(CharacterMovedEvent, self._on_character_moved)
        self.event_bus.subscribe(CharacterDiedEvent, self._on_character_died)
        self.event_bus.subscribe(CharacterStateChangedEvent, self._on_state_changed)
        self.event_bus.subscribe(GoalStartedEvent, self._on_goal_started)
        self.event_bus.subscribe(GoalCompletedEvent, self._on_goal_completed)
        self.event_bus.subscribe(GoalFailedEvent, self._on_goal_failed)
    
    def log(self, entry: LogEntry) -> None:
        """Добавляет запись в лог.
        
        Args:
            entry: Запись лога.
        """
        self._entries.append(entry)
    
    def log_event(
        self, game_time: float, character_id: int | None,
        character_name: str, event_type: LogEventType, message: str,
        details: dict | None = None
    ) -> None:
        """Удобный метод для создания и добавления записи.
        
        Args:
            game_time: Игровое время.
            character_id: ID персонажа.
            character_name: Имя персонажа.
            event_type: Тип события.
            message: Сообщение.
            details: Дополнительные данные.
        """
        entry = LogEntry(
            game_time=game_time,
            real_time=time.time(),
            character_id=character_id,
            character_name=character_name,
            event_type=event_type,
            message=message,
            details=details
        )
        self.log(entry)
    
    def get_entries(
        self, limit: int = 100, offset: int = 0
    ) -> list[LogEntry]:
        """Возвращает записи лога (новые первыми).
        
        Args:
            limit: Максимальное количество записей.
            offset: Смещение от начала.
            
        Returns:
            Список записей.
        """
        # Преобразовать deque в список (новые первыми)
        entries_list = list(reversed(self._entries))
        
        # Применить offset и limit
        start = offset
        end = offset + limit
        
        return entries_list[start:end]
    
    def get_filtered(self, log_filter: LogFilter) -> list[LogEntry]:
        """Возвращает отфильтрованные записи.
        
        Args:
            log_filter: Фильтр.
            
        Returns:
            Список отфильтрованных записей (новые первыми).
        """
        filtered = [entry for entry in self._entries if log_filter.matches(entry)]
        return list(reversed(filtered))
    
    def flush_tick(self) -> None:
        """Вызывается в конце тика — финализация записей."""
        # В текущей реализации ничего не делаем
        # Можно использовать для батчинга или сброса на диск
        pass
    
    def clear(self) -> None:
        """Очищает лог."""
        self._entries.clear()
        self._last_movement_log.clear()
    
    @property
    def entry_count(self) -> int:
        """Количество записей в логе.
        
        Returns:
            Количество записей.
        """
        return len(self._entries)
    
    # Обработчики событий EventBus
    
    def _on_character_moved(self, event: CharacterMovedEvent) -> None:
        """Обработчик события перемещения персонажа.
        
        Args:
            event: Событие перемещения.
        """
        # Throttling - логировать движение не чаще раз в N секунд
        current_time = time.time()
        last_log = self._last_movement_log.get(event.character_id, 0.0)
        
        if current_time - last_log < LOG_MOVEMENT_THROTTLE:
            return  # Пропустить
        
        self._last_movement_log[event.character_id] = current_time
        
        # Получить имя персонажа (упрощённо)
        char_name = f"Character-{event.character_id}"
        
        message = f"Переместился с ({event.from_x}, {event.from_y}) в ({event.to_x}, {event.to_y})"
        
        self.log_event(
            game_time=event.timestamp,
            character_id=event.character_id,
            character_name=char_name,
            event_type=LogEventType.MOVEMENT,
            message=message
        )
    
    def _on_character_died(self, event: CharacterDiedEvent) -> None:
        """Обработчик события гибели персонажа.
        
        Args:
            event: Событие гибели.
        """
        char_name = f"Character-{event.character_id}"
        message = f"Погиб. Причина: {event.cause}" if event.cause else "Погиб"
        
        self.log_event(
            game_time=event.timestamp,
            character_id=event.character_id,
            character_name=char_name,
            event_type=LogEventType.DEATH,
            message=message
        )
    
    def _on_state_changed(self, event: CharacterStateChangedEvent) -> None:
        """Обработчик события смены состояния персонажа.
        
        Args:
            event: Событие смены состояния.
        """
        char_name = f"Character-{event.character_id}"
        message = f"Состояние изменено: {event.old_state.name} → {event.new_state.name}"
        
        self.log_event(
            game_time=event.timestamp,
            character_id=event.character_id,
            character_name=char_name,
            event_type=LogEventType.STATE_CHANGE,
            message=message
        )
    
    def _on_goal_started(self, event: GoalStartedEvent) -> None:
        """Обработчик события начала цели.
        
        Args:
            event: Событие начала цели.
        """
        char_name = f"Character-{event.character_id}"
        message = f"Начал цель: {event.goal_type}"
        
        self.log_event(
            game_time=event.timestamp,
            character_id=event.character_id,
            character_name=char_name,
            event_type=LogEventType.GOAL_STARTED,
            message=message,
            details={"goal_id": event.goal_id, "goal_type": event.goal_type}
        )
    
    def _on_goal_completed(self, event: GoalCompletedEvent) -> None:
        """Обработчик события завершения цели.
        
        Args:
            event: Событие завершения цели.
        """
        char_name = f"Character-{event.character_id}"
        message = f"Завершил цель: {event.goal_type}"
        
        self.log_event(
            game_time=event.timestamp,
            character_id=event.character_id,
            character_name=char_name,
            event_type=LogEventType.GOAL_COMPLETED,
            message=message,
            details={"goal_id": event.goal_id, "goal_type": event.goal_type}
        )
    
    def _on_goal_failed(self, event: GoalFailedEvent) -> None:
        """Обработчик события провала цели.
        
        Args:
            event: Событие провала цели.
        """
        char_name = f"Character-{event.character_id}"
        message = f"Провалил цель: {event.goal_type}"
        if event.reason:
            message += f" ({event.reason})"
        
        self.log_event(
            game_time=event.timestamp,
            character_id=event.character_id,
            character_name=char_name,
            event_type=LogEventType.GOAL_FAILED,
            message=message,
            details={"goal_id": event.goal_id, "goal_type": event.goal_type, "reason": event.reason}
        )
