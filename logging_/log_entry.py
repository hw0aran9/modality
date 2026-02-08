"""
Запись лога симуляции.
"""
from dataclasses import dataclass
import time

from core.enums import LogEventType


@dataclass(frozen=True)
class LogEntry:
    """Запись лога симуляции (FR-0.5.2)."""
    
    game_time: float          # Игровое время (секунды)
    real_time: float          # Реальное время (timestamp)
    character_id: int | None  # ID персонажа (None для глобальных)
    character_name: str       # Имя персонажа
    event_type: LogEventType  # Тип события
    message: str              # Описание
    details: dict | None = None  # Дополнительные данные
    
    def __post_init__(self) -> None:
        """Устанавливает real_time, если не задано."""
        if self.real_time == 0.0:
            object.__setattr__(self, 'real_time', time.time())
    
    def format(self) -> str:
        """Форматирует запись для отображения.
        
        Returns:
            Отформатированная строка.
        """
        # Форматировать игровое время
        hours = int(self.game_time // 3600)
        minutes = int((self.game_time % 3600) // 60)
        seconds = int(self.game_time % 60)
        time_str = f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        
        # Форматировать сообщение
        if self.character_name:
            return f"[{time_str}] {self.character_name}: {self.message}"
        else:
            return f"[{time_str}] {self.message}"
