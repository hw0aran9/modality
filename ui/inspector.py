"""Инспектор персонажа — боковая панель с детальной информацией."""
from __future__ import annotations
from typing import TYPE_CHECKING

import pygame

if TYPE_CHECKING:
    from characters.manager import CharacterManager
    from characters.character import Character
    from characters.stalker import Stalker
    from characters.mutant import Mutant

# Константы панели
PANEL_WIDTH: int = 280
PANEL_BG_COLOR: tuple[int, int, int] = (20, 20, 30)
PANEL_BG_ALPHA: int = 220
HEADER_COLOR: tuple[int, int, int] = (200, 200, 255)
LABEL_COLOR: tuple[int, int, int] = (170, 170, 170)
VALUE_COLOR: tuple[int, int, int] = (255, 255, 255)
HP_BAR_GREEN: tuple[int, int, int] = (0, 200, 0)
HP_BAR_RED: tuple[int, int, int] = (200, 0, 0)
HP_BAR_BG: tuple[int, int, int] = (60, 60, 60)


class CharacterInspector:
    """Боковая панель с детальной информацией о выбранном персонаже."""

    def __init__(self, character_manager: CharacterManager) -> None:
        """Инициализирует инспектор персонажа.

        Args:
            character_manager: Менеджер персонажей для получения данных.
        """
        self.character_manager = character_manager
        
        # Шрифты
        self.font = pygame.font.Font(None, 14)
        self.font_header = pygame.font.Font(None, 18)
        self.font_small = pygame.font.Font(None, 12)
        
        # Состояние
        self.visible: bool = False
        self._character_id: int | None = None

    def show(self, character_id: int) -> None:
        """Показать панель для персонажа.

        Args:
            character_id: ID персонажа для отображения.
        """
        self.visible = True
        self._character_id = character_id

    def hide(self) -> None:
        """Скрыть панель."""
        self.visible = False
        self._character_id = None

    def toggle(self) -> None:
        """Переключить видимость панели."""
        if self.visible:
            self.hide()
        else:
            # Если есть выбранный персонаж, показываем его
            if self._character_id is not None:
                self.visible = True

    def render(self, surface: pygame.Surface) -> None:
        """Отрисовать панель инспектора.

        Args:
            surface: Поверхность для рендеринга.
        """
        if not self.visible or self._character_id is None:
            return

        # Получить персонажа
        character = self.character_manager.get(self._character_id)
        if character is None:
            # Персонаж не найден — скрыть панель
            self.hide()
            return

        # Нарисовать фон панели
        self._render_panel_bg(surface)

        # Начальная позиция для текста
        y_offset = 10

        # Общая информация
        y_offset = self._render_common(surface, character, y_offset)

        # Специфичная информация в зависимости от типа
        from characters.stalker import Stalker
        from characters.mutant import Mutant

        if isinstance(character, Stalker):
            y_offset = self._render_stalker(surface, character, y_offset)
        elif isinstance(character, Mutant):
            y_offset = self._render_mutant(surface, character, y_offset)
        
        # Отрисовать текущие цели (для всех персонажей)
        y_offset = self._render_goals(surface, character, y_offset)

    def _render_panel_bg(self, surface: pygame.Surface) -> None:
        """Отрисовать полупрозрачный фон панели.

        Args:
            surface: Поверхность для рендеринга.
        """
        panel_rect = pygame.Rect(
            surface.get_width() - PANEL_WIDTH,
            0,
            PANEL_WIDTH,
            surface.get_height()
        )
        
        # Создать полупрозрачную поверхность
        panel_surface = pygame.Surface((PANEL_WIDTH, surface.get_height()))
        panel_surface.set_alpha(PANEL_BG_ALPHA)
        panel_surface.fill(PANEL_BG_COLOR)
        
        surface.blit(panel_surface, panel_rect.topleft)

    def _render_common(self, surface: pygame.Surface, character: Character, y_offset: int) -> int:
        """Отрисовать общую информацию о персонаже.

        Args:
            surface: Поверхность для рендеринга.
            character: Персонаж для отображения.
            y_offset: Текущая позиция Y.

        Returns:
            Новая позиция Y после отрисовки.
        """
        x_base = surface.get_width() - PANEL_WIDTH + 10

        # Имя (крупный шрифт)
        y_offset = self._draw_text(surface, character.name, x_base, y_offset, HEADER_COLOR, self.font_header)
        
        # ID
        y_offset = self._draw_text(surface, f"ID: {character.id}", x_base, y_offset, LABEL_COLOR)
        
        # Состояние
        y_offset = self._draw_text(surface, f"Состояние: {character.state.value}", x_base, y_offset, VALUE_COLOR)
        
        # Позиция
        y_offset = self._draw_text(surface, f"Позиция: ({character.x:.1f}, {character.y:.1f})", x_base, y_offset, VALUE_COLOR)
        
        # HP бар
        y_offset += 5
        y_offset = self._draw_hp_bar(surface, x_base, y_offset, PANEL_WIDTH - 20, character.current_hp, character.max_hp)
        
        # HP текст
        y_offset = self._draw_text(surface, f"HP: {character.current_hp:.1f} / {character.max_hp:.1f}", x_base, y_offset, VALUE_COLOR)
        
        # Разделитель
        y_offset = self._draw_separator(surface, y_offset)
        
        # Характеристики
        y_offset = self._draw_text(surface, "ХАРАКТЕРИСТИКИ", x_base, y_offset, HEADER_COLOR, self.font_small)
        y_offset = self._draw_text(surface, f"Сила: {character.strength}", x_base, y_offset, VALUE_COLOR)
        y_offset = self._draw_text(surface, f"Выносливость: {character.endurance}", x_base, y_offset, VALUE_COLOR)
        y_offset = self._draw_text(surface, f"Ловкость: {character.agility}", x_base, y_offset, VALUE_COLOR)
        
        # Разделитель
        y_offset = self._draw_separator(surface, y_offset)
        
        # Свойства
        y_offset = self._draw_text(surface, "СВОЙСТВА", x_base, y_offset, HEADER_COLOR, self.font_small)
        y_offset = self._draw_text(surface, f"Голод: {character.current_hunger:.1f}", x_base, y_offset, VALUE_COLOR)
        y_offset = self._draw_text(surface, f"Стамина: {character.current_stamina:.1f}", x_base, y_offset, VALUE_COLOR)
        y_offset = self._draw_text(surface, f"Скорость: {character.base_movement_speed:.2f}", x_base, y_offset, VALUE_COLOR)
        
        # Разделитель
        y_offset = self._draw_separator(surface, y_offset)
        
        # Сопротивления
        y_offset = self._draw_text(surface, "СОПРОТИВЛЕНИЯ", x_base, y_offset, HEADER_COLOR, self.font_small)
        for damage_type, value in character.resistances.items():
            y_offset = self._draw_text(surface, f"{damage_type.value}: {value:.1f}%", x_base, y_offset, VALUE_COLOR, self.font_small)
        
        return y_offset

    def _render_stalker(self, surface: pygame.Surface, stalker: Stalker, y_offset: int) -> int:
        """Отрисовать информацию о сталкере.

        Args:
            surface: Поверхность для рендеринга.
            stalker: Сталкер для отображения.
            y_offset: Текущая позиция Y.

        Returns:
            Новая позиция Y после отрисовки.
        """
        x_base = surface.get_width() - PANEL_WIDTH + 10

        # Разделитель
        y_offset = self._draw_separator(surface, y_offset)
        
        # Заголовок
        y_offset = self._draw_text(surface, "СТАЛКЕР", x_base, y_offset, HEADER_COLOR, self.font_header)
        
        # Группировка
        y_offset = self._draw_text(surface, f"Группировка: {stalker.faction}", x_base, y_offset, VALUE_COLOR)
        
        # Звание
        y_offset = self._draw_text(surface, f"Звание: {stalker.rank_title}", x_base, y_offset, VALUE_COLOR)
        
        # Карма
        y_offset = self._draw_text(surface, f"Карма: {stalker.karma}", x_base, y_offset, VALUE_COLOR)
        
        # Интеллект и пси-выносливость
        y_offset = self._draw_text(surface, f"Интеллект: {stalker.intellect}", x_base, y_offset, VALUE_COLOR)
        y_offset = self._draw_text(surface, f"Пси-выносливость: {stalker.psi_endurance}", x_base, y_offset, VALUE_COLOR)
        
        # Удача и восприятие
        y_offset = self._draw_text(surface, f"Удача: {stalker.luck}", x_base, y_offset, VALUE_COLOR)
        y_offset = self._draw_text(surface, f"Восприятие: {stalker.perception}", x_base, y_offset, VALUE_COLOR)
        
        # Пси-здоровье
        y_offset = self._draw_text(surface, f"Пси-здоровье: {stalker.psi_health:.1f}", x_base, y_offset, VALUE_COLOR)
        
        # Мораль
        y_offset = self._draw_text(surface, f"Мораль: {stalker.morale:.1f}", x_base, y_offset, VALUE_COLOR)
        
        # Броня
        y_offset = self._draw_text(surface, f"Броня: {stalker.armor:.1f}", x_base, y_offset, VALUE_COLOR)
        
        # Интоксикация
        y_offset = self._draw_text(surface, f"Интоксикация: {stalker.intoxication:.1f}", x_base, y_offset, VALUE_COLOR)
        
        # Меткость
        y_offset = self._draw_text(surface, f"Меткость: {stalker.accuracy:.2f}", x_base, y_offset, VALUE_COLOR)
        
        # Обзор
        y_offset = self._draw_text(surface, f"Обзор: {stalker.view_range:.1f}", x_base, y_offset, VALUE_COLOR)
        
        # Репутация
        y_offset = self._draw_text(surface, f"Репутация: {stalker.reputation:.1f}", x_base, y_offset, VALUE_COLOR)
        
        return y_offset

    def _render_mutant(self, surface: pygame.Surface, mutant: Mutant, y_offset: int) -> int:
        """Отрисовать информацию о мутанте.

        Args:
            surface: Поверхность для рендеринга.
            mutant: Мутант для отображения.
            y_offset: Текущая позиция Y.

        Returns:
            Новая позиция Y после отрисовки.
        """
        x_base = surface.get_width() - PANEL_WIDTH + 10

        # Разделитель
        y_offset = self._draw_separator(surface, y_offset)
        
        # Заголовок
        y_offset = self._draw_text(surface, "МУТАНТ", x_base, y_offset, HEADER_COLOR, self.font_header)
        
        # Вид
        y_offset = self._draw_text(surface, f"Вид: {mutant.species.value}", x_base, y_offset, VALUE_COLOR)
        
        # Род
        y_offset = self._draw_text(surface, f"Род: {mutant.genus.value}", x_base, y_offset, VALUE_COLOR)
        
        # Масса
        y_offset = self._draw_text(surface, f"Масса: {mutant.mass:.1f} кг", x_base, y_offset, VALUE_COLOR)
        
        return y_offset

    def _draw_text(self, surface: pygame.Surface, text: str, x: int, y: int, 
                   color: tuple[int, int, int], font: pygame.font.Font | None = None) -> int:
        """Отрисовать текст и вернуть новую позицию Y.

        Args:
            surface: Поверхность для рендеринга.
            text: Текст для отрисовки.
            x: Позиция X.
            y: Позиция Y.
            color: Цвет текста.
            font: Шрифт (по умолчанию self.font).

        Returns:
            Новая позиция Y (y + высота строки + отступ).
        """
        if font is None:
            font = self.font
        
        text_surface = font.render(text, True, color)
        surface.blit(text_surface, (x, y))
        
        return y + text_surface.get_height() + 2

    def _draw_hp_bar(self, surface: pygame.Surface, x: int, y: int, width: int, 
                     current: float, maximum: float) -> int:
        """Отрисовать полоску HP.

        Args:
            surface: Поверхность для рендеринга.
            x: Позиция X.
            y: Позиция Y.
            width: Ширина полоски.
            current: Текущее HP.
            maximum: Максимальное HP.

        Returns:
            Новая позиция Y (y + высота полоски + отступ).
        """
        bar_height = 16
        
        # Фон
        bg_rect = pygame.Rect(x, y, width, bar_height)
        pygame.draw.rect(surface, HP_BAR_BG, bg_rect)
        
        # Заполнение
        if maximum > 0:
            fill_width = int(width * (current / maximum))
            fill_rect = pygame.Rect(x, y, fill_width, bar_height)
            
            # Цвет зависит от процента HP
            hp_percent = current / maximum
            bar_color = HP_BAR_GREEN if hp_percent > 0.5 else HP_BAR_RED
            
            pygame.draw.rect(surface, bar_color, fill_rect)
        
        # Рамка
        pygame.draw.rect(surface, VALUE_COLOR, bg_rect, 1)
        
        return y + bar_height + 5

    def _draw_separator(self, surface: pygame.Surface, y: int) -> int:
        """Отрисовать горизонтальную линию-разделитель.

        Args:
            surface: Поверхность для рендеринга.
            y: Позиция Y.

        Returns:
            Новая позиция Y (y + отступ).
        """
        x_start = surface.get_width() - PANEL_WIDTH + 10
        x_end = surface.get_width() - 10
        
        y += 5
        pygame.draw.line(surface, LABEL_COLOR, (x_start, y), (x_end, y), 1)
        
        return y + 8
    
    def _render_goals(self, surface: pygame.Surface, character: Character, y_offset: int) -> int:
        """Отрисовать информацию о текущих целях персонажа.
        
        Args:
            surface: Поверхность для рендеринга.
            character: Персонаж.
            y_offset: Текущая позиция Y.
            
        Returns:
            Новая позиция Y после отрисовки.
        """
        x_base = surface.get_width() - PANEL_WIDTH + 10
        
        # Разделитель
        y_offset = self._draw_separator(surface, y_offset)
        
        # Заголовок
        y_offset = self._draw_text(surface, "ТЕКУЩАЯ ЦЕЛЬ", x_base, y_offset, HEADER_COLOR, self.font_small)
        
        # Получить информацию о цели
        goal_info = character.get_current_goal_info()
        
        if goal_info is None:
            y_offset = self._draw_text(surface, "Нет активной цели", x_base, y_offset, LABEL_COLOR, self.font_small)
        else:
            y_offset = self._draw_text(surface, f"Цель: {goal_info['active_goal']}", x_base, y_offset, VALUE_COLOR, self.font_small)
            y_offset = self._draw_text(surface, f"Тип: {goal_info['goal_type']}", x_base, y_offset, VALUE_COLOR, self.font_small)
            y_offset = self._draw_text(surface, f"Статус: {goal_info['goal_status']}", x_base, y_offset, VALUE_COLOR, self.font_small)
            
            if goal_info['current_task'] != "None":
                y_offset = self._draw_text(surface, f"Задача: {goal_info['current_task']}", x_base, y_offset, VALUE_COLOR, self.font_small)
            
            if goal_info['target'] != "None":
                y_offset = self._draw_text(surface, f"Цель: {goal_info['target']}", x_base, y_offset, VALUE_COLOR, self.font_small)
        
        return y_offset
