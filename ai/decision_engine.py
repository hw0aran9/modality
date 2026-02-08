"""
Движок принятия решений для персонажей.
"""
from __future__ import annotations
from typing import TYPE_CHECKING
import random
import math

from core.enums import GoalType, GoalStatus, CharacterState
from core.events import GoalStartedEvent, GoalCompletedEvent, GoalFailedEvent
from ai.goal_tree import GoalTree
from ai.priority import PriorityCalculator
from ai.background_tasks import BackgroundTaskFactory
from ai.goal_templates import StalkerGoalTemplates, MutantGoalTemplates
from config.settings import HUNT_SEARCH_RADIUS, FLEE_DISTANCE, WANDER_RADIUS

if TYPE_CHECKING:
    from characters.character import Character
    from characters.manager import CharacterManager
    from world.zone_map import ZoneMap
    from world.pathfinding import Pathfinder
    from core.event_bus import EventBus


class DecisionEngine:
    """Движок принятия решений (FR-6.6)."""
    
    def __init__(
        self,
        character_manager: CharacterManager,
        zone_map: ZoneMap,
        pathfinder: Pathfinder,
        event_bus: EventBus,
    ) -> None:
        """Инициализирует движок принятия решений.
        
        Args:
            character_manager: Менеджер персонажей.
            zone_map: Карта зоны.
            pathfinder: Система поиска пути.
            event_bus: Шина событий.
        """
        self.character_manager = character_manager
        self.zone_map = zone_map
        self.pathfinder = pathfinder
        self.event_bus = event_bus
        
        # Хранилище деревьев целей
        self._goal_trees: dict[int, GoalTree] = {}  # char_id -> GoalTree
    
    def register_character(self, character: Character) -> None:
        """Регистрирует персонажа и создаёт начальное дерево целей.
        
        - Для сталкеров: фоновые задачи + случайная цель
        - Для мутантов: фоновые задачи + wander/hunt
        
        Args:
            character: Персонаж для регистрации.
        """
        if character.id in self._goal_trees:
            return  # Уже зарегистрирован
        
        # Создать дерево целей
        goal_tree = GoalTree(character.id)
        
        # Добавить фоновые задачи выживания
        BackgroundTaskFactory.create_survival_goals(character, goal_tree)
        
        # Добавить начальную цель в зависимости от типа
        if hasattr(character, 'stats'):
            # Сталкер
            initial_goal = StalkerGoalTemplates.generate_random_goal(character, self.zone_map)
        else:
            # Мутант
            initial_goal = MutantGoalTemplates.generate_random_goal(character, self.zone_map)
        
        goal_tree.add_goal(initial_goal)
        
        # Сохранить дерево
        self._goal_trees[character.id] = goal_tree
        
        # Связать с персонажем
        character.goal_tree = goal_tree
    
    def unregister_character(self, char_id: int) -> None:
        """Удаляет дерево целей персонажа.
        
        Args:
            char_id: ID персонажа.
        """
        if char_id in self._goal_trees:
            del self._goal_trees[char_id]
    
    def evaluate_all(self, game_delta: float) -> None:
        """Пересчитывает приоритеты и выбирает задачи для всех персонажей.
        
        Для каждого живого персонажа:
        1. Проверить прерывания (PriorityCalculator.should_interrupt)
        2. Обновить приоритеты (GoalTree.update_priorities)
        3. Обновить дерево (GoalTree.tick) — проверка завершения, выбор задачи
        4. Если нет активной цели — сгенерировать новую
        
        Args:
            game_delta: Время игрового тика в секундах.
        """
        for char_id, goal_tree in self._goal_trees.items():
            character = self.character_manager.get(char_id)
            if character is None or character.state == CharacterState.DEAD:
                continue
            
            # 1. Проверить прерывания
            active_goal = goal_tree.get_active_goal()
            if active_goal is not None:
                interrupt_type = PriorityCalculator.should_interrupt(character, active_goal)
                if interrupt_type is not None:
                    # Прервать текущую цель и создать срочную
                    self._handle_interrupt(character, goal_tree, interrupt_type)
            
            # 2. Обновить приоритеты
            goal_tree.update_priorities(character)
            
            # 3. Обновить дерево
            current_task = goal_tree.tick(character)
            
            # 4. Если нет активной цели, сгенерировать новую
            if current_task is None:
                self._generate_new_goal(character, goal_tree)
    
    def execute_all(self, game_delta: float) -> None:
        """Выполняет текущие действия для всех персонажей.
        
        Для каждого персонажа с активной задачей:
        - MOVE_TO / EXPLORE / PATROL: прокладка маршрута и движение
        - HUNT_MUTANT / HUNT_PREY: поиск цели в поле зрения, движение к ней
        - FIND_FOOD: поиск ближайшей сервисной точки с едой
        - REST_AT_BASE / SLEEP: движение к укрытию, переход в RESTING
        - FLEE: движение от угрозы
        - WANDER: случайное перемещение в радиусе
        
        Args:
            game_delta: Время игрового тика в секундах.
        """
        for char_id, goal_tree in self._goal_trees.items():
            character = self.character_manager.get(char_id)
            if character is None or character.state == CharacterState.DEAD:
                continue
            
            # Получить текущую задачу
            current_task = goal_tree.get_current_leaf()
            if current_task is None:
                continue
            
            # Выполнить задачу в зависимости от типа
            if current_task.goal_type in (GoalType.MOVE_TO, GoalType.EXPLORE, GoalType.PATROL):
                self._execute_move_to(character, current_task, game_delta)
            
            elif current_task.goal_type in (GoalType.HUNT_MUTANT, GoalType.HUNT_PREY):
                self._execute_hunt(character, current_task, game_delta)
            
            elif current_task.goal_type == GoalType.FIND_FOOD:
                self._execute_find_food(character, current_task, game_delta)
            
            elif current_task.goal_type in (GoalType.REST_AT_BASE, GoalType.SLEEP, GoalType.FIND_SHELTER):
                self._execute_rest(character, current_task, game_delta)
            
            elif current_task.goal_type == GoalType.FLEE:
                self._execute_flee(character, current_task, game_delta)
            
            elif current_task.goal_type == GoalType.WANDER:
                self._execute_wander(character, current_task, game_delta)
    
    def get_goal_tree(self, char_id: int) -> GoalTree | None:
        """Возвращает дерево целей персонажа (для инспектора).
        
        Args:
            char_id: ID персонажа.
            
        Returns:
            Дерево целей или None.
        """
        return self._goal_trees.get(char_id)
    
    def _handle_interrupt(self, character: Character, goal_tree: GoalTree, interrupt_type: GoalType) -> None:
        """Обрабатывает прерывание текущей цели.
        
        Args:
            character: Персонаж.
            goal_tree: Дерево целей.
            interrupt_type: Тип прерывающей цели.
        """
        # Создать срочную цель
        if interrupt_type == GoalType.FLEE:
            # Бежать от текущей позиции
            flee_goal = BackgroundTaskFactory.create_flee_goal(character.x, character.y)
            goal_tree.add_goal(flee_goal)
        
        elif interrupt_type == GoalType.FIND_FOOD:
            # Найти ближайший источник еды
            food_goal = self._find_nearest_food_goal(character)
            if food_goal:
                goal_tree.add_goal(food_goal)
        
        elif interrupt_type == GoalType.SLEEP:
            # Найти ближайшее укрытие
            shelter_goal = self._find_nearest_shelter_goal(character)
            if shelter_goal:
                goal_tree.add_goal(shelter_goal)
    
    def _generate_new_goal(self, character: Character, goal_tree: GoalTree) -> None:
        """Генерирует новую цель для персонажа.
        
        Args:
            character: Персонаж.
            goal_tree: Дерево целей.
        """
        if hasattr(character, 'stats'):
            # Сталкер
            new_goal = StalkerGoalTemplates.generate_random_goal(character, self.zone_map)
        else:
            # Мутант
            new_goal = MutantGoalTemplates.generate_random_goal(character, self.zone_map)
        
        goal_tree.add_goal(new_goal)
    
    def _execute_move_to(self, character: Character, goal: GoalNode, game_delta: float) -> None:
        """Выполняет задачу перемещения.
        
        Args:
            character: Персонаж.
            goal: Цель перемещения.
            game_delta: Время тика.
        """
        if goal.target_x is None or goal.target_y is None:
            goal.set_status(GoalStatus.FAILED)
            return
        
        # Простое движение к цели (без pathfinding для производительности)
        dx = goal.target_x - character.x
        dy = goal.target_y - character.y
        distance = math.sqrt(dx * dx + dy * dy)
        
        if distance < 5.0:
            # Достигли цели
            goal.set_status(GoalStatus.COMPLETED)
            return
        
        # Двигаться к цели
        speed = character.speed * game_delta
        if distance > 0:
            move_x = int(character.x + (dx / distance) * speed)
            move_y = int(character.y + (dy / distance) * speed)
            character.move_to(move_x, move_y)
    
    def _execute_wander(self, character: Character, goal: GoalNode, game_delta: float) -> None:
        """Выполняет случайное блуждание.
        
        Args:
            character: Персонаж.
            goal: Цель блуждания.
            game_delta: Время тика.
        """
        # Если достигли текущей точки, выбрать новую
        if goal.target_x is not None and goal.target_y is not None:
            dx = goal.target_x - character.x
            dy = goal.target_y - character.y
            distance = math.sqrt(dx * dx + dy * dy)
            
            if distance < 10.0:
                # Выбрать новую случайную точку в радиусе
                angle = random.uniform(0, 2 * math.pi)
                dist = random.uniform(0, WANDER_RADIUS)
                goal.target_x = int(character.x + dist * math.cos(angle))
                goal.target_y = int(character.y + dist * math.sin(angle))
        
        # Двигаться к текущей точке
        self._execute_move_to(character, goal, game_delta)
    
    def _execute_hunt(self, character: Character, goal: GoalNode, game_delta: float) -> None:
        """Выполняет охоту.
        
        Args:
            character: Персонаж.
            goal: Цель охоты.
            game_delta: Время тика.
        """
        # Поиск ближайшей цели в радиусе
        # Упрощённая версия - просто двигаться к целевой области
        self._execute_move_to(character, goal, game_delta)
    
    def _execute_flee(self, character: Character, goal: GoalNode, game_delta: float) -> None:
        """Выполняет бегство.
        
        Args:
            character: Персонаж.
            goal: Цель бегства.
            game_delta: Время тика.
        """
        # Бежать быстрее обычного
        if goal.target_x is None or goal.target_y is None:
            goal.set_status(GoalStatus.FAILED)
            return
        
        dx = goal.target_x - character.x
        dy = goal.target_y - character.y
        distance = math.sqrt(dx * dx + dy * dy)
        
        if distance < 5.0:
            goal.set_status(GoalStatus.COMPLETED)
            return
        
        # Бежать с удвоенной скоростью
        speed = character.speed * game_delta * 2.0
        if distance > 0:
            move_x = int(character.x + (dx / distance) * speed)
            move_y = int(character.y + (dy / distance) * speed)
            character.move_to(move_x, move_y)
    
    def _execute_rest(self, character: Character, goal: GoalNode, game_delta: float) -> None:
        """Выполняет отдых.
        
        Args:
            character: Персонаж.
            goal: Цель отдыха.
            game_delta: Время тика.
        """
        if goal.target_x is not None and goal.target_y is not None:
            # Сначала дойти до укрытия
            dx = goal.target_x - character.x
            dy = goal.target_y - character.y
            distance = math.sqrt(dx * dx + dy * dy)
            
            if distance > 5.0:
                self._execute_move_to(character, goal, game_delta)
                return
        
        # Отдыхать
        character.state = CharacterState.RESTING
        
        # Восстановление характеристик
        if hasattr(character, 'stats'):
            character.stats.vigor = min(100.0, character.stats.vigor + game_delta * 5.0)
    
    def _execute_find_food(self, character: Character, goal: GoalNode, game_delta: float) -> None:
        """Выполняет поиск еды.
        
        Args:
            character: Персонаж.
            goal: Цель поиска еды.
            game_delta: Время тика.
        """
        # Если цель не установлена, найти ближайший источник еды
        if goal.target_x is None or goal.target_y is None:
            food_goal = self._find_nearest_food_goal(character)
            if food_goal:
                goal.target_x = food_goal.target_x
                goal.target_y = food_goal.target_y
            else:
                goal.set_status(GoalStatus.FAILED)
                return
        
        # Двигаться к источнику еды
        self._execute_move_to(character, goal, game_delta)
    
    def _find_nearest_food_goal(self, character: Character) -> GoalNode | None:
        """Находит ближайший источник еды.
        
        Args:
            character: Персонаж.
            
        Returns:
            Цель с координатами еды или None.
        """
        from core.enums import ServicePointType
        
        # Найти ближайшую точку с едой
        service_points = self.zone_map.get_all_service_points()
        food_points = [sp for sp in service_points 
                      if sp.service_type in (ServicePointType.TRADER, ServicePointType.REST_POINT)]
        
        if not food_points:
            return None
        
        # Найти ближайшую
        nearest = min(food_points, key=lambda sp: 
                     math.sqrt((sp.x - character.x)**2 + (sp.y - character.y)**2))
        
        return BackgroundTaskFactory.create_find_food_goal(nearest.x, nearest.y)
    
    def _find_nearest_shelter_goal(self, character: Character) -> GoalNode | None:
        """Находит ближайшее укрытие.
        
        Args:
            character: Персонаж.
            
        Returns:
            Цель с координатами укрытия или None.
        """
        from core.enums import ServicePointType
        
        # Найти ближайшее укрытие
        service_points = self.zone_map.get_all_service_points()
        shelters = [sp for sp in service_points 
                   if sp.service_type in (ServicePointType.SHELTER, ServicePointType.REST_POINT)]
        
        if not shelters:
            return None
        
        # Найти ближайшее
        nearest = min(shelters, key=lambda sp: 
                     math.sqrt((sp.x - character.x)**2 + (sp.y - character.y)**2))
        
        return BackgroundTaskFactory.create_rest_goal(nearest.x, nearest.y)
