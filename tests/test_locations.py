"""
Тесты для локаций.
"""

import pytest

from world.location import Location, LocationManager
from world.zone_map import ZoneMap


class TestLocation:
    """Тесты для класса Location."""

    def test_location_creation(self):
        """Тест создания локации."""
        polygon = [(10, 10), (10, 20), (20, 20), (20, 10)]
        location = Location(
            id=1,
            name="Test Location",
            danger_level=3,
            polygon=polygon
        )

        assert location.id == 1
        assert location.name == "Test Location"
        assert location.danger_level == 3
        assert len(location.polygon) == 4

    def test_contains_point(self):
        """Тест проверки точки внутри полигона."""
        polygon = [(10, 10), (10, 20), (20, 20), (20, 10)]
        location = Location(
            id=1,
            name="Test Location",
            danger_level=3,
            polygon=polygon
        )

        # Точка внутри
        assert location.contains_point(15, 15)

        # Точка снаружи
        assert not location.contains_point(5, 5)
        assert not location.contains_point(25, 25)

    def test_get_bounding_box(self):
        """Тест получения ограничивающего прямоугольника."""
        polygon = [(10, 15), (25, 10), (30, 25), (15, 30)]
        location = Location(
            id=1,
            name="Test Location",
            danger_level=3,
            polygon=polygon
        )

        bbox = location.get_bounding_box()
        assert bbox == (10, 10, 30, 30)


class TestLocationManager:
    """Тесты для LocationManager."""

    def test_add_location(self):
        """Тест добавления локации."""
        manager = LocationManager()
        polygon = [(10, 10), (10, 20), (20, 20), (20, 10)]
        location = Location(
            id=1,
            name="Test Location",
            danger_level=3,
            polygon=polygon
        )

        manager.add_location(location)
        assert manager.get_location(1) == location

    def test_create_location(self):
        """Тест создания локации с автоматическим ID."""
        manager = LocationManager()
        polygon = [(10, 10), (10, 20), (20, 20), (20, 10)]

        location = manager.create_location(
            name="Auto ID Location",
            danger_level=2,
            polygon=polygon
        )

        assert location.id == 1
        assert manager.get_location(1) == location

        # Создаём вторую локацию
        location2 = manager.create_location(
            name="Second Location",
            danger_level=4,
            polygon=polygon
        )

        assert location2.id == 2

    def test_remove_location(self):
        """Тест удаления локации."""
        manager = LocationManager()
        polygon = [(10, 10), (10, 20), (20, 20), (20, 10)]
        location = manager.create_location(
            name="Test Location",
            danger_level=3,
            polygon=polygon
        )

        location_id = location.id
        manager.remove_location(location_id)

        assert manager.get_location(location_id) is None

    def test_get_location_at(self):
        """Тест поиска локации по координатам."""
        manager = LocationManager()

        polygon1 = [(10, 10), (10, 20), (20, 20), (20, 10)]
        location1 = manager.create_location(
            name="Location 1",
            danger_level=2,
            polygon=polygon1
        )

        polygon2 = [(30, 30), (30, 40), (40, 40), (40, 30)]
        location2 = manager.create_location(
            name="Location 2",
            danger_level=4,
            polygon=polygon2
        )

        # Точка в первой локации
        assert manager.get_location_at(15, 15) == location1

        # Точка во второй локации
        assert manager.get_location_at(35, 35) == location2

        # Точка вне локаций
        assert manager.get_location_at(50, 50) is None

    def test_get_all_locations(self):
        """Тест получения всех локаций."""
        manager = LocationManager()

        polygon = [(10, 10), (10, 20), (20, 20), (20, 10)]
        manager.create_location("Location 1", 2, polygon)
        manager.create_location("Location 2", 3, polygon)
        manager.create_location("Location 3", 4, polygon)

        locations = manager.get_all_locations()
        assert len(locations) == 3

    def test_rasterize_to_map(self):
        """Тест растеризации локаций на карту."""
        manager = LocationManager()
        zone_map = ZoneMap(width=100, height=100)

        polygon = [(10, 10), (10, 20), (20, 20), (20, 10)]
        location = manager.create_location(
            name="Test Location",
            danger_level=3,
            polygon=polygon
        )

        manager.rasterize_to_map(zone_map)

        # Проверяем, что внутри полигона установлен ID локации
        assert zone_map.get_location_id(15, 15) == location.id

        # Проверяем, что снаружи ID = 0
        assert zone_map.get_location_id(5, 5) == 0

    def test_get_locations_by_danger_level(self):
        """Тест фильтрации локаций по уровню опасности."""
        manager = LocationManager()
        polygon = [(10, 10), (10, 20), (20, 20), (20, 10)]

        manager.create_location("Low Danger", 1, polygon)
        manager.create_location("Medium Danger 1", 3, polygon)
        manager.create_location("Medium Danger 2", 3, polygon)
        manager.create_location("High Danger", 5, polygon)

        level_3_locations = manager.get_locations_by_danger_level(3)
        assert len(level_3_locations) == 2

        level_1_locations = manager.get_locations_by_danger_level(1)
        assert len(level_1_locations) == 1

    def test_clear_all(self):
        """Тест очистки всех локаций."""
        manager = LocationManager()
        polygon = [(10, 10), (10, 20), (20, 20), (20, 10)]

        manager.create_location("Location 1", 2, polygon)
        manager.create_location("Location 2", 3, polygon)

        manager.clear_all()

        assert len(manager.get_all_locations()) == 0
