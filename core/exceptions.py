"""
Исключения для симуляции Зоны.
"""


class SimulationError(Exception):
    """Базовое исключение для ошибок симуляции."""
    pass


class MapError(SimulationError):
    """Ошибка, связанная с картой."""
    pass


class PathNotFoundError(MapError):
    """Путь не найден."""
    pass


class InvalidCoordinateError(MapError):
    """Недопустимые координаты."""
    pass


class ConfigError(SimulationError):
    """Ошибка конфигурации."""
    pass
