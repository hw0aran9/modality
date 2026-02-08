"""
Рендерер карты с оптимизацией по уровню зума.
"""

import math

import numpy as np
import pygame

from ui.camera import Camera
from world.zone_map import ZoneMap

# Цветовая палитра террейна
TERRAIN_COLORS: dict[int, tuple[int, int, int]] = {
    0: (30, 30, 30),  # NONE / неизвестно — тёмно-серый
    1: (34, 139, 34),  # GRASS — зелёный
    2: (139, 119, 101),  # DIRT — коричневый
    3: (85, 107, 47),  # SWAMP — тёмно-оливковый
    4: (169, 169, 169),  # CONCRETE — серый
    5: (105, 105, 105),  # ASPHALT — тёмно-серый
    6: (30, 100, 180),  # WATER — синий
    7: (128, 128, 128),  # ROCK — серый
    8: (210, 180, 140),  # SAND — песочный
}

# Цвет аномалий
ANOMALY_COLOR: tuple[int, int, int] = (255, 50, 50)  # красный


class MapRenderer:
    """Рендерер карты с оптимизацией по уровню зума."""

    def __init__(self, zone_map: ZoneMap) -> None:
        """
        Инициализация рендерера.

        Args:
            zone_map: Ссылка на карту Зоны
        """
        self.zone_map = zone_map
        self._tile_surface: pygame.Surface | None = None
        self._cache_rect: tuple[int, int, int, int] | None = None
        self._cache_zoom_level: int | None = None

    def render(self, surface: pygame.Surface, camera: Camera) -> None:
        """
        Основной метод рендеринга карты.

        Args:
            surface: Поверхность для рисования
            camera: Камера для определения видимой области
        """
        zoom_level = camera.get_zoom_level()

        # Очищаем фон
        surface.fill((0, 0, 0))

        # Выбираем стратегию рендеринга по уровню зума
        if zoom_level == 0:
            # Максимальная детализация: рендерим каждый тайл
            self._render_tiles(surface, camera)
            self._render_anomalies(surface, camera)
        elif zoom_level == 1:
            # Средняя детализация: блоки 100x100
            self._render_blocks(surface, camera, 100)
        else:
            # Минимальная детализация: блоки 1000x1000
            self._render_blocks(surface, camera, 1000)

        # Рендерим сетку
        self._render_grid(surface, camera)

    def _render_tiles(self, surface: pygame.Surface, camera: Camera) -> None:
        """
        Рендеринг отдельных тайлов (zoom_level 0).

        Args:
            surface: Поверхность для рисования
            camera: Камера для определения видимой области
        """
        x_min, y_min, x_max, y_max = camera.get_visible_rect()
        tile_size = math.ceil(camera.zoom)

        # Итерируем по видимой области
        for y in range(y_min, y_max + 1):
            for x in range(x_min, x_max + 1):
                # Получаем тип террейна
                terrain_type = int(self.zone_map.terrain[y, x])
                color = TERRAIN_COLORS.get(terrain_type, TERRAIN_COLORS[0])

                # Конвертируем в экранные координаты
                sx, sy = camera.world_to_screen(float(x), float(y))

                # Рисуем прямоугольник
                pygame.draw.rect(
                    surface, color, (sx, sy, tile_size, tile_size)
                )

    def _render_blocks(
        self, surface: pygame.Surface, camera: Camera, block_size: int
    ) -> None:
        """
        Рендеринг блоками (zoom_level 1 и 2).

        Args:
            surface: Поверхность для рисования
            camera: Камера для определения видимой области
            block_size: Размер блока в тайлах (100 или 1000)
        """
        x_min, y_min, x_max, y_max = camera.get_visible_rect()

        # Выравниваем границы по размеру блока
        block_x_min = (x_min // block_size) * block_size
        block_y_min = (y_min // block_size) * block_size
        block_x_max = ((x_max // block_size) + 1) * block_size
        block_y_max = ((y_max // block_size) + 1) * block_size

        # Итерируем по блокам
        for by in range(block_y_min, block_y_max, block_size):
            for bx in range(block_x_min, block_x_max, block_size):
                # Ограничиваем блок границами карты
                bx_end = min(bx + block_size, self.zone_map.width)
                by_end = min(by + block_size, self.zone_map.height)

                # Вырезаем подмассив
                terrain_block = self.zone_map.terrain[by:by_end, bx:bx_end]

                # Находим преобладающий тип террейна
                if terrain_block.size > 0:
                    # Используем bincount для подсчёта
                    counts = np.bincount(terrain_block.flatten())
                    dominant_type = int(np.argmax(counts))
                    color = TERRAIN_COLORS.get(dominant_type, TERRAIN_COLORS[0])

                    # Конвертируем в экранные координаты
                    sx, sy = camera.world_to_screen(float(bx), float(by))
                    block_width = int((bx_end - bx) * camera.zoom)
                    block_height = int((by_end - by) * camera.zoom)

                    # Рисуем прямоугольник блока
                    pygame.draw.rect(
                        surface, color, (sx, sy, block_width, block_height)
                    )

    def _render_anomalies(self, surface: pygame.Surface, camera: Camera) -> None:
        """
        Рендеринг аномалий поверх карты.

        Args:
            surface: Поверхность для рисования
            camera: Камера для определения видимой области
        """
        # Рендерим аномалии только на максимальной детализации
        if camera.get_zoom_level() != 0:
            return

        x_min, y_min, x_max, y_max = camera.get_visible_rect()
        tile_size = math.ceil(camera.zoom)

        # Создаём полупрозрачную поверхность для аномалий
        anomaly_surface = pygame.Surface((tile_size, tile_size), pygame.SRCALPHA)
        anomaly_surface.fill((*ANOMALY_COLOR, 128))  # 50% прозрачность

        # Итерируем по видимой области
        for y in range(y_min, y_max + 1):
            for x in range(x_min, x_max + 1):
                # Проверяем наличие аномалии
                if self.zone_map.anomaly_type[y, x] > 0:
                    # Конвертируем в экранные координаты
                    sx, sy = camera.world_to_screen(float(x), float(y))

                    # Рисуем полупрозрачный прямоугольник
                    surface.blit(anomaly_surface, (sx, sy))

    def _render_grid(self, surface: pygame.Surface, camera: Camera) -> None:
        """
        Рендеринг сетки координат.

        Args:
            surface: Поверхность для рисования
            camera: Камера для определения видимой области
        """
        zoom_level = camera.get_zoom_level()

        # Определяем шаг сетки в зависимости от уровня зума
        if zoom_level == 0:
            grid_step = 10  # Каждые 10 тайлов
        elif zoom_level == 1:
            grid_step = 100  # Каждые 100 тайлов
        else:
            grid_step = 1000  # Каждые 1000 тайлов

        x_min, y_min, x_max, y_max = camera.get_visible_rect()
        grid_color = (60, 60, 60)

        # Выравниваем границы по шагу сетки
        grid_x_min = (x_min // grid_step) * grid_step
        grid_y_min = (y_min // grid_step) * grid_step

        # Рисуем вертикальные линии
        x = grid_x_min
        while x <= x_max:
            sx1, sy1 = camera.world_to_screen(float(x), float(y_min))
            sx2, sy2 = camera.world_to_screen(float(x), float(y_max))
            pygame.draw.line(surface, grid_color, (sx1, sy1), (sx2, sy2), 1)
            x += grid_step

        # Рисуем горизонтальные линии
        y = grid_y_min
        while y <= y_max:
            sx1, sy1 = camera.world_to_screen(float(x_min), float(y))
            sx2, sy2 = camera.world_to_screen(float(x_max), float(y))
            pygame.draw.line(surface, grid_color, (sx1, sy1), (sx2, sy2), 1)
            y += grid_step
