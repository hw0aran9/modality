"""
Фильтр для записей лога.
"""
from dataclasses import dataclass

from core.enums import LogEventType
from logging_.log_entry import LogEntry


@dataclass
class LogFilter:
    """Фильтр для записей лога (FR-0.5.5)."""
    
    event_types: set[LogEventType] | None = None  # Фильтр по типу
    character_id: int | None = None               # Фильтр по персонажу
    time_from: float | None = None                # Фильтр по времени (от)
    time_to: float | None = None                  # Фильтр по времени (до)
    search_text: str | None = None                # Поиск по тексту
    
    def matches(self, entry: LogEntry) -> bool:
        """Проверяет, соответствует ли запись фильтру.
        
        Args:
            entry: Запись лога.
            
        Returns:
            True, если запись соответствует фильтру.
        """
        # Фильтр по типу события
        if self.event_types is not None:
            if entry.event_type not in self.event_types:
                return False
        
        # Фильтр по персонажу
        if self.character_id is not None:
            if entry.character_id != self.character_id:
                return False
        
        # Фильтр по времени (от)
        if self.time_from is not None:
            if entry.game_time < self.time_from:
                return False
        
        # Фильтр по времени (до)
        if self.time_to is not None:
            if entry.game_time > self.time_to:
                return False
        
        # Поиск по тексту
        if self.search_text is not None:
            search_lower = self.search_text.lower()
            if search_lower not in entry.message.lower() and \
               search_lower not in entry.character_name.lower():
                return False
        
        return True
