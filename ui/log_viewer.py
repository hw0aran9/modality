"""
Панель просмотра логов в UI.
"""
from __future__ import annotations
from typing import TYPE_CHECKING
import pygame

from core.enums import LogEventType
from logging_.log_filter import LogFilter

if TYPE_CHECKING:
    from logging_.sim_logger import SimLogger


class LogViewer:
    """Панель просмотра логов в UI."""
    
    # Цвета для разных типов событий
    EVENT_COLORS = {
        LogEventType.DEATH: (255, 50, 50),           # Красный
        LogEventType.COMBAT: (255, 150, 50),         # Оранжевый
        LogEventType.GOAL_COMPLETED: (50, 255, 50),  # Зелёный
        LogEventType.GOAL_FAILED: (255, 100, 100),   # Светло-красный
        LogEventType.MOVEMENT: (150, 150, 150),      # Серый
        LogEventType.TRADE: (255, 255, 50),          # Жёлтый
        LogEventType.DISCOVERY: (100, 200, 255),     # Голубой
        LogEventType.STATE_CHANGE: (200, 200, 200),  # Светло-серый
        LogEventType.GOAL_STARTED: (150, 255, 150),  # Светло-зелёный
        LogEventType.SPAWN: (255, 200, 100),         # Светло-оранжевый
    }
    
    def __init__(self, sim_logger: SimLogger) -> None:
        """Инициализирует панель логов.
        
        Args:
            sim_logger: Логгер симуляции.
        """
        self.sim_logger = sim_logger
        
        # Состояние
        self.visible = False
        self._scroll_offset = 0
        self._filter = LogFilter()
        
        # Шрифт
        try:
            self._font = pygame.font.SysFont("monospace", 12)
        except:
            self._font = pygame.font.Font(None, 12)
        
        # Параметры отображения
        self.panel_height = 200
        self.line_height = 16
        self.padding = 5
    
    def toggle(self) -> None:
        """Переключить видимость."""
        self.visible = not self.visible
    
    def render(self, surface: pygame.Surface) -> None:
        """Рендеринг панели логов.
        
        Расположение: нижняя часть экрана, высота ~200px.
        Полупрозрачный фон.
        Записи лога с цветовой кодировкой по типу.
        
        Args:
            surface: Поверхность для рендеринга.
        """
        if not self.visible:
            return
        
        screen_width = surface.get_width()
        screen_height = surface.get_height()
        
        # Позиция панели (внизу экрана)
        panel_y = screen_height - self.panel_height
        
        # Полупрозрачный фон
        panel_surface = pygame.Surface((screen_width, self.panel_height))
        panel_surface.set_alpha(220)
        panel_surface.fill((20, 20, 30))
        surface.blit(panel_surface, (0, panel_y))
        
        # Заголовок
        title_text = self._font.render(
            f"Лог симуляции ({self.sim_logger.entry_count} записей) - [L] закрыть, [↑↓] прокрутка",
            True, (255, 255, 255)
        )
        surface.blit(title_text, (self.padding, panel_y + self.padding))
        
        # Получить записи лога
        entries = self.sim_logger.get_filtered(self._filter) if self._filter else \
                  self.sim_logger.get_entries(limit=100)
        
        # Вычислить количество видимых строк
        visible_lines = (self.panel_height - 30) // self.line_height
        
        # Отрисовать записи
        y_offset = panel_y + 25
        for i in range(self._scroll_offset, min(self._scroll_offset + visible_lines, len(entries))):
            entry = entries[i]
            
            # Цвет в зависимости от типа события
            color = self.EVENT_COLORS.get(entry.event_type, (255, 255, 255))
            
            # Форматировать запись
            text = entry.format()
            
            # Обрезать слишком длинный текст
            max_chars = screen_width // 7
            if len(text) > max_chars:
                text = text[:max_chars - 3] + "..."
            
            # Отрисовать
            log_text = self._font.render(text, True, color)
            surface.blit(log_text, (self.padding, y_offset))
            
            y_offset += self.line_height
    
    def scroll_up(self) -> None:
        """Прокрутить вверх."""
        self._scroll_offset = max(0, self._scroll_offset - 1)
    
    def scroll_down(self) -> None:
        """Прокрутить вниз."""
        entries = self.sim_logger.get_entries(limit=1000)
        max_offset = max(0, len(entries) - 10)
        self._scroll_offset = min(max_offset, self._scroll_offset + 1)
    
    def set_character_filter(self, char_id: int | None) -> None:
        """Фильтр по персонажу.
        
        Args:
            char_id: ID персонажа или None для сброса.
        """
        self._filter.character_id = char_id
    
    def set_type_filter(self, event_types: set[LogEventType] | None) -> None:
        """Фильтр по типу события.
        
        Args:
            event_types: Набор типов событий или None для сброса.
        """
        self._filter.event_types = event_types
    
    def clear_filters(self) -> None:
        """Очистить все фильтры."""
        self._filter = LogFilter()
