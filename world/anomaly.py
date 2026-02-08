"""
Аномалии на карте Зоны.
"""

import os
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import yaml

from core.enums import AnomalyType, DamageType
from core.events import AnomalyRemovedEvent, AnomalySpawnedEvent
from core.exceptions import ConfigError
from world.rasterize import rasterize_circle
from world.zone_map import ZoneMap


@dataclass(frozen=True)
class AnomalyConfig:
    """Конфигурация типа аномалии, загружаемая из YAML."""
    id: int
    name: str
    damage_type: DamageType
    base_damage: float
    artifact_type: str


class AnomalyRegistry:
    """Реестр типов аномалий."""

    def __init__(self, config_path: str | None = None) -> None:
        """
        Инициализирует реестр аномалий.

        Args:
            config_path: Путь к файлу конфигурации. Если None, использует путь по умолчанию.
        """
        if config_path is None:
            config_path = str(Path(__file__).parent.parent / "config" / "anomaly_types.yaml")

        self._configs: dict[AnomalyType, AnomalyConfig] = {}
        self._load_config(config_path)

    def _load_config(self, config_path: str) -> None:
        """
        Загружает конфигурацию из YAML файла.

        Args:
            config_path: Путь к файлу конфигурации

        Raises:
            ConfigError: Если файл не найден или содержит ошибки
        """
        if not os.path.exists(config_path):
            raise ConfigError(f"Anomaly config file not found: {config_path}")

        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
        except Exception as e:
            raise ConfigError(f"Failed to load anomaly config: {e}")

        if 'anomaly_types' not in data:
            raise ConfigError("Missing 'anomaly_types' key in config")

        # Маппинг имён из YAML на enum
        anomaly_map = {
            'burner': AnomalyType.BURNER,
            'electro': AnomalyType.ELECTRO,
            'psi_fog': AnomalyType.PSI_FOG,
            'acid': AnomalyType.ACID,
            'ice_crack': AnomalyType.ICE_CRACK,
        }

        # Маппинг типов урона
        damage_map = {
            'thermal': DamageType.THERMAL,
            'electric': DamageType.ELECTRIC,
            'psi': DamageType.PSI,
            'rupture': DamageType.RUPTURE,
            'kinetic': DamageType.KINETIC,
        }

        for key, anomaly_data in data['anomaly_types'].items():
            if key not in anomaly_map:
                raise ConfigError(f"Unknown anomaly type in config: {key}")

            anomaly_type = anomaly_map[key]
            damage_type_str = anomaly_data.get('damage_type', 'thermal')

            if damage_type_str not in damage_map:
                raise ConfigError(f"Unknown damage type: {damage_type_str}")

            try:
                config = AnomalyConfig(
                    id=anomaly_data['id'],
                    name=anomaly_data['name'],
                    damage_type=damage_map[damage_type_str],
                    base_damage=float(anomaly_data['base_damage']),
                    artifact_type=anomaly_data['artifact_type']
                )
                self._configs[anomaly_type] = config
            except KeyError as e:
                raise ConfigError(f"Missing field in anomaly config for {key}: {e}")

    def get(self, anomaly_type: AnomalyType) -> AnomalyConfig:
        """
        Получает конфигурацию типа аномалии.

        Args:
            anomaly_type: Тип аномалии

        Returns:
            Конфигурация аномалии

        Raises:
            ConfigError: Если тип аномалии не найден
        """
        if anomaly_type not in self._configs:
            raise ConfigError(f"Anomaly type not found in registry: {anomaly_type}")
        return self._configs[anomaly_type]


@dataclass
class Anomaly:
    """Экземпляр аномалии на карте."""
    id: int
    anomaly_type: AnomalyType
    center_x: int
    center_y: int
    radius: float
    power: float  # Множитель к base_damage
    is_dynamic: bool = False
    is_active: bool = True

    def get_damage(self, registry: AnomalyRegistry) -> tuple[DamageType, float]:
        """
        Возвращает (тип урона, сила урона) для этой аномалии.

        Args:
            registry: Реестр аномалий

        Returns:
            Кортеж (тип урона, сила урона)
        """
        config = registry.get(self.anomaly_type)
        damage = config.base_damage * self.power
        return (config.damage_type, damage)

    def get_affected_mask(self, map_width: int, map_height: int) -> np.ndarray:
        """
        Возвращает булеву маску узлов в радиусе действия.

        Args:
            map_width: Ширина карты
            map_height: Высота карты

        Returns:
            Булев массив [height x width]
        """
        return rasterize_circle(self.center_x, self.center_y, self.radius, map_width, map_height)


class AnomalyManager:
    """Управляет всеми аномалиями на карте."""

    def __init__(self, zone_map: ZoneMap, registry: AnomalyRegistry) -> None:
        """
        Инициализирует менеджер аномалий.

        Args:
            zone_map: Карта Зоны
            registry: Реестр типов аномалий
        """
        self._zone_map = zone_map
        self._registry = registry
        self._anomalies: dict[int, Anomaly] = {}
        self._next_id = 1

    def spawn_anomaly(
        self,
        anomaly_type: AnomalyType,
        cx: int,
        cy: int,
        radius: float,
        power: float,
        is_dynamic: bool = False
    ) -> Anomaly:
        """
        Создаёт новую аномалию на карте.

        Args:
            anomaly_type: Тип аномалии
            cx: X-координата центра
            cy: Y-координата центра
            radius: Радиус аномалии
            power: Сила аномалии (множитель урона)
            is_dynamic: Динамическая ли аномалия

        Returns:
            Созданная аномалия
        """
        anomaly = Anomaly(
            id=self._next_id,
            anomaly_type=anomaly_type,
            center_x=cx,
            center_y=cy,
            radius=radius,
            power=power,
            is_dynamic=is_dynamic,
            is_active=True
        )

        self._anomalies[anomaly.id] = anomaly
        self._next_id += 1

        # Применяем к карте
        self._apply_anomaly_to_map(anomaly)

        return anomaly

    def remove_anomaly(self, anomaly_id: int) -> None:
        """
        Удаляет аномалию с карты.

        Args:
            anomaly_id: ID аномалии
        """
        if anomaly_id not in self._anomalies:
            return

        anomaly = self._anomalies[anomaly_id]

        # Очищаем с карты
        self._clear_anomaly_from_map(anomaly)

        # Удаляем из списка
        del self._anomalies[anomaly_id]

    def get_anomaly(self, anomaly_id: int) -> Anomaly | None:
        """
        Получает аномалию по ID.

        Args:
            anomaly_id: ID аномалии

        Returns:
            Аномалия или None
        """
        return self._anomalies.get(anomaly_id)

    def get_anomaly_at(self, x: int, y: int) -> Anomaly | None:
        """
        Находит аномалию в указанной точке.

        Args:
            x: X-координата
            y: Y-координата

        Returns:
            Аномалия или None
        """
        # Проверяем слой карты
        if not self._zone_map.is_in_bounds(x, y):
            return None

        anomaly_type_value = self._zone_map.anomaly_type[y, x]
        if anomaly_type_value == 0:
            return None

        # Ищем аномалию, содержащую эту точку
        for anomaly in self._anomalies.values():
            if not anomaly.is_active:
                continue

            dx = x - anomaly.center_x
            dy = y - anomaly.center_y
            dist_sq = dx * dx + dy * dy

            if dist_sq <= anomaly.radius * anomaly.radius:
                return anomaly

        return None

    def get_all_anomalies(self) -> list[Anomaly]:
        """
        Возвращает список всех аномалий.

        Returns:
            Список аномалий
        """
        return list(self._anomalies.values())

    def get_active_anomalies(self) -> list[Anomaly]:
        """
        Возвращает список активных аномалий.

        Returns:
            Список активных аномалий
        """
        return [a for a in self._anomalies.values() if a.is_active]

    def sync_to_map(self) -> None:
        """Синхронизирует все аномалии с слоями карты."""
        # Очищаем слои аномалий
        self._zone_map.anomaly_type.fill(0)
        self._zone_map.anomaly_power.fill(0)

        # Применяем все активные аномалии
        for anomaly in self._anomalies.values():
            if anomaly.is_active:
                self._apply_anomaly_to_map(anomaly)

    def _apply_anomaly_to_map(self, anomaly: Anomaly) -> None:
        """
        Применяет аномалию к слоям карты.

        Args:
            anomaly: Аномалия
        """
        power_value = int(np.clip(anomaly.power * 100, 0, 255))
        self._zone_map.apply_anomaly_to_layer(
            anomaly.center_x,
            anomaly.center_y,
            anomaly.radius,
            anomaly.anomaly_type,
            power_value
        )

    def _clear_anomaly_from_map(self, anomaly: Anomaly) -> None:
        """
        Очищает аномалию со слоёв карты.

        Args:
            anomaly: Аномалия
        """
        self._zone_map.clear_anomaly_from_layer(
            anomaly.center_x,
            anomaly.center_y,
            anomaly.radius
        )

    def deactivate_anomaly(self, anomaly_id: int) -> None:
        """
        Деактивирует аномалию (не удаляет, но делает неактивной).

        Args:
            anomaly_id: ID аномалии
        """
        if anomaly_id in self._anomalies:
            anomaly = self._anomalies[anomaly_id]
            anomaly.is_active = False
            self._clear_anomaly_from_map(anomaly)

    def activate_anomaly(self, anomaly_id: int) -> None:
        """
        Активирует ранее деактивированную аномалию.

        Args:
            anomaly_id: ID аномалии
        """
        if anomaly_id in self._anomalies:
            anomaly = self._anomalies[anomaly_id]
            anomaly.is_active = True
            self._apply_anomaly_to_map(anomaly)

    def clear_all(self) -> None:
        """Удаляет все аномалии."""
        self._zone_map.anomaly_type.fill(0)
        self._zone_map.anomaly_power.fill(0)
        self._anomalies.clear()
        self._next_id = 1
