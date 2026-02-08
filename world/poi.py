"""
Точки интереса (POI) на карте.
"""

from dataclasses import dataclass, field

from matplotlib.path import Path

from core.enums import POIType


@dataclass
class PointOfInterest:
    """Точка интереса (подлокация) внутри локации."""
    id: int
    name: str
    poi_type: POIType
    parent_location_id: int
    polygon: list[tuple[int, int]]
    loot_table: list[dict] | None = None  # Для интересных объектов
    _path: Path | None = field(default=None, init=False, repr=False)
    _danger_level: int | None = field(default=None, init=False, repr=False)

    def __post_init__(self) -> None:
        """Инициализирует Path для оптимизации point-in-polygon проверок."""
        if len(self.polygon) >= 3:
            self._path = Path(self.polygon)

    @property
    def danger_level(self) -> int:
        """
        Наследует уровень опасности родительской локации.

        Returns:
            Уровень опасности (кэшируется)
        """
        # В реальной реализации нужно получать из LocationManager
        # Пока возвращаем кэшированное значение или 1 по умолчанию
        return self._danger_level if self._danger_level is not None else 1

    def set_danger_level(self, level: int) -> None:
        """
        Устанавливает уровень опасности (для кэширования).

        Args:
            level: Уровень опасности
        """
        self._danger_level = level

    def contains_point(self, x: int, y: int) -> bool:
        """
        Проверяет, находится ли точка внутри POI.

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
        Возвращает ограничивающий прямоугольник POI.

        Returns:
            Кортеж (min_x, min_y, max_x, max_y)
        """
        if not self.polygon:
            return (0, 0, 0, 0)

        xs = [v[0] for v in self.polygon]
        ys = [v[1] for v in self.polygon]

        return (min(xs), min(ys), max(xs), max(ys))


class POIManager:
    """Управляет точками интереса на карте."""

    def __init__(self) -> None:
        """Инициализирует менеджер POI."""
        self._pois: dict[int, PointOfInterest] = {}
        self._next_id = 1
        # Индекс для быстрого поиска POI по локации
        self._location_index: dict[int, list[int]] = {}

    def add_poi(self, poi: PointOfInterest) -> None:
        """
        Добавляет точку интереса.

        Args:
            poi: Точка интереса
        """
        self._pois[poi.id] = poi

        # Обновляем индекс по локациям
        if poi.parent_location_id not in self._location_index:
            self._location_index[poi.parent_location_id] = []
        self._location_index[poi.parent_location_id].append(poi.id)

        # Обновляем счётчик ID
        if poi.id >= self._next_id:
            self._next_id = poi.id + 1

    def create_poi(
        self,
        name: str,
        poi_type: POIType,
        parent_location_id: int,
        polygon: list[tuple[int, int]],
        loot_table: list[dict] | None = None
    ) -> PointOfInterest:
        """
        Создаёт и добавляет новую точку интереса с автоматическим ID.

        Args:
            name: Название POI
            poi_type: Тип POI
            parent_location_id: ID родительской локации
            polygon: Вершины полигона
            loot_table: Таблица лута (опционально)

        Returns:
            Созданная точка интереса
        """
        poi = PointOfInterest(
            id=self._next_id,
            name=name,
            poi_type=poi_type,
            parent_location_id=parent_location_id,
            polygon=polygon,
            loot_table=loot_table
        )
        self.add_poi(poi)
        return poi

    def remove_poi(self, poi_id: int) -> None:
        """
        Удаляет точку интереса.

        Args:
            poi_id: ID точки интереса
        """
        if poi_id in self._pois:
            poi = self._pois[poi_id]
            # Удаляем из индекса
            if poi.parent_location_id in self._location_index:
                self._location_index[poi.parent_location_id].remove(poi_id)
            del self._pois[poi_id]

    def get_poi(self, poi_id: int) -> PointOfInterest | None:
        """
        Получает POI по ID.

        Args:
            poi_id: ID точки интереса

        Returns:
            Точка интереса или None
        """
        return self._pois.get(poi_id)

    def get_pois_in_location(self, location_id: int) -> list[PointOfInterest]:
        """
        Возвращает все POI в указанной локации.

        Args:
            location_id: ID локации

        Returns:
            Список точек интереса
        """
        poi_ids = self._location_index.get(location_id, [])
        return [self._pois[poi_id] for poi_id in poi_ids if poi_id in self._pois]

    def get_poi_at(self, x: int, y: int) -> PointOfInterest | None:
        """
        Находит POI, содержащую указанную точку.

        Args:
            x: X-координата
            y: Y-координата

        Returns:
            Точка интереса или None
        """
        for poi in self._pois.values():
            if poi.contains_point(x, y):
                return poi
        return None

    def get_all_pois(self) -> list[PointOfInterest]:
        """
        Возвращает список всех POI.

        Returns:
            Список точек интереса
        """
        return list(self._pois.values())

    def get_pois_by_type(self, poi_type: POIType) -> list[PointOfInterest]:
        """
        Возвращает все POI указанного типа.

        Args:
            poi_type: Тип POI

        Returns:
            Список точек интереса
        """
        return [poi for poi in self._pois.values() if poi.poi_type == poi_type]

    def clear_all(self) -> None:
        """Удаляет все POI."""
        self._pois.clear()
        self._location_index.clear()
        self._next_id = 1

    def sync_danger_levels(self, location_manager: 'LocationManager') -> None:
        """
        Синхронизирует уровни опасности POI с их родительскими локациями.

        Args:
            location_manager: Менеджер локаций
        """
        from world.location import LocationManager

        for poi in self._pois.values():
            location = location_manager.get_location(poi.parent_location_id)
            if location:
                poi.set_danger_level(location.danger_level)
