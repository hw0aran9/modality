"""
Шаблоны целей для сталкеров и мутантов.
"""
from __future__ import annotations
from typing import TYPE_CHECKING
import random
import time

from core.enums import GoalType, ServicePointType
from ai.goal import GoalNode
from config.settings import WANDER_RADIUS

if TYPE_CHECKING:
    from characters.stalker import Stalker
    from characters.mutant import Mutant
    from world.zone_map import ZoneMap


class StalkerGoalTemplates:
    """Шаблоны целей для сталкеров (FR-6.4)."""
    
    @staticmethod
    def create_explore_goal(poi_x: int, poi_y: int, poi_name: str) -> GoalNode:
        """Цель: исследовать точку интереса.
        
        Args:
            poi_x: X координата POI.
            poi_y: Y координата POI.
            poi_name: Название POI.
            
        Returns:
            Цель исследования.
        """
        return GoalNode(
            id=0,
            name=f"Исследовать {poi_name}",
            description=f"Дойти до точки интереса '{poi_name}' ({poi_x}, {poi_y})",
            goal_type=GoalType.EXPLORE,
            weight=3.0,
            target_x=poi_x,
            target_y=poi_y,
            created_at=time.time()
        )
    
    @staticmethod
    def create_hunt_mutant_goal(target_area_x: int, target_area_y: int) -> GoalNode:
        """Цель: охота на мутантов в области.
        
        Args:
            target_area_x: X координата области охоты.
            target_area_y: Y координата области охоты.
            
        Returns:
            Цель охоты.
        """
        return GoalNode(
            id=0,
            name="Охота на мутантов",
            description=f"Охотиться на мутантов в области ({target_area_x}, {target_area_y})",
            goal_type=GoalType.HUNT_MUTANT,
            weight=4.0,
            target_x=target_area_x,
            target_y=target_area_y,
            created_at=time.time()
        )
    
    @staticmethod
    def create_trade_goal(trader_x: int, trader_y: int) -> GoalNode:
        """Цель: торговля у торговца.
        
        Args:
            trader_x: X координата торговца.
            trader_y: Y координата торговца.
            
        Returns:
            Цель торговли.
        """
        return GoalNode(
            id=0,
            name="Торговать",
            description=f"Дойти до торговца ({trader_x}, {trader_y})",
            goal_type=GoalType.TRADE,
            weight=2.0,
            target_x=trader_x,
            target_y=trader_y,
            created_at=time.time()
        )
    
    @staticmethod
    def create_patrol_goal(waypoints: list[tuple[int, int]]) -> GoalNode:
        """Цель: патрулирование по маршруту.
        
        Args:
            waypoints: Список точек маршрута.
            
        Returns:
            Цель патрулирования.
        """
        # Используем первую точку как целевую
        target_x, target_y = waypoints[0] if waypoints else (0, 0)
        
        return GoalNode(
            id=0,
            name="Патрулировать",
            description=f"Патрулировать маршрут из {len(waypoints)} точек",
            goal_type=GoalType.PATROL,
            weight=2.5,
            target_x=target_x,
            target_y=target_y,
            created_at=time.time()
        )
    
    @staticmethod
    def create_rest_at_base_goal(base_x: int, base_y: int) -> GoalNode:
        """Цель: отдых на базе.
        
        Args:
            base_x: X координата базы.
            base_y: Y координата базы.
            
        Returns:
            Цель отдыха.
        """
        return GoalNode(
            id=0,
            name="Отдохнуть на базе",
            description=f"Вернуться на базу ({base_x}, {base_y}) и отдохнуть",
            goal_type=GoalType.REST_AT_BASE,
            weight=3.5,
            target_x=base_x,
            target_y=target_y,
            created_at=time.time()
        )
    
    @staticmethod
    def generate_random_goal(character: Stalker, zone_map: ZoneMap) -> GoalNode:
        """Генерирует случайную цель на основе ранга и состояния сталкера.
        
        Args:
            character: Сталкер.
            zone_map: Карта зоны.
            
        Returns:
            Случайная цель.
        """
        # Получить доступные точки интереса
        pois = zone_map.get_all_pois()
        service_points = zone_map.get_all_service_points()
        
        # Выбрать тип цели в зависимости от ранга
        goal_types = [GoalType.EXPLORE, GoalType.PATROL, GoalType.REST_AT_BASE]
        
        # Опытные сталкеры могут охотиться
        if hasattr(character, 'rank'):
            from core.enums import StalkerRank
            if character.rank in (StalkerRank.EXPERIENCED, StalkerRank.VETERAN, 
                                 StalkerRank.MASTER, StalkerRank.LEGEND):
                goal_types.append(GoalType.HUNT_MUTANT)
        
        goal_type = random.choice(goal_types)
        
        if goal_type == GoalType.EXPLORE and pois:
            poi = random.choice(pois)
            return StalkerGoalTemplates.create_explore_goal(
                poi.x, poi.y, f"POI-{poi.id}"
            )
        
        elif goal_type == GoalType.HUNT_MUTANT:
            # Случайная область на карте
            target_x = random.randint(100, zone_map.width - 100)
            target_y = random.randint(100, zone_map.height - 100)
            return StalkerGoalTemplates.create_hunt_mutant_goal(target_x, target_y)
        
        elif goal_type == GoalType.REST_AT_BASE:
            # Найти ближайшее укрытие
            shelters = [sp for sp in service_points 
                       if sp.service_type in (ServicePointType.REST_POINT, ServicePointType.SHELTER)]
            if shelters:
                shelter = random.choice(shelters)
                return StalkerGoalTemplates.create_rest_at_base_goal(shelter.x, shelter.y)
        
        # По умолчанию - патрулирование
        waypoints = [
            (character.x + random.randint(-200, 200), 
             character.y + random.randint(-200, 200))
            for _ in range(3)
        ]
        return StalkerGoalTemplates.create_patrol_goal(waypoints)


class MutantGoalTemplates:
    """Шаблоны целей для мутантов (FR-6.3)."""
    
    @staticmethod
    def create_hunt_prey_goal(prey_x: int, prey_y: int) -> GoalNode:
        """Цель: охота на добычу.
        
        Args:
            prey_x: X координата добычи.
            prey_y: Y координата добычи.
            
        Returns:
            Цель охоты.
        """
        return GoalNode(
            id=0,
            name="Охотиться",
            description=f"Преследовать добычу ({prey_x}, {prey_y})",
            goal_type=GoalType.HUNT_PREY,
            weight=6.0,
            target_x=prey_x,
            target_y=prey_y,
            created_at=time.time()
        )
    
    @staticmethod
    def create_defend_territory_goal(lair_x: int, lair_y: int, radius: float) -> GoalNode:
        """Цель: защита территории.
        
        Args:
            lair_x: X координата логова.
            lair_y: Y координата логова.
            radius: Радиус территории.
            
        Returns:
            Цель защиты территории.
        """
        return GoalNode(
            id=0,
            name="Защищать территорию",
            description=f"Охранять логово ({lair_x}, {lair_y}) радиусом {radius}",
            goal_type=GoalType.DEFEND_TERRITORY,
            weight=5.0,
            target_x=lair_x,
            target_y=lair_y,
            created_at=time.time()
        )
    
    @staticmethod
    def create_wander_goal(center_x: int, center_y: int, radius: float) -> GoalNode:
        """Цель: бродить в области.
        
        Args:
            center_x: X координата центра области.
            center_y: Y координата центра области.
            radius: Радиус области.
            
        Returns:
            Цель блуждания.
        """
        # Случайная точка в радиусе
        angle = random.uniform(0, 2 * 3.14159)
        distance = random.uniform(0, radius)
        target_x = int(center_x + distance * (angle ** 0.5))
        target_y = int(center_y + distance * ((2 * 3.14159 - angle) ** 0.5))
        
        return GoalNode(
            id=0,
            name="Бродить",
            description=f"Бродить в области ({center_x}, {center_y})",
            goal_type=GoalType.WANDER,
            weight=1.0,
            target_x=target_x,
            target_y=target_y,
            created_at=time.time()
        )
    
    @staticmethod
    def create_flee_goal(threat_x: int, threat_y: int) -> GoalNode:
        """Цель: бежать от угрозы.
        
        Args:
            threat_x: X координата угрозы.
            threat_y: Y координата угрозы.
            
        Returns:
            Цель бегства.
        """
        # Направление бегства - противоположное от угрозы
        flee_x = threat_x - 300
        flee_y = threat_y - 300
        
        return GoalNode(
            id=0,
            name="Бежать",
            description=f"Убежать от угрозы ({threat_x}, {threat_y})",
            goal_type=GoalType.FLEE,
            weight=12.0,
            target_x=flee_x,
            target_y=flee_y,
            created_at=time.time()
        )
    
    @staticmethod
    def generate_random_goal(character: Mutant, zone_map: ZoneMap) -> GoalNode:
        """Генерирует случайную цель на основе вида и состояния мутанта.
        
        Args:
            character: Мутант.
            zone_map: Карта зоны.
            
        Returns:
            Случайная цель.
        """
        # Найти логово мутанта (если есть)
        lairs = [sp for sp in zone_map.get_all_service_points() 
                if sp.service_type == ServicePointType.MUTANT_LAIR]
        
        # Агрессивные мутанты чаще охотятся
        if hasattr(character, 'species'):
            from core.enums import MutantSpecies
            aggressive_species = {
                MutantSpecies.PSEUDODOG, MutantSpecies.BLOODSUCKER,
                MutantSpecies.BOAR
            }
            
            if character.species in aggressive_species and random.random() < 0.4:
                # Охота в случайной области
                target_x = random.randint(100, zone_map.width - 100)
                target_y = random.randint(100, zone_map.height - 100)
                return MutantGoalTemplates.create_hunt_prey_goal(target_x, target_y)
        
        # Защита территории, если есть логово
        if lairs and random.random() < 0.3:
            lair = random.choice(lairs)
            return MutantGoalTemplates.create_defend_territory_goal(
                lair.x, lair.y, WANDER_RADIUS / 2
            )
        
        # По умолчанию - блуждание
        return MutantGoalTemplates.create_wander_goal(
            character.x, character.y, WANDER_RADIUS
        )
