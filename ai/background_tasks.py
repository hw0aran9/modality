"""
Фабрика фоновых задач для персонажей.
"""
from __future__ import annotations
from typing import TYPE_CHECKING
import time

from core.enums import GoalType, LogicOperator
from ai.goal import GoalNode

if TYPE_CHECKING:
    from characters.character import Character
    from ai.goal_tree import GoalTree


class BackgroundTaskFactory:
    """Создаёт фоновые задачи для персонажей (FR-6.2)."""
    
    @staticmethod
    def create_survival_goals(character: Character, goal_tree: GoalTree) -> None:
        """Добавляет фоновые задачи выживания в дерево целей.
        
        Создаёт:
        - SURVIVE (корневая) → FIND_FOOD → EAT
        - SURVIVE → FIND_SHELTER → SLEEP
        - SURVIVE → FLEE (при опасности)
        
        Args:
            character: Персонаж.
            goal_tree: Дерево целей персонажа.
        """
        # Корневая цель выживания
        survive_goal = GoalNode(
            id=0,  # Будет присвоен автоматически
            name="Выжить",
            description="Базовая цель выживания",
            goal_type=GoalType.SURVIVE,
            weight=10.0,
            child_logic=LogicOperator.ANY,
            created_at=time.time()
        )
        
        # Подзадачи
        food_chain = BackgroundTaskFactory._create_food_chain(character)
        rest_chain = BackgroundTaskFactory._create_rest_chain(character)
        
        survive_goal.children.extend([food_chain, rest_chain])
        
        goal_tree.add_goal(survive_goal)
    
    @staticmethod
    def _create_food_chain(character: Character) -> GoalNode:
        """Создаёт цепочку целей для еды.
        
        Args:
            character: Персонаж.
            
        Returns:
            Корневая цель цепочки.
        """
        # Найти еду
        find_food = GoalNode(
            id=0,
            name="Найти еду",
            description="Найти источник пищи",
            goal_type=GoalType.FIND_FOOD,
            weight=5.0,
            created_at=time.time()
        )
        
        # Поесть
        eat = GoalNode(
            id=0,
            name="Поесть",
            description="Употребить пищу",
            goal_type=GoalType.EAT,
            weight=5.0,
            created_at=time.time(),
            completion_check=lambda char, goal: (
                hasattr(char, 'stats') and char.stats.satiety > 80
            )
        )
        
        find_food.children.append(eat)
        return find_food
    
    @staticmethod
    def _create_rest_chain(character: Character) -> GoalNode:
        """Создаёт цепочку целей для отдыха.
        
        Args:
            character: Персонаж.
            
        Returns:
            Корневая цель цепочки.
        """
        # Найти укрытие
        find_shelter = GoalNode(
            id=0,
            name="Найти укрытие",
            description="Найти безопасное место для отдыха",
            goal_type=GoalType.FIND_SHELTER,
            weight=4.0,
            created_at=time.time()
        )
        
        # Поспать
        sleep = GoalNode(
            id=0,
            name="Отдохнуть",
            description="Восстановить силы",
            goal_type=GoalType.SLEEP,
            weight=4.0,
            created_at=time.time(),
            completion_check=lambda char, goal: (
                hasattr(char, 'stats') and char.stats.vigor > 80
            )
        )
        
        find_shelter.children.append(sleep)
        return find_shelter
    
    @staticmethod
    def create_find_food_goal(target_x: int, target_y: int) -> GoalNode:
        """Создаёт цель 'Найти еду'.
        
        Args:
            target_x: X координата источника еды.
            target_y: Y координата источника еды.
            
        Returns:
            Цель поиска еды.
        """
        return GoalNode(
            id=0,
            name="Найти еду",
            description=f"Дойти до источника еды ({target_x}, {target_y})",
            goal_type=GoalType.FIND_FOOD,
            weight=6.0,
            target_x=target_x,
            target_y=target_y,
            created_at=time.time()
        )
    
    @staticmethod
    def create_rest_goal(shelter_x: int, shelter_y: int) -> GoalNode:
        """Создаёт цель 'Отдохнуть'.
        
        Args:
            shelter_x: X координата укрытия.
            shelter_y: Y координата укрытия.
            
        Returns:
            Цель отдыха.
        """
        return GoalNode(
            id=0,
            name="Отдохнуть в укрытии",
            description=f"Дойти до укрытия ({shelter_x}, {shelter_y}) и отдохнуть",
            goal_type=GoalType.REST_AT_BASE,
            weight=5.0,
            target_x=shelter_x,
            target_y=shelter_y,
            created_at=time.time()
        )
    
    @staticmethod
    def create_flee_goal(away_from_x: int, away_from_y: int) -> GoalNode:
        """Создаёт цель 'Бежать'.
        
        Args:
            away_from_x: X координата угрозы.
            away_from_y: Y координата угрозы.
            
        Returns:
            Цель бегства.
        """
        # Вычислить направление бегства (противоположное от угрозы)
        # Это упрощённая версия, в реальности нужно учитывать текущую позицию
        flee_x = away_from_x - 200  # Бежать на 200 тайлов в противоположную сторону
        flee_y = away_from_y - 200
        
        return GoalNode(
            id=0,
            name="Бежать от опасности",
            description=f"Убежать от угрозы в ({away_from_x}, {away_from_y})",
            goal_type=GoalType.FLEE,
            weight=15.0,  # Высокий приоритет
            target_x=flee_x,
            target_y=flee_y,
            created_at=time.time(),
            completion_check=lambda char, goal: (
                # Завершено, когда достаточно далеко от угрозы
                ((char.x - away_from_x) ** 2 + (char.y - away_from_y) ** 2) ** 0.5 > 300
            )
        )
