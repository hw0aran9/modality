"""Класс мутанта — нечеловеческого персонажа."""
import os
from pathlib import Path
import yaml

from characters.character import Character
from core.enums import CharacterState, DamageType, MutantGenus, MutantSpecies


class MutantSpeciesRegistry:
    """Реестр видов мутантов, загружаемый из YAML."""

    _instance = None
    _configs: dict[str, dict] = {}

    @classmethod
    def get_instance(cls) -> "MutantSpeciesRegistry":
        """Получает единственный экземпляр реестра (singleton).

        Returns:
            Экземпляр реестра.
        """
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self, config_path: str | None = None) -> None:
        """Инициализирует реестр и загружает конфигурацию.

        Args:
            config_path: Путь к YAML-файлу с конфигурацией видов.
                        Если None, используется путь по умолчанию.
        """
        if config_path is None:
            config_path = str(Path(__file__).parent.parent / "config" / "mutant_species.yaml")
        self._load(config_path)

    def _load(self, config_path: str) -> None:
        """Загружает конфигурацию из YAML-файла.

        Args:
            config_path: Путь к YAML-файлу.
        """
        if not os.path.exists(config_path):
            return
        with open(config_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        if data and 'mutant_species' in data:
            self._configs = data['mutant_species']

    def get_config(self, species: MutantSpecies) -> dict | None:
        """Получает конфигурацию вида по enum.

        Args:
            species: Вид мутанта.

        Returns:
            Словарь с конфигурацией или None, если не найдено.
        """
        species_key = species.name.lower()
        return self._configs.get(species_key)


class Mutant(Character):
    """Мутант — нечеловеческий персонаж (FR-2.4)."""

    # Маппинг строк genus из YAML на enum
    GENUS_MAP = {
        "CANINE": MutantGenus.CANINE,
        "UNGULATE": MutantGenus.UNGULATE,
        "HUMANOID": MutantGenus.HUMANOID,
        "PSI_CREATURE": MutantGenus.PSI_CREATURE,
        "RODENT": MutantGenus.RODENT,
    }

    def __init__(self, char_id: int, name: str,
                 species: MutantSpecies,
                 x: int, y: int,
                 species_config: dict | None = None) -> None:
        """Инициализирует мутанта.

        Args:
            char_id: Уникальный идентификатор.
            name: Имя мутанта.
            species: Вид мутанта.
            x: Координата X.
            y: Координата Y.
            species_config: Конфигурация вида (если None, загружается из реестра).
        """
        # Загружаем конфигурацию вида
        if species_config is None:
            registry = MutantSpeciesRegistry.get_instance()
            species_config = registry.get_config(species) or {}

        self.species = species
        self.genus: MutantGenus = self.GENUS_MAP.get(
            species_config.get("genus", "CANINE"), MutantGenus.CANINE
        )

        # Дополнительные характеристики (FR-2.4.1-2.4.5)
        self.aggression: int = species_config.get("base_aggression", 50)
        self.organization_level: int = species_config.get("base_organization", 30)
        self.survival_instinct: int = species_config.get("base_survival_instinct", 50)

        # Дополнительные свойства
        self.food_need: float = 100.0  # Аналог сытости (FR-2.4.8)
        self.lair_id: int = 0
        self.view_range: float = species_config.get("view_range", 10)

        # Извлекаем базовые характеристики из конфигурации
        strength = species_config.get("base_strength", 5)
        endurance = species_config.get("base_endurance", 5)
        agility = species_config.get("base_agility", 5)

        # Вызываем конструктор базового класса
        super().__init__(char_id, name, strength, endurance, agility, x, y)

        # Устанавливаем массу и HP из конфигурации
        self.mass_grams = species_config.get("mass_grams", 50000)

        base_hp = species_config.get("base_hp", None)
        if base_hp is not None:
            self.max_hp = float(base_hp)
            self.current_hp = self.max_hp

        # Устанавливаем сопротивления из конфигурации (FR-2.4.9)
        res_config = species_config.get("resistances", {})
        damage_type_map = {
            "impact": DamageType.IMPACT,
            "rupture": DamageType.RUPTURE,
            "electric": DamageType.ELECTRIC,
            "thermal": DamageType.THERMAL,
            "psi": DamageType.PSI,
            "radiation": DamageType.RADIATION,
            "kinetic": DamageType.KINETIC,
        }
        for key, dt in damage_type_map.items():
            if key in res_config:
                self.resistances[dt] = float(res_config[key])

    def update(self, delta_time: float, game_time: float = 0.0) -> None:
        """Обновляет состояние мутанта.

        Args:
            delta_time: Время тика в секундах.
            game_time: Текущее игровое время.
        """
        super().update(delta_time, game_time)

        if not self.is_alive:
            return

        # Потребность в пище (аналог сытости, FR-2.4.8)
        # Используем тот же механизм, что и hunger в базовом классе

    def to_dict(self) -> dict:
        """Сериализация мутанта.

        Returns:
            Словарь с данными мутанта.
        """
        data = super().to_dict()
        data.update({
            "species": self.species.name,
            "genus": self.genus.name,
            "aggression": self.aggression,
            "organization_level": self.organization_level,
            "survival_instinct": self.survival_instinct,
            "view_range": f"{self.view_range:.1f}",
            "food_need": f"{self.food_need:.1f}",
            "lair_id": self.lair_id,
        })
        return data
