"""
События симуляции.
"""

import time
from dataclasses import dataclass

from core.enums import AnomalyType, CharacterState, DamageType, SimPhase


@dataclass(frozen=True)
class Event:
    """Базовое событие."""
    timestamp: float  # Игровое время
    real_time: float  # Реальное время

    def __post_init__(self) -> None:
        """Устанавливает real_time, если не задано."""
        if self.real_time == 0.0:
            object.__setattr__(self, 'real_time', time.time())


@dataclass(frozen=True)
class MapChangedEvent(Event):
    """Событие изменения карты."""
    x: int
    y: int
    change_type: str


@dataclass(frozen=True)
class AnomalySpawnedEvent(Event):
    """Событие появления аномалии."""
    anomaly_id: int
    anomaly_type: AnomalyType
    center_x: int
    center_y: int
    radius: float


@dataclass(frozen=True)
class AnomalyRemovedEvent(Event):
    """Событие удаления аномалии."""
    anomaly_id: int


@dataclass(frozen=True)
class CharacterMovedEvent(Event):
    """Событие перемещения персонажа."""
    character_id: int
    from_x: int
    from_y: int
    to_x: int
    to_y: int


@dataclass(frozen=True)
class CharacterDamagedEvent(Event):
    """Событие получения урона персонажем."""
    character_id: int
    damage: float
    damage_type: DamageType
    source_id: int | None = None


@dataclass(frozen=True)
class CharacterDiedEvent(Event):
    """Событие гибели персонажа."""
    character_id: int
    cause: str = ""


@dataclass(frozen=True)
class CharacterStateChangedEvent(Event):
    """Событие смены состояния персонажа."""
    character_id: int
    old_state: CharacterState = CharacterState.IDLE
    new_state: CharacterState = CharacterState.IDLE


@dataclass(frozen=True)
class SimPhaseChangedEvent(Event):
    """Событие смены фазы симуляции."""
    old_phase: SimPhase = SimPhase.PREPARATION
    new_phase: SimPhase = SimPhase.PREPARATION


@dataclass(frozen=True)
class TimeSpeedChangedEvent(Event):
    """Событие изменения скорости симуляции."""
    old_speed: float = 1.0
    new_speed: float = 1.0


@dataclass(frozen=True)
class GoalStartedEvent(Event):
    """Событие начала выполнения цели."""
    character_id: int
    goal_id: int
    goal_type: str


@dataclass(frozen=True)
class GoalCompletedEvent(Event):
    """Событие завершения цели."""
    character_id: int
    goal_id: int
    goal_type: str


@dataclass(frozen=True)
class GoalFailedEvent(Event):
    """Событие провала цели."""
    character_id: int
    goal_id: int
    goal_type: str
    reason: str = ""


@dataclass(frozen=True)
class VisionEvent(Event):
    """Событие обнаружения персонажа в поле зрения."""
    observer_id: int
    spotted_id: int
    distance: float
