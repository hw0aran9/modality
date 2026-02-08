"""Управление фазами симуляции."""

from core.enums import SimPhase
from core.event_bus import EventBus
from core.events import SimPhaseChangedEvent


class PhaseManager:
    """
    Управление фазами симуляции (FR-0.1.1).

    Фазы:
    - PREPARATION: создание персонажей, расстановка, назначение целей
    - ACTIVE: выполнение симуляции
    - PAUSED: все вычисления остановлены, можно редактировать

    Допустимые переходы:
    - PREPARATION -> ACTIVE (start_simulation)
    - ACTIVE -> PAUSED (pause)
    - PAUSED -> ACTIVE (resume)
    """

    def __init__(self, event_bus: EventBus) -> None:
        """
        Инициализирует менеджер фаз.

        Args:
            event_bus: Шина событий для публикации смены фаз.
        """
        self._current_phase: SimPhase = SimPhase.PREPARATION
        self._event_bus = event_bus

    @property
    def current_phase(self) -> SimPhase:
        """Текущая фаза симуляции."""
        return self._current_phase

    def _change_phase(self, new_phase: SimPhase) -> None:
        """
        Выполняет смену фазы и публикует событие.

        Args:
            new_phase: Новая фаза.
        """
        old_phase = self._current_phase
        self._current_phase = new_phase
        self._event_bus.publish(SimPhaseChangedEvent(
            timestamp=0.0,
            real_time=0.0,
            old_phase=old_phase,
            new_phase=new_phase,
        ))

    def start_simulation(self) -> bool:
        """
        Переход: PREPARATION -> ACTIVE.

        Returns:
            True, если переход выполнен.
        """
        if self._current_phase == SimPhase.PREPARATION:
            self._change_phase(SimPhase.ACTIVE)
            return True
        return False

    def pause(self) -> bool:
        """
        Переход: ACTIVE -> PAUSED.

        Returns:
            True, если переход выполнен.
        """
        if self._current_phase == SimPhase.ACTIVE:
            self._change_phase(SimPhase.PAUSED)
            return True
        return False

    def resume(self) -> bool:
        """
        Переход: PAUSED -> ACTIVE.

        Returns:
            True, если переход выполнен.
        """
        if self._current_phase == SimPhase.PAUSED:
            self._change_phase(SimPhase.ACTIVE)
            return True
        return False

    def toggle_pause(self) -> None:
        """Переключает между ACTIVE и PAUSED."""
        if self._current_phase == SimPhase.ACTIVE:
            self.pause()
        elif self._current_phase == SimPhase.PAUSED:
            self.resume()

    @property
    def is_active(self) -> bool:
        """True, если симуляция активна."""
        return self._current_phase == SimPhase.ACTIVE

    @property
    def is_paused(self) -> bool:
        """True, если симуляция на паузе."""
        return self._current_phase == SimPhase.PAUSED

    @property
    def is_preparation(self) -> bool:
        """True, если симуляция в фазе подготовки."""
        return self._current_phase == SimPhase.PREPARATION
