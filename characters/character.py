"""Базовый класс персонажа."""
from __future__ import annotations
from typing import TYPE_CHECKING
import math
from core.enums import CharacterState, DamageType
from characters import stats

if TYPE_CHECKING:
    from ai.goal_tree import GoalTree


class Character:
    """Базовый класс персонажа (FR-2.2)."""

    def __init__(self, char_id: int, name: str,
                 strength: int, endurance: int, agility: int,
                 x: int, y: int) -> None:
        """Инициализирует персонажа.

        Args:
            char_id: Уникальный идентификатор персонажа.
            name: Имя персонажа.
            strength: Характеристика силы.
            endurance: Характеристика выносливости.
            agility: Характеристика ловкости.
            x: Координата X на карте.
            y: Координата Y на карте.
        """
        # ID и имя
        self.id = char_id
        self.name = name

        # Характеристики (постоянные)
        self.strength = strength
        self.endurance = endurance
        self.agility = agility

        # Позиция
        self.x = x
        self.y = y

        # Состояние
        self.state = CharacterState.IDLE

        # Физические свойства (FR-2.2.15, FR-2.2.16)
        self.mass_grams: float = 80000.0
        self.radiation_msv: float = 0.0

        # Сопротивления (FR-2.2.17-2.2.19) — процент снижения урона
        self.resistances: dict[DamageType, float] = {dt: 0.0 for dt in DamageType}

        # Маршрут
        self.current_path: list[tuple[int, int]] = []
        self.path_index: int = 0
        self._move_progress: float = 0.0  # Прогресс между узлами (0.0-1.0)

        # Вычисляемые свойства (инициализируются в compute_properties)
        self.max_hp: float = 0.0
        self.current_hp: float = 0.0
        self.hp_regen_rate: float = 0.0
        self.base_movement_speed: float = 0.0
        self.max_hunger: float = 0.0
        self.current_hunger: float = 0.0
        self._hunger_timer: float = 0.0
        self._hunger_decay_interval: float = 0.0
        self.max_stamina: float = 0.0
        self.current_stamina: float = 0.0
        self.stamina_regen_rate: float = 0.0

        # Таймер получения урона (для регенерации)
        self._last_damage_time: float = 0.0
        self._damage_cooldown: float = 5.0  # Секунд без урона для регенерации

        # AI - дерево целей (устанавливается DecisionEngine)
        self.goal_tree: GoalTree | None = None

        # Вычисляем свойства
        self.compute_properties()

    def compute_properties(self) -> None:
        """Пересчитывает все вычисляемые свойства из характеристик."""
        self.max_hp = stats.compute_max_hp(self.endurance)
        self.current_hp = min(self.current_hp, self.max_hp) if self.current_hp > 0 else self.max_hp
        self.hp_regen_rate = stats.compute_hp_regen_rate(self.endurance)
        self.base_movement_speed = stats.compute_movement_speed(self.agility)
        self.max_hunger = stats.compute_max_hunger(self.endurance)
        self.current_hunger = min(self.current_hunger, self.max_hunger) if self.current_hunger > 0 else self.max_hunger
        self._hunger_decay_interval = stats.compute_hunger_decay_interval(self.endurance)
        self.max_stamina = stats.compute_max_stamina(self.endurance)
        self.current_stamina = min(self.current_stamina, self.max_stamina) if self.current_stamina > 0 else self.max_stamina
        self.stamina_regen_rate = stats.compute_stamina_regen_rate(self.endurance)

    def update(self, delta_time: float, game_time: float = 0.0) -> None:
        """Обновляет состояние персонажа за один тик.

        Args:
            delta_time: Время тика в игровых секундах.
            game_time: Текущее игровое время (для таймеров).
        """
        if not self.is_alive:
            return

        # Убывание сытости (FR-2.2.8-2.2.9)
        self._hunger_timer += delta_time
        if self._hunger_timer >= self._hunger_decay_interval:
            self.current_hunger = max(0.0, self.current_hunger - 1.0)
            self._hunger_timer -= self._hunger_decay_interval

        # Регенерация HP (FR-2.2.6) — только если не получал урон недавно
        if game_time - self._last_damage_time >= self._damage_cooldown:
            if self.current_hp < self.max_hp:
                regen = self.hp_regen_rate * (delta_time / 60.0)  # regen_rate в минуту
                self.current_hp = min(self.max_hp, self.current_hp + regen)

        # Бодрость (FR-2.2.11-2.2.13)
        if self.state == CharacterState.MOVING:
            # Убывает при движении
            self.current_stamina = max(0.0, self.current_stamina - delta_time * 0.5)
        elif self.state in (CharacterState.IDLE, CharacterState.RESTING):
            # Восстанавливается в покое
            regen = self.stamina_regen_rate * delta_time
            self.current_stamina = min(self.max_stamina, self.current_stamina + regen)

        # Движение по маршруту
        if self.state == CharacterState.MOVING and self.current_path:
            self.move_step(delta_time)

    def take_damage(self, amount: float, damage_type: DamageType, game_time: float = 0.0) -> float:
        """Применяет урон с учётом сопротивлений.

        Args:
            amount: Базовый урон.
            damage_type: Тип урона.
            game_time: Текущее игровое время.

        Returns:
            Фактический нанесённый урон.
        """
        resistance = self.resistances.get(damage_type, 0.0)
        actual_damage = amount * (1.0 - resistance / 100.0)
        actual_damage = max(0.0, actual_damage)

        self.current_hp -= actual_damage
        self._last_damage_time = game_time

        if self.current_hp <= 0:
            self.current_hp = 0
            self.state = CharacterState.DEAD

        return actual_damage

    def set_path(self, path: list[tuple[int, int]]) -> None:
        """Устанавливает маршрут для движения.

        Args:
            path: Список координат (x, y) маршрута.
        """
        self.current_path = path
        self.path_index = 0
        self._move_progress = 0.0
        if path:
            self.state = CharacterState.MOVING

    def move_step(self, delta_time: float) -> bool:
        """Делает один шаг по маршруту.

        Args:
            delta_time: Время тика в секундах.

        Returns:
            True, если достиг конца маршрута.
        """
        if not self.current_path or self.path_index >= len(self.current_path) - 1:
            self.state = CharacterState.IDLE
            self.current_path = []
            self.path_index = 0
            return True

        # Эффективная скорость (FR-2.2.14)
        effective_speed = self.get_effective_speed()

        # Продвигаемся по маршруту
        self._move_progress += effective_speed * delta_time

        while self._move_progress >= 1.0 and self.path_index < len(self.current_path) - 1:
            self._move_progress -= 1.0
            self.path_index += 1
            next_pos = self.current_path[self.path_index]
            self.x = next_pos[0]
            self.y = next_pos[1]

        if self.path_index >= len(self.current_path) - 1:
            self.state = CharacterState.IDLE
            self.current_path = []
            self.path_index = 0
            self._move_progress = 0.0
            return True

        return False

    def get_effective_speed(self) -> float:
        """Вычисляет эффективную скорость с учётом состояния (FR-2.2.14).

        Returns:
            Эффективная скорость в узлах/секунду.
        """
        speed = self.base_movement_speed

        # Модификатор сытости: при 0 сытости скорость -50%
        if self.max_hunger > 0:
            hunger_ratio = self.current_hunger / self.max_hunger
            speed *= 0.5 + 0.5 * hunger_ratio

        # Модификатор здоровья: при низком HP скорость снижается
        if self.max_hp > 0:
            hp_ratio = self.current_hp / self.max_hp
            if hp_ratio < 0.3:
                speed *= 0.5
            elif hp_ratio < 0.6:
                speed *= 0.75

        # Модификатор бодрости: при 0 бодрости скорость -40%
        if self.max_stamina > 0:
            stamina_ratio = self.current_stamina / self.max_stamina
            speed *= 0.6 + 0.4 * stamina_ratio

        return max(0.1, speed)  # Минимальная скорость

    @property
    def is_alive(self) -> bool:
        """True, если персонаж жив."""
        return self.state != CharacterState.DEAD

    @property
    def is_moving(self) -> bool:
        """True, если персонаж движется."""
        return self.state == CharacterState.MOVING

    def to_dict(self) -> dict:
        """Сериализация в словарь для инспектора.

        Returns:
            Словарь с данными персонажа.
        """
        return {
            "id": self.id,
            "name": self.name,
            "type": self.__class__.__name__,
            "state": self.state.name,
            "position": (self.x, self.y),
            "strength": self.strength,
            "endurance": self.endurance,
            "agility": self.agility,
            "hp": f"{self.current_hp:.1f}/{self.max_hp:.1f}",
            "hunger": f"{self.current_hunger:.1f}/{self.max_hunger:.1f}",
            "stamina": f"{self.current_stamina:.1f}/{self.max_stamina:.1f}",
            "mass_kg": f"{self.mass_grams / 1000:.1f}",
            "radiation_msv": f"{self.radiation_msv:.1f}",
            "movement_speed": f"{self.get_effective_speed():.2f}",
        }
    
    def get_current_goal_info(self) -> dict | None:
        """Возвращает информацию о текущей цели (для инспектора).
        
        Returns:
            Словарь с информацией о цели или None.
        """
        if self.goal_tree is None:
            return None
        
        active_goal = self.goal_tree.get_active_goal()
        if active_goal is None:
            return None
        
        current_task = self.goal_tree.get_current_leaf()
        
        return {
            "active_goal": active_goal.name,
            "goal_type": active_goal.goal_type.name,
            "goal_status": active_goal.status.name,
            "current_task": current_task.name if current_task else "None",
            "task_type": current_task.goal_type.name if current_task else "None",
            "target": f"({active_goal.target_x}, {active_goal.target_y})" if active_goal.target_x is not None else "None",
        }
