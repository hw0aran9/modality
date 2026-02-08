"""
Карта Зоны на основе слоёв NumPy.
"""

import numpy as np

from config.settings import (
    DIAGONAL_COST_MULTIPLIER,
    ELEVATION_IMPASSABLE_THRESHOLD,
    MAP_HEIGHT,
    MAP_WIDTH,
    MAX_ELEVATION,
    MIN_ELEVATION,
)
from core.enums import AnomalyType, TerrainType
from core.exceptions import InvalidCoordinateError
from world.rasterize import rasterize_circle, rasterize_polygon_optimized
from world.terrain import TerrainRegistry


class ZoneMap:
    """
    Карта Зоны 8000x8000 на слоевых NumPy-массивах.

    Слои:
        terrain:       uint8  [8000x8000] — тип местности
        elevation:     float16[8000x8000] — высота (-5..+20)
        passability:   uint8  [8000x8000] — битовые флаги проходимости (8 направлений)
        anomaly_type:  uint8  [8000x8000] — тип аномалии (0 = нет)
        anomaly_power: uint8  [8000x8000] — сила аномалии (0 = нет)
        location_id:   uint16 [8000x8000] — ID локации
    """

    # Направления для проходимости (битовые флаги)
    DIR_N = 0b00000001
    DIR_NE = 0b00000010
    DIR_E = 0b00000100
    DIR_SE = 0b00001000
    DIR_S = 0b00010000
    DIR_SW = 0b00100000
    DIR_W = 0b01000000
    DIR_NW = 0b10000000

    # Смещения для 8 направлений: (dx, dy, флаг, стоимость)
    DIRECTIONS = [
        (0, -1, DIR_N, 1.0),   # North
        (1, -1, DIR_NE, DIAGONAL_COST_MULTIPLIER),  # NorthEast
        (1, 0, DIR_E, 1.0),    # East
        (1, 1, DIR_SE, DIAGONAL_COST_MULTIPLIER),   # SouthEast
        (0, 1, DIR_S, 1.0),    # South
        (-1, 1, DIR_SW, DIAGONAL_COST_MULTIPLIER),  # SouthWest
        (-1, 0, DIR_W, 1.0),   # West
        (-1, -1, DIR_NW, DIAGONAL_COST_MULTIPLIER), # NorthWest
    ]

    def __init__(self, width: int = MAP_WIDTH, height: int = MAP_HEIGHT) -> None:
        """
        Инициализирует карту.

        Args:
            width: Ширина карты
            height: Высота карты
        """
        self.width = width
        self.height = height

        # Создаём слои
        self.terrain = np.zeros((height, width), dtype=np.uint8)
        self.elevation = np.zeros((height, width), dtype=np.float16)
        self.passability = np.zeros((height, width), dtype=np.uint8)
        self.anomaly_type = np.zeros((height, width), dtype=np.uint8)
        self.anomaly_power = np.zeros((height, width), dtype=np.uint8)
        self.location_id = np.zeros((height, width), dtype=np.uint16)

        # Инициализируем границы как непроходимые
        self._init_boundaries()

    def _init_boundaries(self) -> None:
        """Делает границы карты непроходимыми."""
        # Верхняя и нижняя границы
        self.passability[0, :] = 0
        self.passability[-1, :] = 0
        # Левая и правая границы
        self.passability[:, 0] = 0
        self.passability[:, -1] = 0

    # --- Доступ к узлам ---

    def is_in_bounds(self, x: int, y: int) -> bool:
        """
        Проверяет, находятся ли координаты в пределах карты.

        Args:
            x: X-координата
            y: Y-координата

        Returns:
            True, если координаты в пределах карты
        """
        return 0 <= x < self.width and 0 <= y < self.height

    def _validate_coords(self, x: int, y: int) -> None:
        """
        Проверяет корректность координат.

        Args:
            x: X-координата
            y: Y-координата

        Raises:
            InvalidCoordinateError: Если координаты вне границ
        """
        if not self.is_in_bounds(x, y):
            raise InvalidCoordinateError(
                f"Coordinates ({x}, {y}) are out of bounds (0-{self.width-1}, 0-{self.height-1})"
            )

    def get_terrain(self, x: int, y: int) -> TerrainType:
        """
        Получает тип местности в точке.

        Args:
            x: X-координата
            y: Y-координата

        Returns:
            Тип местности
        """
        self._validate_coords(x, y)
        return TerrainType(self.terrain[y, x])

    def set_terrain(self, x: int, y: int, terrain: TerrainType) -> None:
        """
        Устанавливает тип местности в точке.

        Args:
            x: X-координата
            y: Y-координата
            terrain: Тип местности
        """
        self._validate_coords(x, y)
        self.terrain[y, x] = terrain.value

    def get_elevation(self, x: int, y: int) -> float:
        """
        Получает высоту в точке.

        Args:
            x: X-координата
            y: Y-координата

        Returns:
            Высота
        """
        self._validate_coords(x, y)
        return float(self.elevation[y, x])

    def set_elevation(self, x: int, y: int, value: float) -> None:
        """
        Устанавливает высоту в точке.

        Args:
            x: X-координата
            y: Y-координата
            value: Высота
        """
        self._validate_coords(x, y)
        self.elevation[y, x] = np.clip(value, MIN_ELEVATION, MAX_ELEVATION)

    def is_passable(self, x: int, y: int) -> bool:
        """
        Проверяет, проходима ли точка.

        Args:
            x: X-координата
            y: Y-координата

        Returns:
            True, если точка проходима хотя бы в одном направлении
        """
        if not self.is_in_bounds(x, y):
            return False
        return self.passability[y, x] > 0

    def get_location_id(self, x: int, y: int) -> int:
        """
        Получает ID локации в точке.

        Args:
            x: X-координата
            y: Y-координата

        Returns:
            ID локации (0 = нет локации)
        """
        self._validate_coords(x, y)
        return int(self.location_id[y, x])

    # --- Массовые операции ---

    def fill_terrain_polygon(
        self,
        vertices: list[tuple[int, int]],
        terrain: TerrainType
    ) -> None:
        """
        Заполняет все узлы внутри полигона указанным типом местности.

        Args:
            vertices: Вершины полигона [(x, y), ...]
            terrain: Тип местности
        """
        mask = rasterize_polygon_optimized(vertices, self.width, self.height)
        self.terrain[mask] = terrain.value

    def fill_elevation_polygon(
        self,
        vertices: list[tuple[int, int]],
        elevation: float
    ) -> None:
        """
        Заполняет все узлы внутри полигона указанной высотой.

        Args:
            vertices: Вершины полигона [(x, y), ...]
            elevation: Высота
        """
        mask = rasterize_polygon_optimized(vertices, self.width, self.height)
        clamped_elevation = np.clip(elevation, MIN_ELEVATION, MAX_ELEVATION)
        self.elevation[mask] = clamped_elevation

    def assign_location_to_polygon(
        self,
        vertices: list[tuple[int, int]],
        location_id: int
    ) -> None:
        """
        Назначает ID локации всем узлам внутри полигона.

        Args:
            vertices: Вершины полигона [(x, y), ...]
            location_id: ID локации
        """
        mask = rasterize_polygon_optimized(vertices, self.width, self.height)
        self.location_id[mask] = location_id

    # --- Проходимость ---

    def recompute_passability(self, terrain_registry: TerrainRegistry | None = None) -> None:
        """
        Пересчитывает слой passability на основе terrain и elevation.

        Учитывает:
        - Тип местности (passable/impassable)
        - Разницу высот с соседями
        - Аномалии

        Args:
            terrain_registry: Реестр типов местности. Если None, создаётся новый.
        """
        if terrain_registry is None:
            terrain_registry = TerrainRegistry()

        # Сбрасываем проходимость
        self.passability.fill(0)

        # Проходим по всем узлам
        for y in range(self.height):
            for x in range(self.width):
                # Границы всегда непроходимы
                if x == 0 or x == self.width - 1 or y == 0 or y == self.height - 1:
                    continue

                # Проверяем базовую проходимость местности
                terrain_type = TerrainType(self.terrain[y, x])
                if not terrain_registry.is_passable(terrain_type):
                    continue

                # Проверяем аномалии (сильные аномалии делают узел непроходимым)
                if self.anomaly_power[y, x] > 200:  # Порог силы аномалии
                    continue

                current_elevation = self.elevation[y, x]
                passability_flags = 0

                # Проверяем каждое направление
                for dx, dy, flag, _ in self.DIRECTIONS:
                    nx, ny = x + dx, y + dy

                    # Проверяем границы
                    if not self.is_in_bounds(nx, ny):
                        continue

                    # Проверяем разницу высот
                    neighbor_elevation = self.elevation[ny, nx]
                    elevation_diff = abs(neighbor_elevation - current_elevation)

                    if elevation_diff <= ELEVATION_IMPASSABLE_THRESHOLD:
                        # Проходимо в этом направлении
                        passability_flags |= flag

                self.passability[y, x] = passability_flags

    def get_movement_cost(
        self,
        x1: int,
        y1: int,
        x2: int,
        y2: int,
        terrain_registry: TerrainRegistry | None = None
    ) -> float:
        """
        Стоимость перемещения между соседними узлами.

        Учитывает:
        - Тип местности (speed_modifier)
        - Разницу высот
        - Диагональное движение

        Args:
            x1, y1: Координаты начального узла
            x2, y2: Координаты конечного узла
            terrain_registry: Реестр типов местности

        Returns:
            Стоимость перемещения (или inf, если непроходимо)
        """
        if terrain_registry is None:
            terrain_registry = TerrainRegistry()

        # Проверяем, что узлы соседние
        dx = abs(x2 - x1)
        dy = abs(y2 - y1)
        if dx > 1 or dy > 1 or (dx == 0 and dy == 0):
            return float('inf')

        # Базовая стоимость (диагональ или прямо)
        is_diagonal = (dx == 1 and dy == 1)
        base_cost = DIAGONAL_COST_MULTIPLIER if is_diagonal else 1.0

        # Модификатор местности целевого узла
        terrain_type = TerrainType(self.terrain[y2, x2])
        speed_mod = terrain_registry.get_speed_modifier(terrain_type)

        if speed_mod == 0:
            return float('inf')

        # Стоимость с учётом местности
        cost = base_cost / speed_mod

        # Добавляем штраф за разницу высот
        elevation_diff = abs(self.elevation[y2, x2] - self.elevation[y1, x1])
        cost += elevation_diff * 0.5

        # Добавляем штраф за аномалии
        anomaly_strength = self.anomaly_power[y2, x2]
        if anomaly_strength > 0:
            cost += anomaly_strength * 0.1

        return cost

    def get_neighbors(
        self,
        x: int,
        y: int,
        terrain_registry: TerrainRegistry | None = None
    ) -> list[tuple[int, int, float]]:
        """
        Возвращает список проходимых соседей с cost.

        Args:
            x: X-координата
            y: Y-координата
            terrain_registry: Реестр типов местности

        Returns:
            Список кортежей [(x, y, cost), ...]
        """
        neighbors = []
        passability_flags = self.passability[y, x]

        for dx, dy, flag, _ in self.DIRECTIONS:
            # Проверяем, проходимо ли это направление
            if not (passability_flags & flag):
                continue

            nx, ny = x + dx, y + dy

            # Вычисляем стоимость
            cost = self.get_movement_cost(x, y, nx, ny, terrain_registry)

            if cost < float('inf'):
                neighbors.append((nx, ny, cost))

        return neighbors

    # --- Аномалии ---

    def apply_anomaly_to_layer(
        self,
        cx: int,
        cy: int,
        radius: float,
        atype: AnomalyType,
        power: int
    ) -> None:
        """
        Применяет эффект аномалии к слоям anomaly_type и anomaly_power.

        Args:
            cx: X-координата центра
            cy: Y-координата центра
            radius: Радиус аномалии
            atype: Тип аномалии
            power: Сила аномалии (0-255)
        """
        mask = rasterize_circle(cx, cy, radius, self.width, self.height)
        self.anomaly_type[mask] = atype.value
        self.anomaly_power[mask] = np.clip(power, 0, 255)

    def clear_anomaly_from_layer(self, cx: int, cy: int, radius: float) -> None:
        """
        Очищает аномалию из слоёв.

        Args:
            cx: X-координата центра
            cy: Y-координата центра
            radius: Радиус аномалии
        """
        mask = rasterize_circle(cx, cy, radius, self.width, self.height)
        self.anomaly_type[mask] = 0
        self.anomaly_power[mask] = 0
