"""
Тесты для ZoneMap.
"""

import pytest
import numpy as np

from core.enums import TerrainType
from core.exceptions import InvalidCoordinateError
from world.zone_map import ZoneMap
from world.terrain import TerrainRegistry


class TestZoneMap:
    """Тесты для класса ZoneMap."""

    def test_map_creation(self):
        """Тест создания карты с корректными размерами слоёв."""
        zone_map = ZoneMap(width=100, height=100)

        assert zone_map.width == 100
        assert zone_map.height == 100
        assert zone_map.terrain.shape == (100, 100)
        assert zone_map.elevation.shape == (100, 100)
        assert zone_map.passability.shape == (100, 100)
        assert zone_map.anomaly_type.shape == (100, 100)
        assert zone_map.anomaly_power.shape == (100, 100)
        assert zone_map.location_id.shape == (100, 100)

    def test_boundaries_impassable(self):
        """Тест, что границы карты непроходимы."""
        zone_map = ZoneMap(width=100, height=100)

        # Проверяем углы
        assert zone_map.passability[0, 0] == 0
        assert zone_map.passability[0, 99] == 0
        assert zone_map.passability[99, 0] == 0
        assert zone_map.passability[99, 99] == 0

        # Проверяем стороны
        assert zone_map.passability[0, 50] == 0
        assert zone_map.passability[99, 50] == 0
        assert zone_map.passability[50, 0] == 0
        assert zone_map.passability[50, 99] == 0

    def test_set_get_terrain(self):
        """Тест установки и чтения типа местности."""
        zone_map = ZoneMap(width=100, height=100)

        zone_map.set_terrain(50, 50, TerrainType.FOREST)
        assert zone_map.get_terrain(50, 50) == TerrainType.FOREST

        zone_map.set_terrain(25, 75, TerrainType.DEEP_WATER)
        assert zone_map.get_terrain(25, 75) == TerrainType.DEEP_WATER

    def test_set_get_elevation(self):
        """Тест установки и чтения высоты."""
        zone_map = ZoneMap(width=100, height=100)

        zone_map.set_elevation(50, 50, 10.5)
        assert abs(zone_map.get_elevation(50, 50) - 10.5) < 0.1

        zone_map.set_elevation(25, 75, -3.2)
        assert abs(zone_map.get_elevation(25, 75) - (-3.2)) < 0.1

    def test_invalid_coordinates(self):
        """Тест обработки недопустимых координат."""
        zone_map = ZoneMap(width=100, height=100)

        with pytest.raises(InvalidCoordinateError):
            zone_map.get_terrain(-1, 50)

        with pytest.raises(InvalidCoordinateError):
            zone_map.get_terrain(50, 100)

        with pytest.raises(InvalidCoordinateError):
            zone_map.set_elevation(100, 50, 5.0)

    def test_is_in_bounds(self):
        """Тест проверки границ."""
        zone_map = ZoneMap(width=100, height=100)

        assert zone_map.is_in_bounds(0, 0)
        assert zone_map.is_in_bounds(99, 99)
        assert zone_map.is_in_bounds(50, 50)

        assert not zone_map.is_in_bounds(-1, 50)
        assert not zone_map.is_in_bounds(50, -1)
        assert not zone_map.is_in_bounds(100, 50)
        assert not zone_map.is_in_bounds(50, 100)

    def test_fill_terrain_polygon(self):
        """Тест заполнения полигона типом местности."""
        zone_map = ZoneMap(width=100, height=100)

        # Квадратный полигон
        polygon = [(10, 10), (10, 20), (20, 20), (20, 10)]
        zone_map.fill_terrain_polygon(polygon, TerrainType.FOREST)

        # Проверяем, что внутри полигона - лес
        assert zone_map.get_terrain(15, 15) == TerrainType.FOREST

        # Проверяем, что снаружи - земля (по умолчанию)
        assert zone_map.get_terrain(5, 5) == TerrainType.GROUND

    def test_fill_elevation_polygon(self):
        """Тест заполнения полигона высотой."""
        zone_map = ZoneMap(width=100, height=100)

        polygon = [(10, 10), (10, 20), (20, 20), (20, 10)]
        zone_map.fill_elevation_polygon(polygon, 15.0)

        # Проверяем высоту внутри
        assert abs(zone_map.get_elevation(15, 15) - 15.0) < 0.1

        # Проверяем высоту снаружи (должна быть 0)
        assert abs(zone_map.get_elevation(5, 5)) < 0.1

    def test_assign_location_to_polygon(self):
        """Тест назначения ID локации полигону."""
        zone_map = ZoneMap(width=100, height=100)

        polygon = [(10, 10), (10, 20), (20, 20), (20, 10)]
        zone_map.assign_location_to_polygon(polygon, 42)

        # Проверяем ID внутри
        assert zone_map.get_location_id(15, 15) == 42

        # Проверяем ID снаружи (должен быть 0)
        assert zone_map.get_location_id(5, 5) == 0

    def test_recompute_passability(self):
        """Тест пересчёта проходимости."""
        zone_map = ZoneMap(width=100, height=100)
        terrain_registry = TerrainRegistry()

        # Устанавливаем непроходимую местность
        zone_map.set_terrain(50, 50, TerrainType.DEEP_WATER)

        # Пересчитываем проходимость
        zone_map.recompute_passability(terrain_registry)

        # Глубокая вода должна быть непроходима
        assert not zone_map.is_passable(50, 50)

        # Обычная земля должна быть проходима (если не на границе)
        zone_map.set_terrain(51, 51, TerrainType.GROUND)
        zone_map.recompute_passability(terrain_registry)
        assert zone_map.is_passable(51, 51)

    def test_get_neighbors(self):
        """Тест получения соседей."""
        zone_map = ZoneMap(width=100, height=100)
        terrain_registry = TerrainRegistry()

        # Устанавливаем проходимую местность
        for y in range(1, 99):
            for x in range(1, 99):
                zone_map.set_terrain(x, y, TerrainType.GROUND)

        zone_map.recompute_passability(terrain_registry)

        # Получаем соседей для центральной точки
        neighbors = zone_map.get_neighbors(50, 50, terrain_registry)

        # Должно быть 8 соседей (все направления)
        assert len(neighbors) == 8

        # Проверяем, что все соседи имеют корректные координаты
        for nx, ny, cost in neighbors:
            assert abs(nx - 50) <= 1
            assert abs(ny - 50) <= 1
            assert cost > 0

    def test_apply_anomaly_to_layer(self):
        """Тест применения аномалии к слоям."""
        from core.enums import AnomalyType

        zone_map = ZoneMap(width=100, height=100)

        # Применяем аномалию
        zone_map.apply_anomaly_to_layer(50, 50, 5.0, AnomalyType.BURNER, 150)

        # Проверяем, что в центре есть аномалия
        assert zone_map.anomaly_type[50, 50] == AnomalyType.BURNER.value
        assert zone_map.anomaly_power[50, 50] == 150

        # Проверяем, что за пределами радиуса нет аномалии
        assert zone_map.anomaly_type[60, 60] == 0

    def test_clear_anomaly_from_layer(self):
        """Тест очистки аномалии."""
        from core.enums import AnomalyType

        zone_map = ZoneMap(width=100, height=100)

        # Применяем аномалию
        zone_map.apply_anomaly_to_layer(50, 50, 5.0, AnomalyType.BURNER, 150)

        # Очищаем
        zone_map.clear_anomaly_from_layer(50, 50, 5.0)

        # Проверяем, что аномалия удалена
        assert zone_map.anomaly_type[50, 50] == 0
        assert zone_map.anomaly_power[50, 50] == 0
