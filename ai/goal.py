"""
Узел DAG — цель или задача персонажа.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Callable

from core.enums import GoalType, GoalStatus, LogicOperator

if TYPE_CHECKING:
    from characters.character import Character


@dataclass
class GoalNode:
    """Узел DAG — цель или задача."""
    
    id: int
    name: str
    description: str
    goal_type: GoalType
    status: GoalStatus = GoalStatus.PENDING
    
    # Приоритет (FR-6.5)
    weight: float = 1.0           # Вес цели
    urgency_factor: float = 1.0   # Фактор срочности
    
    # Структура DAG
    child_logic: LogicOperator = LogicOperator.ALL
    children: list[GoalNode] = field(default_factory=list)
    dependencies: list[int] = field(default_factory=list)  # ID зависимостей
    
    # Целевая позиция (для задач перемещения)
    target_x: int | None = None
    target_y: int | None = None
    
    # Проверка завершения
    completion_check: Callable[[Character, GoalNode], bool] | None = None
    
    # Метаданные
    created_at: float = 0.0  # Игровое время создания
    
    def compute_priority(self, state_modifier: float = 0.0) -> float:
        """Вычисляет приоритет: (weight + state_modifier) * urgency_factor.
        
        Args:
            state_modifier: Модификатор на основе состояния персонажа.
            
        Returns:
            Вычисленный приоритет.
        """
        return (self.weight + state_modifier) * self.urgency_factor
    
    def is_completable(self, all_goals: dict[int, GoalNode]) -> bool:
        """Проверяет, выполнены ли все зависимости.
        
        Args:
            all_goals: Словарь всех целей по ID.
            
        Returns:
            True, если все зависимости завершены.
        """
        for dep_id in self.dependencies:
            dep_goal = all_goals.get(dep_id)
            if dep_goal is None or dep_goal.status != GoalStatus.COMPLETED:
                return False
        return True
    
    def check_completion(self, character: Character) -> bool:
        """Проверяет критерии завершения.
        
        Args:
            character: Персонаж, выполняющий цель.
            
        Returns:
            True, если цель завершена.
        """
        if self.completion_check is not None:
            return self.completion_check(character, self)
        
        # Проверка по умолчанию для целей перемещения
        if self.target_x is not None and self.target_y is not None:
            dx = character.x - self.target_x
            dy = character.y - self.target_y
            distance = (dx * dx + dy * dy) ** 0.5
            return distance < 5.0  # Достигли цели
        
        # Проверка завершения подзадач
        if self.children:
            if self.child_logic == LogicOperator.ALL:
                return all(child.status == GoalStatus.COMPLETED for child in self.children)
            elif self.child_logic == LogicOperator.ANY:
                return any(child.status == GoalStatus.COMPLETED for child in self.children)
        
        return False
    
    def set_status(self, status: GoalStatus) -> None:
        """Устанавливает статус.
        
        Args:
            status: Новый статус.
        """
        self.status = status
    
    def is_leaf(self) -> bool:
        """Проверяет, является ли узел листом (нет подзадач).
        
        Returns:
            True, если это лист.
        """
        return len(self.children) == 0
    
    def get_active_child(self) -> GoalNode | None:
        """Возвращает активную подзадачу.
        
        Returns:
            Активная подзадача или None.
        """
        for child in self.children:
            if child.status == GoalStatus.IN_PROGRESS:
                return child
        return None
    
    def __repr__(self) -> str:
        """Строковое представление."""
        return (f"GoalNode(id={self.id}, name='{self.name}', "
                f"type={self.goal_type.name}, status={self.status.name})")
