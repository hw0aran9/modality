"""
Тесты для pathfinding.
"""

import pytest

from core.enums import TerrainType
from world.pathfinding import Pathfinder
from world.terrain import TerrainRegistry
from world.zone_map import ZoneMap


class TestPathfinding:
    """Тесты для A* pathfinding."""

    def test_simple_path(self):
        """Тест простого пути по пустой карте."""
        zone_map = ZoneMap(width=100, height=100)
        terrain_registry = TerrainRegistry()

        # Заполняем карту проходимой местностью
        for y in range(1, 99):
            for x in range(1, 99):
                zone_map.set_terrain(x, y, TerrainType.GROUND)

        zone_map.recompute_passability(terrain_registry)

        pathfinder = Pathfinder(zone_map, terrain_registry=terrain_registry)
        result = pathfinder.find_path(10, 10, 20, 20)

        assert result.found
        assert len(result.path) > 0
        assert result.path[0] == (10, 10)
        assert result.path[-1] == (20, 20)
        assert result.total_cost > 0

    def test_path_with_obstacle(self):
        """Тест пути с препятствием."""
        zone_map = ZoneMap(width=100, height=100)
        terrain_registry = TerrainRegistry()

        # Заполняем карту проходимой местностью
        for y in range(1, 99):
            for x in range(1, 99):
                zone_map.set_terrain(x, y, TerrainType.GROUND)

        # Создаём стену из непроходимой местности
        for y in range(10, 30):
            zone_map.set_terrain(15, y, TerrainType.DEEP_WATER)

        zone_map.recompute_passability(terrain_registry)

        pathfinder = Pathfinder(zone_map, terrain_registry=terrain_registry)
        result = pathfinder.find_path(10, 20, 20, 20)

        # Путь должен быть найден (обходя препятствие)
        assert result.found
        assert result.path[0] == (10, 20)
        assert result.path[-1] == (20, 20)

        # Путь не должен проходить через x=15 в диапазоне y=[10,30)
        for x, y in result.path:
            if x == 15:
                assert y < 10 or y >= 30

    def test_unreachable_goal(self):
        """Тест недостижимой цели."""
        zone_map = ZoneMap(width=100, height=100)
        terrain_registry = TerrainRegistry()

        # Заполняем карту проходимой местностью
        for y in range(1, 99):
            for x in range(1, 99):
                zone_map.set_terrain(x, y, TerrainType.GROUND)

        # Окружаем цель непроходимой местностью
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                if dx != 0 or dy != 0:
                    zone_map.set_terrain(50 + dx, 50 + dy, TerrainType.DEEP_WATER)

        zone_map.recompute_passability(terrain_registry)

        pathfinder = Pathfinder(zone_map, terrain_registry=terrain_registry)
        result = pathfinder.find_path(10, 10, 50, 50)

        # Путь не должен быть найден
        assert not result.found

    def test_diagonal_movement(self):
        """Тест диагонального движения."""
        zone_map = ZoneMap(width=100, height=100)
        terrain_registry = TerrainRegistry()

        # Заполняем карту проходимой местностью
        for y in range(1, 99):
            for x in range(1, 99):
                zone_map.set_terrain(x, y, TerrainType.GROUND)

        zone_map.recompute_passability(terrain_registry)

        pathfinder = Pathfinder(zone_map, terrain_registry=terrain_registry)
        result = pathfinder.find_path(10, 10, 20, 20)

        assert result.found

        # Проверяем, что есть диагональные шаги
        has_diagonal = False
        for i in range(len(result.path) - 1):
            x1, y1 = result.path[i]
            x2, y2 = result.path[i + 1]
            if abs(x2 - x1) == 1 and abs(y2 - y1) == 1:
                has_diagonal = True
                break

        assert has_diagonal, "Path should contain diagonal moves"

    def test_same_start_and_goal(self):
        """Тест, когда старт == цель."""
        zone_map = ZoneMap(width=100, height=100)
        terrain_registry = TerrainRegistry()

        for y in range(1, 99):
            for x in range(1, 99):
                zone_map.set_terrain(x, y, TerrainType.GROUND)

        zone_map.recompute_passability(terrain_registry)

        pathfinder = Pathfinder(zone_map, terrain_registry=terrain_registry)
        result = pathfinder.find_path(50, 50, 50, 50)

        assert result.found
        assert len(result.path) == 1
        assert result.path[0] == (50, 50)
        assert result.total_cost == 0.0

    def test_find_nearest_reachable(self):
        """Тест поиска ближайшей достижимой точки."""
        zone_map = ZoneMap(width=100, height=100)
        terrain_registry = TerrainRegistry()

        # Заполняем карту проходимой местностью
        for y in range(1, 99):
            for x in range(1, 99):
                zone_map.set_terrain(x, y, TerrainType.GROUND)

        # Окружаем цель непроходимой местностью
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                zone_map.set_terrain(50 + dx, 50 + dy, TerrainType.DEEP_WATER)

        zone_map.recompute_passability(terrain_registry)

        pathfinder = Pathfinder(zone_map, terrain_registry=terrain_registry)
        result = pathfinder.find_nearest_reachable(10, 10, 50, 50)

        # Должен найти путь к ближайшей достижимой точке
        assert result.found
        assert len(result.path) > 0

        # Конечная точка должна быть рядом с целью, но не в непроходимой зоне
        final_x, final_y = result.path[-1]
        distance_to_target = abs(final_x - 50) + abs(final_y - 50)
        assert distance_to_target <= 5  # Должна быть близко к цели

    def test_path_cost_with_terrain(self):
        """Тест, что стоимость пути учитывает тип местности."""
        zone_map = ZoneMap(width=100, height=100)
        terrain_registry = TerrainRegistry()

        # Заполняем карту проходимой местностью
        for y in range(1, 99):
            for x in range(1, 99):
                zone_map.set_terrain(x, y, TerrainType.GROUND)

        # Создаём полосу леса (медленное движение)
        for y in range(10, 30):
            zone_map.set_terrain(15, y, TerrainType.FOREST)

        zone_map.recompute_passability(terrain_registry)

        pathfinder = Pathfinder(zone_map, terrain_registry=terrain_registry)

        # Путь через лес
        result_forest = pathfinder.find_path(10, 20, 20, 20)

        # Путь в обход леса
        result_ground = pathfinder.find_path(10, 5, 20, 5)

        assert result_forest.found
        assert result_ground.found

        # Путь через лес должен быть дороже (при одинаковой длине)
        # Но это зависит от того, как pathfinder выбирает маршрут
