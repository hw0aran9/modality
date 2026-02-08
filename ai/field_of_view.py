"""
Поле зрения персонажа.
"""
from __future__ import annotations
from typing import TYPE_CHECKING
import math

from core.enums import TerrainType
from config.settings import (
    FOV_BASE_STALKER, FOV_BASE_MUTANT,
    FOV_FOREST_MODIFIER, FOV_NIGHT_STALKER_MODIFIER,
    FOV_NIGHT_MUTANT_MODIFIER, FOV_ELEVATION_BONUS_PER_10M
)

if TYPE_CHECKING:
    from characters.character import Character
    from characters.manager import CharacterManager
    from world.zone_map import ZoneMap


class FieldOfView:
    """Поле зрения персонажа (FR-8.1 — FR-8.7)."""
    
    def __init__(self, zone_map: ZoneMap, character_manager: CharacterManager) -> None:
        """Инициализирует систему поля зрения.
        
        Args:
            zone_map: Карта зоны.
            character_manager: Менеджер персонажей.
        """
        self.zone_map = zone_map
        self.character_manager = character_manager
    
    def get_view_range(self, character: Character, is_day: bool = True) -> float:
        """Вычисляет дальность обзора персонажа.
        
        Базовая дальность:
        - Сталкер: stalker.view_range (из stats.compute_view_range)
        - Мутант: из mutant_species.yaml или FOV_BASE_MUTANT
        
        Модификаторы:
        - Тип местности (FR-8.6): лес/кустарники уменьшают на 50%
        - Высота (FR-8.7, FR-2.5.1): +10% за каждые 10м высоты
        - День/ночь: ночью -30% для сталкеров, +20% для мутантов
        
        Args:
            character: Персонаж.
            is_day: Сейчас день.
            
        Returns:
            Дальность обзора в тайлах.
        """
        # Базовая дальность
        if hasattr(character, 'stats'):
            # Сталкер
            base_range = FOV_BASE_STALKER
            if hasattr(character.stats, 'view_range'):
                base_range = character.stats.view_range
        else:
            # Мутант
            base_range = FOV_BASE_MUTANT
        
        # Модификатор местности
        terrain_mod = self._get_terrain_modifier(character.x, character.y)
        
        # Модификатор высоты
        elevation_bonus = self._get_elevation_bonus(character.x, character.y)
        
        # Модификатор день/ночь
        time_mod = 1.0
        if not is_day:
            if hasattr(character, 'stats'):
                # Сталкер ночью видит хуже
                time_mod = FOV_NIGHT_STALKER_MODIFIER
            else:
                # Мутант ночью видит лучше
                time_mod = FOV_NIGHT_MUTANT_MODIFIER
        
        # Итоговая дальность
        view_range = base_range * terrain_mod * (1.0 + elevation_bonus) * time_mod
        
        return max(10.0, view_range)  # Минимум 10 тайлов
    
    def get_visible_characters(
        self, observer: Character, is_day: bool = True
    ) -> list[tuple[Character, float]]:
        """Возвращает список видимых персонажей с расстояниями.
        
        Args:
            observer: Наблюдатель.
            is_day: Сейчас день.
        
        Returns:
            Список (персонаж, расстояние), отсортированный по расстоянию.
        """
        view_range = self.get_view_range(observer, is_day)
        visible: list[tuple[Character, float]] = []
        
        # Проверить всех персонажей
        for character in self.character_manager.get_all():
            if character.id == observer.id:
                continue  # Не видим себя
            
            # Вычислить расстояние
            dx = character.x - observer.x
            dy = character.y - observer.y
            distance = math.sqrt(dx * dx + dy * dy)
            
            # Проверить, в пределах дальности обзора
            if distance <= view_range:
                visible.append((character, distance))
        
        # Отсортировать по расстоянию
        visible.sort(key=lambda x: x[1])
        
        return visible
    
    def can_see(self, observer: Character, target: Character, is_day: bool = True) -> bool:
        """Проверяет, видит ли observer цель target.
        
        Args:
            observer: Наблюдатель.
            target: Цель.
            is_day: Сейчас день.
            
        Returns:
            True, если observer видит target.
        """
        # Вычислить расстояние
        dx = target.x - observer.x
        dy = target.y - observer.y
        distance = math.sqrt(dx * dx + dy * dy)
        
        # Проверить дальность обзора
        view_range = self.get_view_range(observer, is_day)
        
        return distance <= view_range
    
    def _get_terrain_modifier(self, x: int, y: int) -> float:
        """Модификатор видимости от типа местности.
        
        Args:
            x: X координата.
            y: Y координата.
            
        Returns:
            Модификатор (0.5 - 1.0).
        """
        # Получить тип местности
        if not (0 <= x < self.zone_map.width and 0 <= y < self.zone_map.height):
            return 1.0
        
        terrain = self.zone_map.get_terrain(x, y)
        
        # Лес и кустарники уменьшают видимость
        if terrain in (TerrainType.FOREST, TerrainType.BUSHES):
            return FOV_FOREST_MODIFIER
        
        return 1.0
    
    def _get_elevation_bonus(self, x: int, y: int) -> float:
        """Бонус обзора от высоты.
        
        Args:
            x: X координата.
            y: Y координата.
            
        Returns:
            Бонус (0.0 - 0.5+).
        """
        # Получить высоту
        if not (0 <= x < self.zone_map.width and 0 <= y < self.zone_map.height):
            return 0.0
        
        elevation = self.zone_map.get_elevation(x, y)
        
        # +10% за каждые 10м высоты
        bonus = (elevation / 10.0) * FOV_ELEVATION_BONUS_PER_10M
        
        return max(0.0, bonus)
