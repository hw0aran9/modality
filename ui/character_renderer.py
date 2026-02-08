"""
Рендерер персонажей на карте.
"""

from __future__ import annotations
from collections import defaultdict
import math
from typing import TYPE_CHECKING

import pygame

from characters.stalker import Stalker
from characters.mutant import Mutant

if TYPE_CHECKING:
    from characters.manager import CharacterManager
    from ui.camera import Camera


# Цвета сталкеров по группировкам (можно расширять)
STALKER_COLORS: dict[str, tuple[int, int, int]] = {
    "loner": (255, 255, 0),       # жёлтый — одиночки
    "military": (0, 128, 0),      # зелёный — военные
    "duty": (178, 34, 34),        # тёмно-красный — Долг
    "freedom": (0, 200, 0),       # ярко-зелёный — Свобода
    "bandit": (128, 128, 128),    # серый — бандиты
    "monolith": (138, 43, 226),   # фиолетовый — Монолит
    "ecologist": (0, 191, 255),   # голубой — учёные
    "mercenary": (255, 165, 0),   # оранжевый — наёмники
    "default": (255, 255, 255),   # белый — по умолчанию
}

# Цвета мутантов по роду
MUTANT_COLORS: dict[str, tuple[int, int, int]] = {
    "canine": (139, 69, 19),      # коричневый — псовые
    "ungulate": (160, 82, 45),    # сиена — копытные
    "humanoid": (75, 0, 130),     # индиго — гуманоиды
    "psi_creature": (148, 0, 211),# фиолетовый — пси-существа
    "rodent": (105, 105, 105),    # серый — грызуны
    "default": (200, 100, 100),   # розоватый — по умолчанию
}

# Цвет выделенного персонажа
SELECTED_COLOR: tuple[int, int, int] = (255, 255, 255)  # белый


class CharacterRenderer:
    """Рендерер персонажей на карте."""

    def __init__(self, character_manager: CharacterManager) -> None:
        """
        Инициализация рендерера персонажей.

        Args:
            character_manager: Менеджер персонажей
        """
        self.character_manager = character_manager
        self.selected_character_id: int | None = None
        
        # Создаём шрифт для имён персонажей
        self._font = pygame.font.Font(None, 14)

    def render(self, surface: pygame.Surface, camera: Camera) -> None:
        """
        Основной метод рендеринга персонажей.

        Выбирает стратегию рендеринга в зависимости от уровня зума:
        - zoom_level 0 (zoom >= 4.0): индивидуальный рендеринг
        - zoom_level 1 (0.1 <= zoom < 4.0): кластеризация 100x100
        - zoom_level 2 (zoom < 0.1): кластеризация 1000x1000

        Args:
            surface: Поверхность для рисования
            camera: Камера для преобразования координат
        """
        zoom_level = camera.get_zoom_level()
        
        if zoom_level == 0:
            # Максимальная детализация — рисуем каждого персонажа
            self._render_individual(surface, camera)
        elif zoom_level == 1:
            # Средняя детализация — кластеризация 100x100
            self._render_clusters(surface, camera, cell_size=100)
        else:
            # Минимальная детализация — кластеризация 1000x1000
            self._render_clusters(surface, camera, cell_size=1000)

    def _render_individual(self, surface: pygame.Surface, camera: Camera) -> None:
        """
        Рендеринг отдельных персонажей.

        Args:
            surface: Поверхность для рисования
            camera: Камера для преобразования координат
        """
        # Получаем видимую область
        x_min, y_min, x_max, y_max = camera.get_visible_rect()
        
        # Вычисляем радиус кружка в зависимости от зума
        radius = max(3, int(camera.zoom * 0.5))
        
        # Рендерим всех живых персонажей в видимой области
        for char in self.character_manager.get_all_characters():
            if not char.is_alive:
                continue
            
            # Проверяем, находится ли персонаж в видимой области
            if not (x_min <= char.x <= x_max and y_min <= char.y <= y_max):
                continue
            
            # Определяем цвет персонажа
            if isinstance(char, Stalker):
                # Для сталкера — по группировке (faction_id пока не используется, используем default)
                color = STALKER_COLORS.get("default", STALKER_COLORS["default"])
            elif isinstance(char, Mutant):
                # Для мутанта — по роду
                genus_key = char.genus.name.lower()
                color = MUTANT_COLORS.get(genus_key, MUTANT_COLORS["default"])
            else:
                # Неизвестный тип — белый
                color = (255, 255, 255)
            
            # Конвертируем мировые координаты в экранные
            sx, sy = camera.world_to_screen(char.x, char.y)
            
            # Рисуем кружок персонажа
            pygame.draw.circle(surface, color, (sx, sy), radius)
            
            # Если персонаж выбран — рисуем белый контур
            if self.selected_character_id == char.id:
                pygame.draw.circle(surface, SELECTED_COLOR, (sx, sy), radius + 2, 2)
            
            # При большом зуме рисуем имя персонажа
            if camera.zoom >= 8.0:
                name_surface = self._font.render(char.name, True, (255, 255, 255))
                name_rect = name_surface.get_rect(center=(sx, sy - radius - 8))
                surface.blit(name_surface, name_rect)

    def _render_clusters(self, surface: pygame.Surface, camera: Camera, cell_size: int) -> None:
        """
        Кластерный рендеринг персонажей.

        Группирует персонажей в ячейки и отображает количество в каждой ячейке.

        Args:
            surface: Поверхность для рисования
            camera: Камера для преобразования координат
            cell_size: Размер ячейки кластеризации в мировых координатах
        """
        # Создаём словарь кластеров
        clusters: dict[tuple[int, int], int] = defaultdict(int)
        
        # Группируем живых персонажей по ячейкам
        for char in self.character_manager.get_all_characters():
            if not char.is_alive:
                continue
            
            cell_x = int(char.x) // cell_size
            cell_y = int(char.y) // cell_size
            clusters[(cell_x, cell_y)] += 1
        
        # Создаём шрифт для отображения чисел
        font = pygame.font.Font(None, 20)
        
        # Рендерим каждый кластер
        for (cell_x, cell_y), count in clusters.items():
            if count == 0:
                continue
            
            # Центр кластера в мировых координатах
            world_x = (cell_x + 0.5) * cell_size
            world_y = (cell_y + 0.5) * cell_size
            
            # Конвертируем в экранные координаты
            sx, sy = camera.world_to_screen(world_x, world_y)
            
            # Радиус кружка пропорционален логарифму количества
            radius = int(math.log(count + 1) * 5) + 3
            
            # Рисуем кружок кластера (серый)
            pygame.draw.circle(surface, (150, 150, 150), (sx, sy), radius)
            
            # Рисуем количество персонажей в центре
            count_surface = font.render(str(count), True, (255, 255, 255))
            count_rect = count_surface.get_rect(center=(sx, sy))
            surface.blit(count_surface, count_rect)

    def select_character_at(self, screen_x: int, screen_y: int, camera: Camera) -> int | None:
        """
        Выбор персонажа по клику мыши.

        Args:
            screen_x: X-координата клика на экране
            screen_y: Y-координата клика на экране
            camera: Камера для преобразования координат

        Returns:
            ID выбранного персонажа или None, если персонаж не найден
        """
        # Конвертируем экранные координаты в мировые
        world_x, world_y = camera.screen_to_world(screen_x, screen_y)
        
        # Радиус поиска зависит от зума (чем меньше зум, тем больше радиус)
        search_radius = max(5.0, 10.0 / camera.zoom)
        
        # Ищем ближайшего персонажа в радиусе
        characters = self.character_manager.get_characters_in_radius(
            int(world_x), int(world_y), search_radius
        )
        
        if not characters:
            return None
        
        # Находим ближайшего персонажа
        min_distance = float('inf')
        closest_char = None
        
        for char in characters:
            dx = char.x - world_x
            dy = char.y - world_y
            distance = math.sqrt(dx * dx + dy * dy)
            
            if distance < min_distance:
                min_distance = distance
                closest_char = char
        
        if closest_char:
            self.selected_character_id = closest_char.id
            return closest_char.id
        
        return None

    def get_selected(self) -> int | None:
        """
        Получить ID выбранного персонажа.

        Returns:
            ID выбранного персонажа или None
        """
        return self.selected_character_id

    def clear_selection(self) -> None:
        """Сбросить выделение персонажа."""
        self.selected_character_id = None
