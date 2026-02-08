"""
DAG-дерево целей персонажа.
"""
from __future__ import annotations
from typing import TYPE_CHECKING

from core.enums import GoalStatus
from ai.goal import GoalNode

if TYPE_CHECKING:
    from characters.character import Character


class GoalTree:
    """DAG-дерево целей персонажа."""
    
    def __init__(self, owner_id: int) -> None:
        """Инициализирует дерево целей.
        
        Args:
            owner_id: ID владельца (персонажа).
        """
        self.owner_id = owner_id
        self._goals: dict[int, GoalNode] = {}  # ID -> GoalNode
        self._root_goals: list[int] = []  # ID корневых целей
        self._next_goal_id = 1
        self._active_goal_id: int | None = None
    
    def add_goal(self, goal: GoalNode, parent_id: int | None = None) -> None:
        """Добавляет цель в дерево.
        
        Args:
            goal: Цель для добавления.
            parent_id: ID родительской цели (None для корневой).
        """
        # Присвоить ID, если не задан
        if goal.id == 0:
            goal.id = self._next_goal_id
            self._next_goal_id += 1
        
        self._goals[goal.id] = goal
        
        if parent_id is None:
            # Корневая цель
            if goal.id not in self._root_goals:
                self._root_goals.append(goal.id)
        else:
            # Добавить как подзадачу
            parent = self._goals.get(parent_id)
            if parent is not None and goal not in parent.children:
                parent.children.append(goal)
    
    def remove_goal(self, goal_id: int) -> None:
        """Удаляет цель и все подзадачи.
        
        Args:
            goal_id: ID цели для удаления.
        """
        goal = self._goals.get(goal_id)
        if goal is None:
            return
        
        # Рекурсивно удалить подзадачи
        for child in goal.children[:]:
            self.remove_goal(child.id)
        
        # Удалить из корневых
        if goal_id in self._root_goals:
            self._root_goals.remove(goal_id)
        
        # Удалить из словаря
        del self._goals[goal_id]
        
        # Сбросить активную цель, если это она
        if self._active_goal_id == goal_id:
            self._active_goal_id = None
    
    def get_root_goals(self) -> list[GoalNode]:
        """Возвращает корневые цели.
        
        Returns:
            Список корневых целей.
        """
        return [self._goals[gid] for gid in self._root_goals if gid in self._goals]
    
    def get_active_goal(self) -> GoalNode | None:
        """Возвращает текущую активную цель (IN_PROGRESS с наивысшим приоритетом).
        
        Returns:
            Активная цель или None.
        """
        if self._active_goal_id is not None:
            return self._goals.get(self._active_goal_id)
        return None
    
    def get_current_leaf(self) -> GoalNode | None:
        """Возвращает текущую элементарную задачу (лист дерева).
        
        Returns:
            Текущая элементарная задача или None.
        """
        active = self.get_active_goal()
        if active is None:
            return None
        
        # Спуститься к листу
        while not active.is_leaf():
            child = active.get_active_child()
            if child is None:
                # Выбрать первую доступную подзадачу
                for child in active.children:
                    if child.status == GoalStatus.PENDING and child.is_completable(self._goals):
                        child.set_status(GoalStatus.IN_PROGRESS)
                        break
                else:
                    # Нет доступных подзадач
                    return None
            active = child
        
        return active
    
    def update_priorities(self, character: Character) -> None:
        """Пересчитывает приоритеты всех целей на основе состояния персонажа.
        
        Args:
            character: Персонаж-владелец.
        """
        from ai.priority import PriorityCalculator
        
        for goal in self._goals.values():
            if goal.status in (GoalStatus.PENDING, GoalStatus.IN_PROGRESS):
                state_modifier = PriorityCalculator.compute_state_modifier(character, goal.goal_type)
                goal.urgency_factor = PriorityCalculator.compute_urgency(character, goal)
                # Приоритет будет вычислен при выборе
    
    def tick(self, character: Character) -> GoalNode | None:
        """Обновляет дерево: проверяет завершение, выбирает следующую задачу.
        
        Args:
            character: Персонаж-владелец.
            
        Returns:
            Текущая элементарная задача для выполнения.
        """
        # Проверить завершение активной цели
        active = self.get_active_goal()
        if active is not None:
            if active.check_completion(character):
                active.set_status(GoalStatus.COMPLETED)
                self._active_goal_id = None
                active = None
        
        # Если нет активной цели, выбрать новую
        if active is None:
            active = self._select_next_goal(character)
            if active is not None:
                active.set_status(GoalStatus.IN_PROGRESS)
                self._active_goal_id = active.id
        
        # Вернуть текущую элементарную задачу
        return self.get_current_leaf()
    
    def _select_next_goal(self, character: Character) -> GoalNode | None:
        """Выбирает следующую цель с наивысшим приоритетом.
        
        Args:
            character: Персонаж-владелец.
            
        Returns:
            Выбранная цель или None.
        """
        from ai.priority import PriorityCalculator
        
        candidates: list[tuple[float, GoalNode]] = []
        
        for goal in self.get_root_goals():
            if goal.status == GoalStatus.PENDING and goal.is_completable(self._goals):
                state_modifier = PriorityCalculator.compute_state_modifier(character, goal.goal_type)
                priority = goal.compute_priority(state_modifier)
                candidates.append((priority, goal))
        
        if not candidates:
            return None
        
        # Выбрать цель с наивысшим приоритетом
        candidates.sort(key=lambda x: x[0], reverse=True)
        return candidates[0][1]
    
    def get_all_goals(self) -> list[GoalNode]:
        """Все цели в дереве (для инспектора).
        
        Returns:
            Список всех целей.
        """
        return list(self._goals.values())
    
    def get_goal(self, goal_id: int) -> GoalNode | None:
        """Получить цель по ID.
        
        Args:
            goal_id: ID цели.
            
        Returns:
            Цель или None.
        """
        return self._goals.get(goal_id)
    
    def clear(self) -> None:
        """Очищает все цели."""
        self._goals.clear()
        self._root_goals.clear()
        self._active_goal_id = None
        self._next_goal_id = 1
