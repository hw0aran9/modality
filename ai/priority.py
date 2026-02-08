"""
Вычисление приоритетов целей на основе состояния персонажа.
"""
from __future__ import annotations
from typing import TYPE_CHECKING
import time

from core.enums import GoalType

if TYPE_CHECKING:
    from characters.character import Character
    from ai.goal import GoalNode


class PriorityCalculator:
    """Вычисляет модификаторы приоритетов на основе состояния персонажа (FR-6.5)."""
    
    @staticmethod
    def compute_state_modifier(character: Character, goal_type: GoalType) -> float:
        """Вычисляет модификатор состояния для цели.
        
        Примеры:
        - FIND_FOOD: модификатор растёт при низкой сытости
        - SLEEP: модификатор растёт при низкой бодрости
        - SURVIVE: модификатор максимален при критическом HP
        - FLEE: модификатор растёт при низком HP и наличии врагов
        
        Args:
            character: Персонаж.
            goal_type: Тип цели.
            
        Returns:
            Модификатор приоритета.
        """
        modifier = 0.0
        
        # Получить статы персонажа
        hp_percent = character.hp / character.max_hp if character.max_hp > 0 else 0.0
        
        # Для сталкеров используем stats
        if hasattr(character, 'stats'):
            stats = character.stats
            satiety = stats.satiety
            vigor = stats.vigor
        else:
            # Для мутантов используем упрощённую модель
            satiety = 50.0
            vigor = 50.0
        
        # Модификаторы в зависимости от типа цели
        if goal_type == GoalType.FIND_FOOD or goal_type == GoalType.EAT:
            # Чем ниже сытость, тем выше приоритет
            if satiety < 20:
                modifier = 10.0
            elif satiety < 40:
                modifier = 5.0
            elif satiety < 60:
                modifier = 2.0
        
        elif goal_type == GoalType.SLEEP or goal_type == GoalType.FIND_SHELTER:
            # Чем ниже бодрость, тем выше приоритет
            if vigor < 20:
                modifier = 8.0
            elif vigor < 40:
                modifier = 4.0
            elif vigor < 60:
                modifier = 1.0
        
        elif goal_type == GoalType.SURVIVE:
            # Критическое HP
            if hp_percent < 0.2:
                modifier = 20.0
            elif hp_percent < 0.4:
                modifier = 10.0
            elif hp_percent < 0.6:
                modifier = 5.0
        
        elif goal_type == GoalType.FLEE:
            # Низкое HP увеличивает приоритет бегства
            if hp_percent < 0.3:
                modifier = 15.0
            elif hp_percent < 0.5:
                modifier = 8.0
            elif hp_percent < 0.7:
                modifier = 3.0
        
        elif goal_type == GoalType.REST_AT_BASE:
            # Комбинация низкого HP, сытости и бодрости
            if hp_percent < 0.5 or satiety < 40 or vigor < 40:
                modifier = 5.0
        
        return modifier
    
    @staticmethod
    def compute_urgency(character: Character, goal: GoalNode) -> float:
        """Вычисляет фактор срочности.
        
        Учитывает:
        - Время с момента создания цели
        - Критичность состояния персонажа
        - Расстояние до цели
        
        Args:
            character: Персонаж.
            goal: Цель.
            
        Returns:
            Фактор срочности (обычно 0.5 - 2.0).
        """
        urgency = 1.0
        
        # Время с момента создания (старые цели становятся срочнее)
        if goal.created_at > 0:
            age = time.time() - goal.created_at
            if age > 300:  # 5 минут
                urgency *= 1.5
            elif age > 600:  # 10 минут
                urgency *= 2.0
        
        # Критичность состояния
        hp_percent = character.hp / character.max_hp if character.max_hp > 0 else 0.0
        if hp_percent < 0.2:
            urgency *= 1.8
        elif hp_percent < 0.4:
            urgency *= 1.3
        
        # Расстояние до цели (близкие цели срочнее)
        if goal.target_x is not None and goal.target_y is not None:
            dx = character.x - goal.target_x
            dy = character.y - goal.target_y
            distance = (dx * dx + dy * dy) ** 0.5
            
            if distance < 50:
                urgency *= 1.3
            elif distance > 500:
                urgency *= 0.8
        
        return urgency
    
    @staticmethod
    def should_interrupt(character: Character, current_goal: GoalNode) -> GoalType | None:
        """Проверяет, нужно ли прервать текущую цель (FR-6.6.5).
        
        Возвращает тип цели-прерывания или None.
        Прерывания:
        - HP < 20% → SURVIVE / FLEE
        - Голод = 0 → FIND_FOOD
        - Бодрость = 0 → SLEEP
        
        Args:
            character: Персонаж.
            current_goal: Текущая цель.
            
        Returns:
            Тип цели-прерывания или None.
        """
        hp_percent = character.hp / character.max_hp if character.max_hp > 0 else 0.0
        
        # Критическое HP
        if hp_percent < 0.2:
            # Если уже не бежим и не выживаем
            if current_goal.goal_type not in (GoalType.FLEE, GoalType.SURVIVE):
                return GoalType.FLEE
        
        # Для сталкеров проверяем stats
        if hasattr(character, 'stats'):
            stats = character.stats
            
            # Критический голод
            if stats.satiety <= 0:
                if current_goal.goal_type != GoalType.FIND_FOOD:
                    return GoalType.FIND_FOOD
            
            # Критическая усталость
            if stats.vigor <= 0:
                if current_goal.goal_type not in (GoalType.SLEEP, GoalType.FIND_SHELTER):
                    return GoalType.SLEEP
        
        return None
