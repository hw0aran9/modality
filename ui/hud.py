"""
Heads-Up Display — информационная панель поверх карты.
"""

from __future__ import annotations
from typing import TYPE_CHECKING

import pygame

if TYPE_CHECKING:
    from simulation.time_manager import TimeManager
    from simulation.phase_manager import PhaseManager
    from characters.manager import CharacterManager
    from ui.camera import Camera


class HUD:
    """Heads-Up Display — информационная панель поверх карты."""

    def __init__(
        self,
        time_manager: TimeManager,
        phase_manager: PhaseManager,
        character_manager: CharacterManager
    ) -> None:
        """
        Инициализация HUD.

        Args:
            time_manager: Менеджер времени
            phase_manager: Менеджер фаз симуляции
            character_manager: Менеджер персонажей
        """
        self.time_manager = time_manager
        self.phase_manager = phase_manager
        self.character_manager = character_manager
        
        # Создаём шрифты
        self.font = pygame.font.Font(None, 16)
        self.font_large = pygame.font.Font(None, 20)

    def render(self, surface: pygame.Surface, camera: Camera) -> None:
        """
        Основной метод рендеринга HUD.

        Рисует все элементы интерфейса поверх карты.

        Args:
            surface: Поверхность для рисования
            camera: Камера (для отображения информации о позиции и зуме)
        """
        self._render_time_panel(surface)
        self._render_info_panel(surface, camera)
        self._render_minimap_placeholder(surface)

    def _render_time_panel(self, surface: pygame.Surface) -> None:
        """
        Панель времени в верхнем левом углу.

        Отображает:
        - Текущее игровое время
        - Фазу симуляции
        - Скорость симуляции или статус паузы

        Args:
            surface: Поверхность для рисования
        """
        # Размеры панели
        panel_x = 10
        panel_y = 10
        panel_w = 200
        panel_h = 80
        
        # Рисуем фон панели
        self._draw_panel_bg(surface, panel_x, panel_y, panel_w, panel_h)
        
        # Строка 1: Время
        time_text = self.time_manager.game_time_formatted
        time_surface = self.font_large.render(time_text, True, (255, 255, 255))
        surface.blit(time_surface, (panel_x + 10, panel_y + 10))
        
        # Строка 2: Фаза симуляции
        phase = self.phase_manager.current_phase
        phase_text = phase.name
        
        # Цвет зависит от фазы
        if phase.name == "ACTIVE":
            phase_color = (0, 255, 0)  # зелёный
        elif phase.name == "PAUSED":
            phase_color = (255, 255, 0)  # жёлтый
        else:  # PREPARATION
            phase_color = (128, 128, 128)  # серый
        
        phase_surface = self.font.render(phase_text, True, phase_color)
        surface.blit(phase_surface, (panel_x + 10, panel_y + 35))
        
        # Строка 3: Скорость или пауза
        if self.time_manager._paused:
            speed_text = "ПАУЗА"
            speed_color = (255, 0, 0)  # красный
        else:
            speed_text = f"x{self.time_manager._speed_multiplier:.1f}"
            speed_color = (200, 200, 200)  # светло-серый
        
        speed_surface = self.font.render(speed_text, True, speed_color)
        surface.blit(speed_surface, (panel_x + 10, panel_y + 55))

    def _render_info_panel(self, surface: pygame.Surface, camera: Camera) -> None:
        """
        Информационная панель в верхнем правом углу.

        Отображает:
        - Количество живых персонажей
        - Уровень зума
        - Позицию камеры
        - Уровень детализации

        Args:
            surface: Поверхность для рисования
            camera: Камера для получения информации
        """
        # Размеры панели
        panel_w = 250
        panel_h = 100
        panel_x = surface.get_width() - panel_w - 10
        panel_y = 10
        
        # Рисуем фон панели
        self._draw_panel_bg(surface, panel_x, panel_y, panel_w, panel_h)
        
        # Подсчитываем живых персонажей
        alive_count = sum(1 for char in self.character_manager.get_all_characters() if char.is_alive)
        
        # Строка 1: Количество персонажей
        count_text = f"Персонажей: {alive_count}"
        count_surface = self.font.render(count_text, True, (255, 255, 255))
        surface.blit(count_surface, (panel_x + 10, panel_y + 10))
        
        # Строка 2: Зум
        zoom_text = f"Зум: {camera.zoom:.2f}"
        zoom_surface = self.font.render(zoom_text, True, (200, 200, 200))
        surface.blit(zoom_surface, (panel_x + 10, panel_y + 30))
        
        # Строка 3: Позиция камеры
        pos_text = f"Позиция: ({camera.x:.0f}, {camera.y:.0f})"
        pos_surface = self.font.render(pos_text, True, (200, 200, 200))
        surface.blit(pos_surface, (panel_x + 10, panel_y + 50))
        
        # Строка 4: Уровень детализации (вместо FPS)
        level_text = f"Уровень: {camera.get_zoom_level()}"
        level_surface = self.font.render(level_text, True, (200, 200, 200))
        surface.blit(level_surface, (panel_x + 10, panel_y + 70))

    def _render_minimap_placeholder(self, surface: pygame.Surface) -> None:
        """
        Заглушка миникарты в нижнем правом углу.

        Это заглушка для будущей реализации миникарты.

        Args:
            surface: Поверхность для рисования
        """
        # Размеры миникарты
        minimap_size = 150
        minimap_x = surface.get_width() - minimap_size - 10
        minimap_y = surface.get_height() - minimap_size - 10
        
        # Рисуем фон
        self._draw_panel_bg(surface, minimap_x, minimap_y, minimap_size, minimap_size)
        
        # Текст "Миникарта" по центру
        text = "Миникарта"
        text_surface = self.font.render(text, True, (128, 128, 128))
        text_rect = text_surface.get_rect(
            center=(minimap_x + minimap_size // 2, minimap_y + minimap_size // 2)
        )
        surface.blit(text_surface, text_rect)

    def _draw_panel_bg(
        self,
        surface: pygame.Surface,
        x: int,
        y: int,
        w: int,
        h: int,
        alpha: int = 160
    ) -> None:
        """
        Рисует полупрозрачный чёрный прямоугольник для фона панели.

        Args:
            surface: Поверхность для рисования
            x: X-координата левого верхнего угла
            y: Y-координата левого верхнего угла
            w: Ширина прямоугольника
            h: Высота прямоугольника
            alpha: Уровень прозрачности (0-255, по умолчанию 160)
        """
        # Создаём временную поверхность с поддержкой альфа-канала
        panel_surface = pygame.Surface((w, h), pygame.SRCALPHA)
        
        # Заполняем чёрным цветом с заданной прозрачностью
        panel_surface.fill((0, 0, 0, alpha))
        
        # Рисуем на основной поверхности
        surface.blit(panel_surface, (x, y))
