"""
Ядро симуляции: события, перечисления, исключения.
"""

from core.enums import AnomalyType, DamageType, POIType, ServicePointType, SimPhase, TerrainType
from core.exceptions import ConfigError, InvalidCoordinateError, MapError, PathNotFoundError, SimulationError

__all__ = [
    "SimPhase",
    "TerrainType",
    "DamageType",
    "AnomalyType",
    "POIType",
    "ServicePointType",
    "SimulationError",
    "MapError",
    "PathNotFoundError",
    "InvalidCoordinateError",
    "ConfigError",
]
