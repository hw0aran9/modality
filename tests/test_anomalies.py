"""
Тесты для аномалий.
"""

import pytest
import numpy as np

from core.enums import AnomalyType, DamageType
from world.anomaly import Anomaly, AnomalyManager, AnomalyRegistry
from world.zone_map import ZoneMap


class TestAnomalyRegistry:
    """Тесты для AnomalyRegistry."""

    def test_load_config(self):
        """Тест загрузки конфигурации аномалий."""
        registry = AnomalyRegistry()

        # Проверяем, что все типы аномалий загружены
        burner = registry.get(AnomalyType.BURNER)
        assert burner.name == "Жарка"
        assert burner.damage_type == DamageType.THERMAL
        assert burner.base_damage == 15

        electro = registry.get(AnomalyType.ELECTRO)
        assert electro.name == "Электроловушка"
        assert electro.damage_type == DamageType.ELECTRIC


class TestAnomaly:
    """Тесты для класса Anomaly."""

    def test_anomaly_creation(self):
        """Тест создания аномалии."""
        anomaly = Anomaly(
            id=1,
            anomaly_type=AnomalyType.BURNER,
            center_x=50,
            center_y=50,
            radius=10.0,
            power=1.5,
            is_dynamic=False,
            is_active=True
        )

        assert anomaly.id == 1
        assert anomaly.anomaly_type == AnomalyType.BURNER
        assert anomaly.center_x == 50
        assert anomaly.center_y == 50
        assert anomaly.radius == 10.0
        assert anomaly.power == 1.5

    def test_get_damage(self):
        """Тест вычисления урона аномалии."""
        registry = AnomalyRegistry()
        anomaly = Anomaly(
            id=1,
            anomaly_type=AnomalyType.BURNER,
            center_x=50,
            center_y=50,
            radius=10.0,
            power=2.0
        )

        damage_type, damage = anomaly.get_damage(registry)

        assert damage_type == DamageType.THERMAL
        assert damage == 15 * 2.0  # base_damage * power

    def test_get_affected_mask(self):
        """Тест получения маски затронутых узлов."""
        anomaly = Anomaly(
            id=1,
            anomaly_type=AnomalyType.BURNER,
            center_x=50,
            center_y=50,
            radius=5.0,
            power=1.0
        )

        mask = anomaly.get_affected_mask(100, 100)

        assert mask.shape == (100, 100)
        assert mask.dtype == bool

        # Центр должен быть затронут
        assert mask[50, 50]

        # Точка за пределами радиуса не должна быть затронута
        assert not mask[60, 60]


class TestAnomalyManager:
    """Тесты для AnomalyManager."""

    def test_spawn_anomaly(self):
        """Тест создания аномалии."""
        zone_map = ZoneMap(width=100, height=100)
        registry = AnomalyRegistry()
        manager = AnomalyManager(zone_map, registry)

        anomaly = manager.spawn_anomaly(
            anomaly_type=AnomalyType.BURNER,
            cx=50,
            cy=50,
            radius=5.0,
            power=1.5
        )

        assert anomaly.id == 1
        assert anomaly.anomaly_type == AnomalyType.BURNER

        # Проверяем, что аномалия применена к карте
        assert zone_map.anomaly_type[50, 50] == AnomalyType.BURNER.value
        assert zone_map.anomaly_power[50, 50] > 0

    def test_remove_anomaly(self):
        """Тест удаления аномалии."""
        zone_map = ZoneMap(width=100, height=100)
        registry = AnomalyRegistry()
        manager = AnomalyManager(zone_map, registry)

        anomaly = manager.spawn_anomaly(
            anomaly_type=AnomalyType.BURNER,
            cx=50,
            cy=50,
            radius=5.0,
            power=1.5
        )

        anomaly_id = anomaly.id
        manager.remove_anomaly(anomaly_id)

        # Проверяем, что аномалия удалена
        assert manager.get_anomaly(anomaly_id) is None

        # Проверяем, что слои карты очищены
        assert zone_map.anomaly_type[50, 50] == 0
        assert zone_map.anomaly_power[50, 50] == 0

    def test_get_anomaly_at(self):
        """Тест поиска аномалии по координатам."""
        zone_map = ZoneMap(width=100, height=100)
        registry = AnomalyRegistry()
        manager = AnomalyManager(zone_map, registry)

        anomaly = manager.spawn_anomaly(
            anomaly_type=AnomalyType.BURNER,
            cx=50,
            cy=50,
            radius=5.0,
            power=1.5
        )

        # Точка внутри аномалии
        found = manager.get_anomaly_at(50, 50)
        assert found == anomaly

        # Точка снаружи
        found = manager.get_anomaly_at(70, 70)
        assert found is None

    def test_get_all_anomalies(self):
        """Тест получения всех аномалий."""
        zone_map = ZoneMap(width=100, height=100)
        registry = AnomalyRegistry()
        manager = AnomalyManager(zone_map, registry)

        manager.spawn_anomaly(AnomalyType.BURNER, 20, 20, 5.0, 1.0)
        manager.spawn_anomaly(AnomalyType.ELECTRO, 50, 50, 5.0, 1.0)
        manager.spawn_anomaly(AnomalyType.PSI_FOG, 80, 80, 5.0, 1.0)

        anomalies = manager.get_all_anomalies()
        assert len(anomalies) == 3

    def test_sync_to_map(self):
        """Тест синхронизации аномалий с картой."""
        zone_map = ZoneMap(width=100, height=100)
        registry = AnomalyRegistry()
        manager = AnomalyManager(zone_map, registry)

        manager.spawn_anomaly(AnomalyType.BURNER, 50, 50, 5.0, 1.5)

        # Очищаем слои карты вручную
        zone_map.anomaly_type.fill(0)
        zone_map.anomaly_power.fill(0)

        # Синхронизируем
        manager.sync_to_map()

        # Проверяем, что аномалия снова на карте
        assert zone_map.anomaly_type[50, 50] == AnomalyType.BURNER.value
        assert zone_map.anomaly_power[50, 50] > 0

    def test_deactivate_activate_anomaly(self):
        """Тест деактивации и активации аномалии."""
        zone_map = ZoneMap(width=100, height=100)
        registry = AnomalyRegistry()
        manager = AnomalyManager(zone_map, registry)

        anomaly = manager.spawn_anomaly(
            AnomalyType.BURNER, 50, 50, 5.0, 1.5
        )

        # Деактивируем
        manager.deactivate_anomaly(anomaly.id)
        assert not anomaly.is_active
        assert zone_map.anomaly_type[50, 50] == 0

        # Активируем обратно
        manager.activate_anomaly(anomaly.id)
        assert anomaly.is_active
        assert zone_map.anomaly_type[50, 50] == AnomalyType.BURNER.value

    def test_clear_all(self):
        """Тест очистки всех аномалий."""
        zone_map = ZoneMap(width=100, height=100)
        registry = AnomalyRegistry()
        manager = AnomalyManager(zone_map, registry)

        manager.spawn_anomaly(AnomalyType.BURNER, 20, 20, 5.0, 1.0)
        manager.spawn_anomaly(AnomalyType.ELECTRO, 50, 50, 5.0, 1.0)

        manager.clear_all()

        assert len(manager.get_all_anomalies()) == 0
        assert np.all(zone_map.anomaly_type == 0)
        assert np.all(zone_map.anomaly_power == 0)
