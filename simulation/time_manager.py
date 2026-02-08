"""Управление игровым временем."""

from config.settings import (
    DEFAULT_SPEED_MULTIPLIER,
    MIN_SPEED_MULTIPLIER,
    MAX_SPEED_MULTIPLIER,
    SPEED_STEP,
)


class TimeManager:
    """
    Управление игровым временем.

    Игровое время хранится в секундах симуляции.
    Базовое соотношение: 1 игровая минута = 6 реальных секунд при speed_multiplier=10.

    Формула: game_delta = real_delta * speed_multiplier

    Attributes:
        _game_time: Текущее игровое время в секундах.
        _speed_multiplier: Множитель скорости симуляции.
        _paused: Флаг паузы (время не продвигается).
    """

    # Константы для форматирования
    SECONDS_PER_MINUTE = 60
    MINUTES_PER_HOUR = 60
    HOURS_PER_DAY = 24
    SECONDS_PER_HOUR = SECONDS_PER_MINUTE * MINUTES_PER_HOUR
    SECONDS_PER_DAY = SECONDS_PER_HOUR * HOURS_PER_DAY

    # Время дня (FR-10.5: день/ночь влияет на поведение мутантов)
    DAY_START_HOUR = 6   # 06:00
    DAY_END_HOUR = 22    # 22:00

    def __init__(self, speed_multiplier: float = DEFAULT_SPEED_MULTIPLIER) -> None:
        """
        Инициализирует менеджер времени.

        Args:
            speed_multiplier: Начальный множитель скорости.
        """
        self._game_time: float = 0.0  # Игровые секунды от начала
        self._speed_multiplier: float = max(MIN_SPEED_MULTIPLIER,
                                             min(MAX_SPEED_MULTIPLIER, speed_multiplier))
        self._paused: bool = False
        self._total_real_time: float = 0.0  # Общее реальное время

    def advance(self, real_delta: float) -> float:
        """
        Продвигает игровое время на основе реального delta.

        Args:
            real_delta: Реальное время в секундах (обычно 1/60 при 60 FPS).

        Returns:
            game_delta — продвижение игрового времени в секундах.
        """
        self._total_real_time += real_delta

        if self._paused:
            return 0.0

        game_delta = real_delta * self._speed_multiplier
        self._game_time += game_delta
        return game_delta

    @property
    def game_time(self) -> float:
        """Текущее игровое время в секундах."""
        return self._game_time

    @property
    def game_time_minutes(self) -> float:
        """Текущее игровое время в минутах."""
        return self._game_time / self.SECONDS_PER_MINUTE

    @property
    def game_time_formatted(self) -> str:
        """
        Возвращает время в формате 'День X, HH:MM'.

        Returns:
            Отформатированная строка времени.
        """
        total_seconds = int(self._game_time)
        day = total_seconds // self.SECONDS_PER_DAY + 1
        remaining = total_seconds % self.SECONDS_PER_DAY
        hours = remaining // self.SECONDS_PER_HOUR
        minutes = (remaining % self.SECONDS_PER_HOUR) // self.SECONDS_PER_MINUTE
        return f"День {day}, {hours:02d}:{minutes:02d}"

    @property
    def current_hour(self) -> int:
        """Текущий час игрового времени (0-23)."""
        total_seconds = int(self._game_time)
        remaining = total_seconds % self.SECONDS_PER_DAY
        return remaining // self.SECONDS_PER_HOUR

    @property
    def is_day(self) -> bool:
        """True, если сейчас день (06:00-22:00)."""
        hour = self.current_hour
        return self.DAY_START_HOUR <= hour < self.DAY_END_HOUR

    @property
    def is_night(self) -> bool:
        """True, если сейчас ночь."""
        return not self.is_day

    def set_speed(self, multiplier: float) -> None:
        """
        Устанавливает множитель скорости.

        Args:
            multiplier: Новый множитель (ограничивается MIN/MAX).
        """
        self._speed_multiplier = max(MIN_SPEED_MULTIPLIER,
                                      min(MAX_SPEED_MULTIPLIER, multiplier))

    def get_speed(self) -> float:
        """Возвращает текущий множитель скорости."""
        return self._speed_multiplier

    def speed_up(self) -> None:
        """Увеличивает скорость на SPEED_STEP."""
        self.set_speed(self._speed_multiplier + SPEED_STEP)

    def speed_down(self) -> None:
        """Уменьшает скорость на SPEED_STEP."""
        self.set_speed(self._speed_multiplier - SPEED_STEP)

    @property
    def paused(self) -> bool:
        """True, если время на паузе."""
        return self._paused

    def set_paused(self, paused: bool) -> None:
        """Устанавливает состояние паузы."""
        self._paused = paused

    @property
    def total_real_time(self) -> float:
        """Общее реальное время с начала симуляции."""
        return self._total_real_time

    def set_game_time(self, game_time: float) -> None:
        """
        Устанавливает игровое время напрямую (для загрузки сохранений).

        Args:
            game_time: Игровое время в секундах.
        """
        self._game_time = max(0.0, game_time)

    @property
    def day_number(self) -> int:
        """Номер текущего дня (начиная с 1)."""
        return int(self._game_time) // self.SECONDS_PER_DAY + 1
