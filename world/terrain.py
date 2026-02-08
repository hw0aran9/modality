"""
Типы местности и их свойства.
"""

import os
from dataclasses import dataclass
from pathlib import Path

import yaml

from core.enums import TerrainType
from core.exceptions import ConfigError


@dataclass(frozen=True)
class TerrainProperties:
    """Свойства типа местности, загружаемые из YAML."""
    id: int
    name: str
    speed_modifier: float
    passable: bool
    visibility_modifier: float
    cover_bonus: float


class TerrainRegistry:
    """Реестр типов местности. Загружается из terrain_types.yaml."""

    def __init__(self, config_path: str | None = None) -> None:
        """
        Инициализирует реестр типов местности.

        Args:
            config_path: Путь к файлу конфигурации. Если None, использует путь по умолчанию.
        """
        if config_path is None:
            # Путь по умолчанию относительно корня проекта
            config_path = str(Path(__file__).parent.parent / "config" / "terrain_types.yaml")

        self._properties: dict[TerrainType, TerrainProperties] = {}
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
            raise ConfigError(f"Terrain config file not found: {config_path}")

        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
        except Exception as e:
            raise ConfigError(f"Failed to load terrain config: {e}")

        if 'terrain_types' not in data:
            raise ConfigError("Missing 'terrain_types' key in config")

        # Маппинг имён из YAML на enum
        terrain_map = {
            'ground': TerrainType.GROUND,
            'asphalt': TerrainType.ASPHALT,
            'forest': TerrainType.FOREST,
            'bushes': TerrainType.BUSHES,
            'shallow_water': TerrainType.SHALLOW_WATER,
            'swamp': TerrainType.SWAMP,
            'deep_water': TerrainType.DEEP_WATER,
        }

        for key, terrain_data in data['terrain_types'].items():
            if key not in terrain_map:
                raise ConfigError(f"Unknown terrain type in config: {key}")

            terrain_type = terrain_map[key]
            try:
                props = TerrainProperties(
                    id=terrain_data['id'],
                    name=terrain_data['name'],
                    speed_modifier=float(terrain_data['speed_modifier']),
                    passable=bool(terrain_data['passable']),
                    visibility_modifier=float(terrain_data['visibility_modifier']),
                    cover_bonus=float(terrain_data['cover_bonus']),
                )
                self._properties[terrain_type] = props
            except KeyError as e:
                raise ConfigError(f"Missing field in terrain config for {key}: {e}")

    def get(self, terrain_type: TerrainType) -> TerrainProperties:
        """
        Получает свойства типа местности.

        Args:
            terrain_type: Тип местности

        Returns:
            Свойства местности

        Raises:
            ConfigError: Если тип местности не найден
        """
        if terrain_type not in self._properties:
            raise ConfigError(f"Terrain type not found in registry: {terrain_type}")
        return self._properties[terrain_type]

    def get_speed_modifier(self, terrain_type: TerrainType) -> float:
        """
        Получает модификатор скорости для типа местности.

        Args:
            terrain_type: Тип местности

        Returns:
            Модификатор скорости (1.0 = нормальная скорость)
        """
        return self.get(terrain_type).speed_modifier

    def is_passable(self, terrain_type: TerrainType) -> bool:
        """
        Проверяет, проходим ли тип местности.

        Args:
            terrain_type: Тип местности

        Returns:
            True, если местность проходима
        """
        return self.get(terrain_type).passable
