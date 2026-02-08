"""
Демонстрация функциональности Фазы 1.
"""

from core.enums import AnomalyType, TerrainType
from world.anomaly import AnomalyManager, AnomalyRegistry
from world.location import LocationManager
from world.pathfinding import Pathfinder
from world.poi import POIManager
from world.service_point import ServicePointManager
from world.terrain import TerrainRegistry
from world.zone_map import ZoneMap
from serialization.map_io import MapIO


def demo_basic_map():
    """Демонстрация создания и работы с картой."""
    print("=== Демонстрация базовой карты ===\n")

    # Создаём карту меньшего размера для демонстрации
    zone_map = ZoneMap(width=200, height=200)
    print(f"Создана карта {zone_map.width}x{zone_map.height}")

    # Создаём лесную зону
    forest_polygon = [(50, 50), (50, 100), (100, 100), (100, 50)]
    zone_map.fill_terrain_polygon(forest_polygon, TerrainType.FOREST)
    print(f"Создана лесная зона: {forest_polygon}")

    # Создаём водоём
    water_polygon = [(120, 120), (120, 150), (150, 150), (150, 120)]
    zone_map.fill_terrain_polygon(water_polygon, TerrainType.DEEP_WATER)
    print(f"Создан водоём: {water_polygon}")

    # Устанавливаем высоты
    zone_map.fill_elevation_polygon([(10, 10), (10, 30), (30, 30), (30, 10)], 10.0)
    print("Установлены высоты для холма")

    print()


def demo_locations():
    """Демонстрация работы с локациями."""
    print("=== Демонстрация локаций ===\n")

    zone_map = ZoneMap(width=200, height=200)
    location_manager = LocationManager()

    # Создаём локацию
    location = location_manager.create_location(
        name="Заброшенная фабрика",
        danger_level=4,
        polygon=[(50, 50), (50, 100), (100, 100), (100, 50)]
    )
    print(f"Создана локация: {location.name} (опасность: {location.danger_level})")

    # Растеризуем на карту
    location_manager.rasterize_to_map(zone_map)
    print(f"Локация растеризована на карту")

    # Проверяем точку
    loc_at_point = location_manager.get_location_at(75, 75)
    if loc_at_point:
        print(f"В точке (75, 75) находится: {loc_at_point.name}")

    print()


def demo_anomalies():
    """Демонстрация работы с аномалиями."""
    print("=== Демонстрация аномалий ===\n")

    zone_map = ZoneMap(width=200, height=200)
    registry = AnomalyRegistry()
    anomaly_manager = AnomalyManager(zone_map, registry)

    # Создаём аномалию "Жарка"
    burner = anomaly_manager.spawn_anomaly(
        anomaly_type=AnomalyType.BURNER,
        cx=100,
        cy=100,
        radius=15.0,
        power=1.5
    )
    print(f"Создана аномалия: {registry.get(burner.anomaly_type).name}")
    print(f"  Центр: ({burner.center_x}, {burner.center_y})")
    print(f"  Радиус: {burner.radius}")
    print(f"  Сила: {burner.power}")

    damage_type, damage = burner.get_damage(registry)
    print(f"  Урон: {damage} ({damage_type.name})")

    # Создаём ещё одну аномалию
    electro = anomaly_manager.spawn_anomaly(
        anomaly_type=AnomalyType.ELECTRO,
        cx=50,
        cy=50,
        radius=10.0,
        power=1.0
    )
    print(f"\nСоздана аномалия: {registry.get(electro.anomaly_type).name}")

    print(f"\nВсего аномалий на карте: {len(anomaly_manager.get_all_anomalies())}")

    print()


def demo_pathfinding():
    """Демонстрация поиска пути."""
    print("=== Демонстрация pathfinding ===\n")

    zone_map = ZoneMap(width=100, height=100)
    terrain_registry = TerrainRegistry()

    # Заполняем карту проходимой местностью
    for y in range(1, 99):
        for x in range(1, 99):
            zone_map.set_terrain(x, y, TerrainType.GROUND)

    # Создаём препятствие
    for y in range(20, 80):
        zone_map.set_terrain(50, y, TerrainType.DEEP_WATER)

    zone_map.recompute_passability(terrain_registry)

    # Ищем путь
    pathfinder = Pathfinder(zone_map, terrain_registry=terrain_registry)
    result = pathfinder.find_path(10, 50, 90, 50)

    if result.found:
        print(f"Путь найден!")
        print(f"  Длина пути: {len(result.path)} узлов")
        print(f"  Стоимость: {result.total_cost:.2f}")
        print(f"  Исследовано узлов: {result.nodes_explored}")
        print(f"  Начало: {result.path[0]}")
        print(f"  Конец: {result.path[-1]}")
    else:
        print("Путь не найден")

    print()


def demo_serialization():
    """Демонстрация сохранения и загрузки карты."""
    print("=== Демонстрация сериализации ===\n")

    # Создаём карту с данными
    zone_map = ZoneMap(width=100, height=100)
    location_manager = LocationManager()
    poi_manager = POIManager()
    service_manager = ServicePointManager()
    registry = AnomalyRegistry()
    anomaly_manager = AnomalyManager(zone_map, registry)

    # Добавляем локацию
    location = location_manager.create_location(
        name="Тестовая локация",
        danger_level=3,
        polygon=[(10, 10), (10, 30), (30, 30), (30, 10)]
    )

    # Добавляем аномалию
    anomaly_manager.spawn_anomaly(
        AnomalyType.BURNER, 50, 50, 10.0, 1.5
    )

    print("Создана тестовая карта с локацией и аномалией")

    # Сохраняем
    filepath = "test_map"
    MapIO.save_map(
        zone_map,
        location_manager.get_all_locations(),
        poi_manager.get_all_pois(),
        anomaly_manager.get_all_anomalies(),
        service_manager.get_all_service_points(),
        filepath
    )
    print(f"Карта сохранена в {filepath}_layers.npz и {filepath}_meta.yaml")

    # Загружаем
    loaded_map, loaded_locs, loaded_pois, loaded_anomalies, loaded_sps = MapIO.load_map(filepath)
    print(f"Карта загружена:")
    print(f"  Размер: {loaded_map.width}x{loaded_map.height}")
    print(f"  Локаций: {len(loaded_locs)}")
    print(f"  Аномалий: {len(loaded_anomalies)}")

    print()


def main():
    """Главная функция демонстрации."""
    print("=" * 60)
    print("MODALITY - Фаза 1: Ядро и карта")
    print("Демонстрация функциональности")
    print("=" * 60)
    print()

    demo_basic_map()
    demo_locations()
    demo_anomalies()
    demo_pathfinding()
    demo_serialization()

    print("=" * 60)
    print("Демонстрация завершена!")
    print("=" * 60)


if __name__ == "__main__":
    main()
