"""
Локации на карте Зоны.
"""

from dataclasses import dataclass, field

from matplotlib.path import Path

from world.zone_map import ZoneMap


@dataclass
class Location:
    """
    Локация — область карты, заданная полигоном.
    """
    id: int
    name: str
    danger_level: int  # 1-5
    polygon: list[tuple[int, int]]  # Вершины замкнутого полигона
    _path: Path | None = field(default=None, init=False, repr=False)

    def __post_init__(self) -> None:
        """Инициализирует Path для оптимизации point-in-polygon проверок."""
        if len(self.polygon) >= 3:
            self._path = Path(self.polygon)

    def contains_point(self, x: int, y: int) -> bool:
        """
        Проверяет, находится ли точка внутри полигона локации.

        Args:
            x: X-координата
            y: Y-координата

        Returns:
            True, если точка внутри полигона
        """
        if self._path is None:
            return False
        return self._path.contains_point((x, y))

    def get_bounding_box(self) -> tuple[int, int, int, int]:
        """
        Возвращает ограничивающий прямоугольник локации.

        Returns:
            Кортеж (min_x, min_y, max_x, max_y)
        """
        if not self.polygon:
            return (0, 0, 0, 0)

        xs = [v[0] for v in self.polygon]
        ys = [v[1] for v in self.polygon]

        return (min(xs), min(ys), max(xs), max(ys))


class LocationManager:
    """Управляет всеми локациями на карте."""

    def __init__(self) -> None:
        """Инициализирует менеджер локаций."""
        self._locations: dict[int, Location] = {}
        self._next_id = 1

    def add_location(self, location: Location) -> None:
        """
        Добавляет локацию.

        Args:
            location: Локация для добавления
        """
        self._locations[location.id] = location
        # Обновляем счётчик ID
        if location.id >= self._next_id:
            self._next_id = location.id + 1

    def create_location(
        self,
        name: str,
        danger_level: int,
        polygon: list[tuple[int, int]]
    ) -> Location:
        """
        Создаёт и добавляет новую локацию с автоматическим ID.

        Args:
            name: Название локации
            danger_level: Уровень опасности (1-5)
            polygon: Вершины полигона

        Returns:
            Созданная локация
        """
        location = Location(
            id=self._next_id,
            name=name,
            danger_level=danger_level,
            polygon=polygon
        )
        self.add_location(location)
        return location

    def remove_location(self, location_id: int) -> None:
        """
        Удаляет локацию.

        Args:
            location_id: ID локации
        """
        if location_id in self._locations:
            del self._locations[location_id]

    def get_location(self, location_id: int) -> Location | None:
        """
        Получает локацию по ID.

        Args:
            location_id: ID локации

        Returns:
            Локация или None, если не найдена
        """
        return self._locations.get(location_id)

    def get_location_at(self, x: int, y: int) -> Location | None:
        """
        Находит локацию, содержащую указанную точку.

        Args:
            x: X-координата
            y: Y-координата

        Returns:
            Локация или None, если точка не принадлежит ни одной локации
        """
        # Проверяем все локации (можно оптимизировать через spatial index)
        for location in self._locations.values():
            if location.contains_point(x, y):
                return location
        return None

    def get_all_locations(self) -> list[Location]:
        """
        Возвращает список всех локаций.

        Returns:
            Список локаций
        """
        return list(self._locations.values())

    def rasterize_to_map(self, zone_map: ZoneMap) -> None:
        """
        Растеризует все полигоны локаций в слой location_id карты.

        Args:
            zone_map: Карта для растеризации
        """
        # Очищаем слой location_id
        zone_map.location_id.fill(0)

        # Растеризуем каждую локацию
        for location in self._locations.values():
            zone_map.assign_location_to_polygon(location.polygon, location.id)

    def get_locations_by_danger_level(self, danger_level: int) -> list[Location]:
        """
        Возвращает все локации с указанным уровнем опасности.

        Args:
            danger_level: Уровень опасности

        Returns:
            Список локаций
        """
        return [
            loc for loc in self._locations.values()
            if loc.danger_level == danger_level
        ]

    def clear_all(self) -> None:
        """Удаляет все локации."""
        self._locations.clear()
        self._next_id = 1
