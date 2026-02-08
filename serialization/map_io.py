"""
Сохранение и загрузка карты Зоны.
"""

from pathlib import Path

import numpy as np
import yaml

from core.enums import AnomalyType, POIType, ServicePointType, TerrainType
from world.anomaly import Anomaly
from world.location import Location
from world.poi import PointOfInterest
from world.service_point import ServicePoint
from world.zone_map import ZoneMap


class MapIO:
    """Сохранение и загрузка карты."""

    @staticmethod
    def save_map(
        zone_map: ZoneMap,
        locations: list[Location],
        pois: list[PointOfInterest],
        anomalies: list[Anomaly],
        service_points: list[ServicePoint],
        filepath: str
    ) -> None:
        """
        Сохраняет карту в .npz (NumPy-слои) + .yaml (метаданные).

        Формат:
        - {name}_layers.npz — все NumPy-слои
        - {name}_meta.yaml — локации, POI, аномалии, сервисные точки

        Args:
            zone_map: Карта для сохранения
            locations: Список локаций
            pois: Список точек интереса
            anomalies: Список аномалий
            service_points: Список сервисных точек
            filepath: Базовый путь для сохранения (без расширения)
        """
        base_path = Path(filepath)
        layers_path = base_path.with_name(f"{base_path.stem}_layers.npz")
        meta_path = base_path.with_name(f"{base_path.stem}_meta.yaml")

        # Сохраняем слои NumPy
        np.savez_compressed(
            layers_path,
            terrain=zone_map.terrain,
            elevation=zone_map.elevation,
            passability=zone_map.passability,
            anomaly_type=zone_map.anomaly_type,
            anomaly_power=zone_map.anomaly_power,
            location_id=zone_map.location_id,
            width=zone_map.width,
            height=zone_map.height
        )

        # Подготавливаем метаданные
        meta = {
            'map_info': {
                'width': zone_map.width,
                'height': zone_map.height
            },
            'locations': [
                {
                    'id': loc.id,
                    'name': loc.name,
                    'danger_level': loc.danger_level,
                    'polygon': [list(v) for v in loc.polygon]
                }
                for loc in locations
            ],
            'pois': [
                {
                    'id': poi.id,
                    'name': poi.name,
                    'poi_type': poi.poi_type.name,
                    'parent_location_id': poi.parent_location_id,
                    'polygon': [list(v) for v in poi.polygon],
                    'loot_table': poi.loot_table
                }
                for poi in pois
            ],
            'anomalies': [
                {
                    'id': anomaly.id,
                    'anomaly_type': anomaly.anomaly_type.name,
                    'center_x': anomaly.center_x,
                    'center_y': anomaly.center_y,
                    'radius': float(anomaly.radius),
                    'power': float(anomaly.power),
                    'is_dynamic': anomaly.is_dynamic,
                    'is_active': anomaly.is_active
                }
                for anomaly in anomalies
            ],
            'service_points': [
                {
                    'id': sp.id,
                    'name': sp.name,
                    'sp_type': sp.sp_type.name,
                    'x': sp.x,
                    'y': sp.y,
                    'location_id': sp.location_id,
                    'properties': sp.properties
                }
                for sp in service_points
            ]
        }

        # Сохраняем метаданные
        with open(meta_path, 'w', encoding='utf-8') as f:
            yaml.dump(meta, f, allow_unicode=True, default_flow_style=False)

    @staticmethod
    def load_map(filepath: str) -> tuple[
        ZoneMap,
        list[Location],
        list[PointOfInterest],
        list[Anomaly],
        list[ServicePoint]
    ]:
        """
        Загружает карту из файлов.

        Args:
            filepath: Базовый путь для загрузки (без расширения)

        Returns:
            Кортеж (zone_map, locations, pois, anomalies, service_points)
        """
        base_path = Path(filepath)
        layers_path = base_path.with_name(f"{base_path.stem}_layers.npz")
        meta_path = base_path.with_name(f"{base_path.stem}_meta.yaml")

        # Загружаем слои NumPy
        with np.load(layers_path) as data:
            width = int(data['width'])
            height = int(data['height'])

            zone_map = ZoneMap(width, height)
            zone_map.terrain = data['terrain']
            zone_map.elevation = data['elevation']
            zone_map.passability = data['passability']
            zone_map.anomaly_type = data['anomaly_type']
            zone_map.anomaly_power = data['anomaly_power']
            zone_map.location_id = data['location_id']

        # Загружаем метаданные
        with open(meta_path, 'r', encoding='utf-8') as f:
            meta = yaml.safe_load(f)

        # Восстанавливаем локации
        locations = [
            Location(
                id=loc_data['id'],
                name=loc_data['name'],
                danger_level=loc_data['danger_level'],
                polygon=[tuple(v) for v in loc_data['polygon']]
            )
            for loc_data in meta.get('locations', [])
        ]

        # Восстанавливаем POI
        pois = [
            PointOfInterest(
                id=poi_data['id'],
                name=poi_data['name'],
                poi_type=POIType[poi_data['poi_type']],
                parent_location_id=poi_data['parent_location_id'],
                polygon=[tuple(v) for v in poi_data['polygon']],
                loot_table=poi_data.get('loot_table')
            )
            for poi_data in meta.get('pois', [])
        ]

        # Восстанавливаем аномалии
        anomalies = [
            Anomaly(
                id=anomaly_data['id'],
                anomaly_type=AnomalyType[anomaly_data['anomaly_type']],
                center_x=anomaly_data['center_x'],
                center_y=anomaly_data['center_y'],
                radius=float(anomaly_data['radius']),
                power=float(anomaly_data['power']),
                is_dynamic=anomaly_data.get('is_dynamic', False),
                is_active=anomaly_data.get('is_active', True)
            )
            for anomaly_data in meta.get('anomalies', [])
        ]

        # Восстанавливаем сервисные точки
        service_points = [
            ServicePoint(
                id=sp_data['id'],
                name=sp_data['name'],
                sp_type=ServicePointType[sp_data['sp_type']],
                x=sp_data['x'],
                y=sp_data['y'],
                location_id=sp_data['location_id'],
                properties=sp_data.get('properties', {})
            )
            for sp_data in meta.get('service_points', [])
        ]

        return zone_map, locations, pois, anomalies, service_points

    @staticmethod
    def export_map_info(
        zone_map: ZoneMap,
        locations: list[Location],
        filepath: str
    ) -> None:
        """
        Экспортирует информацию о карте в текстовый формат для отладки.

        Args:
            zone_map: Карта
            locations: Список локаций
            filepath: Путь для сохранения
        """
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write("=== ZONE MAP INFO ===\n\n")
            f.write(f"Dimensions: {zone_map.width}x{zone_map.height}\n")
            f.write(f"Total cells: {zone_map.width * zone_map.height:,}\n\n")

            # Статистика по типам местности
            f.write("=== TERRAIN STATISTICS ===\n")
            unique, counts = np.unique(zone_map.terrain, return_counts=True)
            for terrain_value, count in zip(unique, counts):
                try:
                    terrain_type = TerrainType(terrain_value)
                    percentage = (count / (zone_map.width * zone_map.height)) * 100
                    f.write(f"{terrain_type.name}: {count:,} cells ({percentage:.2f}%)\n")
                except ValueError:
                    f.write(f"Unknown terrain {terrain_value}: {count:,} cells\n")

            # Статистика по высотам
            f.write("\n=== ELEVATION STATISTICS ===\n")
            f.write(f"Min elevation: {zone_map.elevation.min():.2f}\n")
            f.write(f"Max elevation: {zone_map.elevation.max():.2f}\n")
            f.write(f"Mean elevation: {zone_map.elevation.mean():.2f}\n")

            # Информация о локациях
            f.write(f"\n=== LOCATIONS ({len(locations)}) ===\n")
            for loc in locations:
                bbox = loc.get_bounding_box()
                f.write(f"\nLocation #{loc.id}: {loc.name}\n")
                f.write(f"  Danger Level: {loc.danger_level}\n")
                f.write(f"  Bounding Box: {bbox}\n")
                f.write(f"  Polygon vertices: {len(loc.polygon)}\n")

            # Статистика по аномалиям
            anomaly_count = np.count_nonzero(zone_map.anomaly_type)
            f.write(f"\n=== ANOMALIES ===\n")
            f.write(f"Cells affected by anomalies: {anomaly_count:,}\n")
            if anomaly_count > 0:
                unique_anomalies, counts = np.unique(
                    zone_map.anomaly_type[zone_map.anomaly_type > 0],
                    return_counts=True
                )
                for anom_value, count in zip(unique_anomalies, counts):
                    try:
                        anom_type = AnomalyType(anom_value)
                        f.write(f"  {anom_type.name}: {count:,} cells\n")
                    except ValueError:
                        f.write(f"  Unknown anomaly {anom_value}: {count:,} cells\n")
