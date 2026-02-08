"""
Перечисления для симуляции Зоны.
"""

from enum import Enum, auto


class SimPhase(Enum):
    """Фаза симуляции."""
    PREPARATION = auto()
    ACTIVE = auto()
    PAUSED = auto()


class TerrainType(Enum):
    """Типы местности."""
    GROUND = 0        # Земля (по умолчанию)
    ASPHALT = 1       # Асфальт
    FOREST = 2        # Лес
    BUSHES = 3        # Кустарники
    SHALLOW_WATER = 4 # Неглубокая вода
    SWAMP = 5         # Болото
    DEEP_WATER = 6    # Глубокая вода


class DamageType(Enum):
    """Типы урона."""
    IMPACT = 0        # Ударное
    RUPTURE = 1       # Разрывное
    ELECTRIC = 2      # Электрическое
    THERMAL = 3       # Термическое
    PSI = 4           # Психическое
    RADIATION = 5     # Радиационное
    KINETIC = 6       # Кинетическое (пули)


class AnomalyType(Enum):
    """Типы аномалий."""
    BURNER = 0        # Жарка (термический)
    ELECTRO = 1       # Электроловушка
    PSI_FOG = 2       # Туман Разума (психический)
    ACID = 3          # Кислотное Болото (токсический)
    ICE_CRACK = 4     # Ледяная Трещина (холод)


class POIType(Enum):
    """Типы точек интереса."""
    ANOMALY_ZONE = 0  # Аномальная зона
    INTERESTING_OBJECT = 1  # Интересный объект


class ServicePointType(Enum):
    """Типы сервисных точек."""
    ENTRANCE_EXIT = 0
    TRADER = 1
    TECHNICIAN = 2
    DOCTOR = 3
    QUEST_GIVER = 4
    FACTION_LEADER = 5
    REST_POINT = 6
    SHELTER = 7
    WORKSHOP = 8
    MUTANT_LAIR = 9


class MutantGenus(Enum):
    """Род мутанта."""
    CANINE = auto()      # Собаки
    UNGULATE = auto()    # Копытные
    HUMANOID = auto()    # Гуманоиды
    PSI_CREATURE = auto() # Пси-существа
    RODENT = auto()      # Грызуны


class MutantSpecies(Enum):
    """Вид мутанта."""
    BLIND_DOG = auto()    # Слепой пёс
    PSEUDODOG = auto()    # Псевдопёс
    FLESH = auto()        # Плоть
    BOAR = auto()         # Кабан
    CONTROLLER = auto()   # Контролёр
    BURER = auto()        # Бюрер
    ZOMBIE = auto()       # Зомби
    BLOODSUCKER = auto()  # Кровосос
    TUSHKANO = auto()     # Тушкано
    RAT = auto()          # Крыса


class StalkerRank(Enum):
    """Звания сталкеров (FR-2.3.19)."""
    NOVICE = auto()       # Новичок (0-200)
    EXPERIENCED = auto()  # Опытный (201-500)
    VETERAN = auto()      # Ветеран (501-1000)
    MASTER = auto()       # Мастер (1001-1500)
    LEGEND = auto()       # Легенда Зоны (1501+)


class CharacterState(Enum):
    """Состояние персонажа."""
    IDLE = auto()
    MOVING = auto()
    FIGHTING = auto()
    RESTING = auto()
    TRADING = auto()
    DEAD = auto()


class GoalStatus(Enum):
    """Статус цели."""
    PENDING = auto()       # Ожидает выполнения
    IN_PROGRESS = auto()   # В процессе
    COMPLETED = auto()     # Завершена
    FAILED = auto()        # Провалена


class LogicOperator(Enum):
    """Логический оператор для подзадач."""
    ALL = auto()   # Выполнить все подзадачи
    ANY = auto()   # Выполнить любую одну


class GoalType(Enum):
    """Типы целей персонажей."""
    # Фоновые
    SURVIVE = auto()         # Выжить
    FIND_FOOD = auto()       # Найти еду
    EAT = auto()             # Поесть
    SLEEP = auto()           # Поспать
    FIND_SHELTER = auto()    # Найти укрытие
    # Сталкерские
    EXPLORE = auto()         # Исследовать
    HUNT_MUTANT = auto()     # Охота на мутанта
    COLLECT_ARTIFACT = auto() # Собрать артефакт
    TRADE = auto()           # Торговать
    REST_AT_BASE = auto()    # Отдых на базе
    MOVE_TO = auto()         # Переместиться в точку
    PATROL = auto()          # Патрулировать
    # Мутантские
    HUNT_PREY = auto()       # Охота на добычу
    DEFEND_TERRITORY = auto() # Защита территории
    FLEE = auto()            # Бегство
    WANDER = auto()          # Бродить


class ActionType(Enum):
    """Типы действий персонажей."""
    IDLE = auto()
    WALK = auto()
    RUN = auto()
    ATTACK = auto()
    SEARCH = auto()
    REST = auto()
    TRADE = auto()
    HIDE = auto()


class LogEventType(Enum):
    """Типы событий для логирования."""
    GOAL_STARTED = auto()
    GOAL_COMPLETED = auto()
    GOAL_FAILED = auto()
    COMBAT = auto()
    MOVEMENT = auto()
    DISCOVERY = auto()
    TRADE = auto()
    STATE_CHANGE = auto()
    DEATH = auto()
    SPAWN = auto()
