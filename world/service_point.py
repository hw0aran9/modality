"""
Сервисные точки на карте.
"""

import math
from dataclasses import dataclass, field

from core.enums import ServicePointType


@dataclass
class ServicePoint:
    """Сервисная точка на карте."""
    id: int
    name: str
    sp_type: ServicePointType
    x: int
    y: int
    location_id: int
    properties: dict = field(default_factory=dict)
    # properties может содержать: price_modifier, available_items, heal_rate и т.д.

    def distance_to(self, x: int, y: int) -> float:
        """
        Вычисляет расстояние до точки.

        Args:
            x: X-координата
            y: Y-координата

        Returns:
            Евклидово расстояние
        """
        dx = self.x - x
        dy = self.y - y
        return math.sqrt(dx * dx + dy * dy)


class ServicePointManager:
    """Управляет сервисными точками на карте."""

    def __init__(self) -> None:
        """Инициализирует менеджер сервисных точек."""
        self._service_points: dict[int, ServicePoint] = {}
        self._next_id = 1
        # Индекс для быстрого поиска по типу
        self._type_index: dict[ServicePointType, list[int]] = {}
        # Индекс для быстрого поиска по локации
        self._location_index: dict[int, list[int]] = {}

    def add_service_point(self, sp: ServicePoint) -> None:
        """
        Добавляет сервисную точку.

        Args:
            sp: Сервисная точка
        """
        self._service_points[sp.id] = sp

        # Обновляем индекс по типам
        if sp.sp_type not in self._type_index:
            self._type_index[sp.sp_type] = []
        self._type_index[sp.sp_type].append(sp.id)

        # Обновляем индекс по локациям
        if sp.location_id not in self._location_index:
            self._location_index[sp.location_id] = []
        self._location_index[sp.location_id].append(sp.id)

        # Обновляем счётчик ID
        if sp.id >= self._next_id:
            self._next_id = sp.id + 1

    def create_service_point(
        self,
        name: str,
        sp_type: ServicePointType,
        x: int,
        y: int,
        location_id: int,
        properties: dict | None = None
    ) -> ServicePoint:
        """
        Создаёт и добавляет новую сервисную точку с автоматическим ID.

        Args:
            name: Название точки
            sp_type: Тип сервисной точки
            x: X-координата
            y: Y-координата
            location_id: ID локации
            properties: Дополнительные свойства

        Returns:
            Созданная сервисная точка
        """
        sp = ServicePoint(
            id=self._next_id,
            name=name,
            sp_type=sp_type,
            x=x,
            y=y,
            location_id=location_id,
            properties=properties or {}
        )
        self.add_service_point(sp)
        return sp

    def remove_service_point(self, sp_id: int) -> None:
        """
        Удаляет сервисную точку.

        Args:
            sp_id: ID сервисной точки
        """
        if sp_id in self._service_points:
            sp = self._service_points[sp_id]

            # Удаляем из индекса типов
            if sp.sp_type in self._type_index:
                self._type_index[sp.sp_type].remove(sp_id)

            # Удаляем из индекса локаций
            if sp.location_id in self._location_index:
                self._location_index[sp.location_id].remove(sp_id)

            del self._service_points[sp_id]

    def get_service_point(self, sp_id: int) -> ServicePoint | None:
        """
        Получает сервисную точку по ID.

        Args:
            sp_id: ID сервисной точки

        Returns:
            Сервисная точка или None
        """
        return self._service_points.get(sp_id)

    def get_by_type(self, sp_type: ServicePointType) -> list[ServicePoint]:
        """
        Возвращает все сервисные точки указанного типа.

        Args:
            sp_type: Тип сервисной точки

        Returns:
            Список сервисных точек
        """
        sp_ids = self._type_index.get(sp_type, [])
        return [self._service_points[sp_id] for sp_id in sp_ids if sp_id in self._service_points]

    def get_by_location(self, location_id: int) -> list[ServicePoint]:
        """
        Возвращает все сервисные точки в указанной локации.

        Args:
            location_id: ID локации

        Returns:
            Список сервисных точек
        """
        sp_ids = self._location_index.get(location_id, [])
        return [self._service_points[sp_id] for sp_id in sp_ids if sp_id in self._service_points]

    def get_nearest(
        self,
        x: int,
        y: int,
        sp_type: ServicePointType | None = None
    ) -> ServicePoint | None:
        """
        Находит ближайшую сервисную точку к указанным координатам.

        Args:
            x: X-координата
            y: Y-координата
            sp_type: Тип сервисной точки (если None, ищет среди всех)

        Returns:
            Ближайшая сервисная точка или None
        """
        # Определяем список точек для поиска
        if sp_type is not None:
            candidates = self.get_by_type(sp_type)
        else:
            candidates = list(self._service_points.values())

        if not candidates:
            return None

        # Находим ближайшую
        nearest = min(candidates, key=lambda sp: sp.distance_to(x, y))
        return nearest

    def get_all_service_points(self) -> list[ServicePoint]:
        """
        Возвращает список всех сервисных точек.

        Returns:
            Список сервисных точек
        """
        return list(self._service_points.values())

    def get_in_radius(
        self,
        x: int,
        y: int,
        radius: float,
        sp_type: ServicePointType | None = None
    ) -> list[ServicePoint]:
        """
        Возвращает все сервисные точки в радиусе от указанных координат.

        Args:
            x: X-координата центра
            y: Y-координата центра
            radius: Радиус поиска
            sp_type: Тип сервисной точки (если None, ищет среди всех)

        Returns:
            Список сервисных точек в радиусе
        """
        # Определяем список точек для поиска
        if sp_type is not None:
            candidates = self.get_by_type(sp_type)
        else:
            candidates = list(self._service_points.values())

        # Фильтруем по расстоянию
        return [sp for sp in candidates if sp.distance_to(x, y) <= radius]

    def clear_all(self) -> None:
        """Удаляет все сервисные точки."""
        self._service_points.clear()
        self._type_index.clear()
        self._location_index.clear()
        self._next_id = 1
