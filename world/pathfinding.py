"""
Pathfinding A* для карты Зоны.
"""

import heapq
import math
from dataclasses import dataclass

from config.settings import MAX_PATHFINDING_NODES
from core.exceptions import PathNotFoundError
from world.terrain import TerrainRegistry
from world.zone_map import ZoneMap


@dataclass
class PathResult:
    """Результат поиска пути."""
    found: bool
    path: list[tuple[int, int]]  # Список узлов от старта до цели
    total_cost: float
    nodes_explored: int


class Pathfinder:
    """
    A* pathfinding по карте ZoneMap.

    Оптимизации:
    - Использует heapq для open set
    - Эвристика: евклидово расстояние (допустимая для диагонального движения)
    - Ограничение максимального числа исследованных узлов (для производительности)
    - Кэширование стоимости перемещения
    """

    def __init__(
        self,
        zone_map: ZoneMap,
        max_nodes: int = MAX_PATHFINDING_NODES,
        terrain_registry: TerrainRegistry | None = None
    ) -> None:
        """
        Инициализирует pathfinder.

        Args:
            zone_map: Карта для поиска пути
            max_nodes: Максимальное число исследуемых узлов
            terrain_registry: Реестр типов местности
        """
        self._zone_map = zone_map
        self._max_nodes = max_nodes
        self._terrain_registry = terrain_registry or TerrainRegistry()

    def find_path(
        self,
        start_x: int,
        start_y: int,
        goal_x: int,
        goal_y: int
    ) -> PathResult:
        """
        Находит кратчайший путь от start до goal.

        Учитывает:
        - Проходимость узлов (passability layer)
        - Стоимость перемещения (terrain speed_modifier)
        - Разницу высот (elevation layer)
        - Диагональное движение (cost * sqrt(2))
        - Аномалии (anomaly layer — высокая стоимость или непроходимость)

        Args:
            start_x: X-координата старта
            start_y: Y-координата старта
            goal_x: X-координата цели
            goal_y: Y-координата цели

        Returns:
            PathResult с найденным путём или информацией о неудаче
        """
        # Проверяем валидность координат
        if not self._zone_map.is_in_bounds(start_x, start_y):
            return PathResult(found=False, path=[], total_cost=float('inf'), nodes_explored=0)

        if not self._zone_map.is_in_bounds(goal_x, goal_y):
            return PathResult(found=False, path=[], total_cost=float('inf'), nodes_explored=0)

        # Проверяем, что цель проходима
        if not self._zone_map.is_passable(goal_x, goal_y):
            return PathResult(found=False, path=[], total_cost=float('inf'), nodes_explored=0)

        # Если старт == цель
        if start_x == goal_x and start_y == goal_y:
            return PathResult(found=True, path=[(start_x, start_y)], total_cost=0.0, nodes_explored=1)

        # A* алгоритм
        open_set: list[tuple[float, int, int]] = []  # (f_score, x, y)
        heapq.heappush(open_set, (0.0, start_x, start_y))

        came_from: dict[tuple[int, int], tuple[int, int]] = {}
        g_score: dict[tuple[int, int], float] = {(start_x, start_y): 0.0}
        f_score: dict[tuple[int, int], float] = {
            (start_x, start_y): self._heuristic(start_x, start_y, goal_x, goal_y)
        }

        nodes_explored = 0
        closed_set: set[tuple[int, int]] = set()

        while open_set and nodes_explored < self._max_nodes:
            # Извлекаем узел с наименьшим f_score
            _, current_x, current_y = heapq.heappop(open_set)
            current = (current_x, current_y)

            # Пропускаем, если уже обработан
            if current in closed_set:
                continue

            closed_set.add(current)
            nodes_explored += 1

            # Проверяем, достигли ли цели
            if current_x == goal_x and current_y == goal_y:
                path = self._reconstruct_path(came_from, current)
                return PathResult(
                    found=True,
                    path=path,
                    total_cost=g_score[current],
                    nodes_explored=nodes_explored
                )

            # Исследуем соседей
            neighbors = self._zone_map.get_neighbors(
                current_x, current_y, self._terrain_registry
            )

            for nx, ny, move_cost in neighbors:
                neighbor = (nx, ny)

                # Пропускаем уже обработанные
                if neighbor in closed_set:
                    continue

                # Вычисляем новый g_score
                tentative_g = g_score[current] + move_cost

                # Если нашли лучший путь к соседу
                if neighbor not in g_score or tentative_g < g_score[neighbor]:
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g
                    f = tentative_g + self._heuristic(nx, ny, goal_x, goal_y)
                    f_score[neighbor] = f
                    heapq.heappush(open_set, (f, nx, ny))

        # Путь не найден
        return PathResult(
            found=False,
            path=[],
            total_cost=float('inf'),
            nodes_explored=nodes_explored
        )

    def find_nearest_reachable(
        self,
        start_x: int,
        start_y: int,
        target_x: int,
        target_y: int
    ) -> PathResult:
        """
        Если цель недостижима, находит ближайший достижимый узел к цели.

        Args:
            start_x: X-координата старта
            start_y: Y-координата старта
            target_x: X-координата желаемой цели
            target_y: Y-координата желаемой цели

        Returns:
            PathResult с путём к ближайшему достижимому узлу
        """
        # Сначала пытаемся найти прямой путь
        result = self.find_path(start_x, start_y, target_x, target_y)
        if result.found:
            return result

        # Если не получилось, ищем ближайший достижимый узел
        # Используем модифицированный A* с отслеживанием ближайшего узла

        open_set: list[tuple[float, int, int]] = []
        heapq.heappush(open_set, (0.0, start_x, start_y))

        came_from: dict[tuple[int, int], tuple[int, int]] = {}
        g_score: dict[tuple[int, int], float] = {(start_x, start_y): 0.0}

        nodes_explored = 0
        closed_set: set[tuple[int, int]] = set()

        # Отслеживаем ближайший к цели узел
        closest_node = (start_x, start_y)
        closest_distance = self._heuristic(start_x, start_y, target_x, target_y)

        while open_set and nodes_explored < self._max_nodes:
            _, current_x, current_y = heapq.heappop(open_set)
            current = (current_x, current_y)

            if current in closed_set:
                continue

            closed_set.add(current)
            nodes_explored += 1

            # Обновляем ближайший узел
            dist = self._heuristic(current_x, current_y, target_x, target_y)
            if dist < closest_distance:
                closest_distance = dist
                closest_node = current

            # Исследуем соседей
            neighbors = self._zone_map.get_neighbors(
                current_x, current_y, self._terrain_registry
            )

            for nx, ny, move_cost in neighbors:
                neighbor = (nx, ny)

                if neighbor in closed_set:
                    continue

                tentative_g = g_score[current] + move_cost

                if neighbor not in g_score or tentative_g < g_score[neighbor]:
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g
                    f = tentative_g + self._heuristic(nx, ny, target_x, target_y)
                    heapq.heappush(open_set, (f, nx, ny))

        # Возвращаем путь к ближайшему узлу
        if closest_node in g_score:
            path = self._reconstruct_path(came_from, closest_node)
            return PathResult(
                found=True,
                path=path,
                total_cost=g_score[closest_node],
                nodes_explored=nodes_explored
            )

        return PathResult(
            found=False,
            path=[],
            total_cost=float('inf'),
            nodes_explored=nodes_explored
        )

    def _heuristic(self, x1: int, y1: int, x2: int, y2: int) -> float:
        """
        Евклидова эвристика: sqrt((x2-x1)^2 + (y2-y1)^2).

        Допустима для диагонального движения.

        Args:
            x1, y1: Координаты первой точки
            x2, y2: Координаты второй точки

        Returns:
            Евклидово расстояние
        """
        dx = x2 - x1
        dy = y2 - y1
        return math.sqrt(dx * dx + dy * dy)

    def _reconstruct_path(
        self,
        came_from: dict[tuple[int, int], tuple[int, int]],
        current: tuple[int, int]
    ) -> list[tuple[int, int]]:
        """
        Восстанавливает путь от старта до текущего узла.

        Args:
            came_from: Словарь предшественников
            current: Текущий узел (конец пути)

        Returns:
            Список узлов от старта до current
        """
        path = [current]
        while current in came_from:
            current = came_from[current]
            path.append(current)
        path.reverse()
        return path
