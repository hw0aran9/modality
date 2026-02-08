# Фаза 1 — Ядро и карта: Детальный план

## Обзор

Фаза 1 создаёт фундамент проекта: структуру пакетов, базовые типы данных, карту Зоны на NumPy-массивах, систему локаций/POI, аномалии, pathfinding и сериализацию. На выходе — рабочее ядро, которое можно тестировать без UI.

---

## Задачи Фазы 1

### 1.1 Инициализация проекта

**Файлы:**
- `pyproject.toml` — метаданные, зависимости, настройки ruff/mypy/pytest
- `main.py` — точка входа (заглушка)
- `.gitignore` — стандартный для Python
- `README.md` — описание проекта

**Действия:**
- Создать pyproject.toml с зависимостями: numpy, pyyaml, pygame-ce, pygame-gui, pytest, ruff, mypy
- Создать виртуальное окружение и установить зависимости
- Создать структуру директорий со всеми `__init__.py`

---

### 1.2 Перечисления и базовые типы

**Файл:** `core/enums.py`

```python
class SimPhase(Enum):
    PREPARATION = auto()
    ACTIVE = auto()
    PAUSED = auto()

class TerrainType(Enum):
    GROUND = 0        # Земля (по умолчанию)
    ASPHALT = 1       # Асфальт
    FOREST = 2        # Лес
    BUSHES = 3        # Кустарники
    SHALLOW_WATER = 4 # Неглубокая вода
    SWAMP = 5         # Болото
    DEEP_WATER = 6    # Глубокая вода

class DamageType(Enum):
    IMPACT = 0        # Ударное
    RUPTURE = 1       # Разрывное
    ELECTRIC = 2      # Электрическое
    THERMAL = 3       # Термическое
    PSI = 4           # Психическое
    RADIATION = 5     # Радиационное
    KINETIC = 6       # Кинетическое (пули)

class AnomalyType(Enum):
    BURNER = 0        # Жарка (термический)
    ELECTRO = 1       # Электроловушка
    PSI_FOG = 2       # Туман Разума (психический)
    ACID = 3          # Кислотное Болото (токсический)
    ICE_CRACK = 4     # Ледяная Трещина (холод)

class POIType(Enum):
    ANOMALY_ZONE = 0  # Аномальная зона
    INTERESTING_OBJECT = 1  # Интересный объект

class ServicePointType(Enum):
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
```

**Файл:** `core/exceptions.py`

```python
class SimulationError(Exception): ...
class MapError(SimulationError): ...
class PathNotFoundError(MapError): ...
class InvalidCoordinateError(MapError): ...
class ConfigError(SimulationError): ...
```

---

### 1.3 Шина событий

**Файл:** `core/event_bus.py`

Реализация паттерна pub/sub с thread-safe очередью.

```python
class EventBus:
    """Thread-safe event bus с поддержкой подписки по типу события."""

    def subscribe(self, event_type: type, callback: Callable) -> None: ...
    def unsubscribe(self, event_type: type, callback: Callable) -> None: ...
    def publish(self, event: Event) -> None: ...
    def process_pending() -> None: ...  # Обработка очереди в основном потоке
```

**Файл:** `core/events.py`

```python
@dataclass(frozen=True)
class Event:
    timestamp: float  # Игровое время
    real_time: float  # Реальное время

@dataclass(frozen=True)
class MapChangedEvent(Event):
    x: int
    y: int
    change_type: str

@dataclass(frozen=True)
class AnomalySpawnedEvent(Event):
    anomaly_id: int
    anomaly_type: AnomalyType
    center_x: int
    center_y: int
    radius: float

@dataclass(frozen=True)
class AnomalyRemovedEvent(Event):
    anomaly_id: int
```

---

### 1.4 Конфигурация типов местности

**Файл:** `config/settings.py`

```python
MAP_WIDTH = 8000
MAP_HEIGHT = 8000
MIN_ELEVATION = -5.0
MAX_ELEVATION = 20.0
ELEVATION_IMPASSABLE_THRESHOLD = 3.0  # Разница высот для непроходимости
DIAGONAL_COST_MULTIPLIER = 1.414  # sqrt(2)
```

**Файл:** `config/terrain_types.yaml`

```yaml
terrain_types:
  ground:
    id: 0
    name: Земля
    speed_modifier: 1.0
    passable: true
    visibility_modifier: 1.0
    cover_bonus: 0.0

  asphalt:
    id: 1
    name: Асфальт
    speed_modifier: 1.2
    passable: true
    visibility_modifier: 1.0
    cover_bonus: 0.0

  forest:
    id: 2
    name: Лес
    speed_modifier: 0.6
    passable: true
    visibility_modifier: 0.4
    cover_bonus: 0.5

  bushes:
    id: 3
    name: Кустарники
    speed_modifier: 0.8
    passable: true
    visibility_modifier: 0.7
    cover_bonus: 0.3

  shallow_water:
    id: 4
    name: Неглубокая вода
    speed_modifier: 0.3
    passable: true
    visibility_modifier: 1.0
    cover_bonus: 0.0

  swamp:
    id: 5
    name: Болото
    speed_modifier: 0.3
    passable: true
    visibility_modifier: 0.8
    cover_bonus: 0.0

  deep_water:
    id: 6
    name: Глубокая вода
    speed_modifier: 0.0
    passable: false
    visibility_modifier: 1.0
    cover_bonus: 0.0
```

**Файл:** `config/anomaly_types.yaml`

```yaml
anomaly_types:
  burner:
    id: 0
    name: Жарка
    damage_type: thermal
    base_damage: 15
    artifact_type: fire_crystal

  electro:
    id: 1
    name: Электроловушка
    damage_type: electric
    base_damage: 20
    artifact_type: lightning

  psi_fog:
    id: 2
    name: Туман Разума
    damage_type: psi
    base_damage: 10
    artifact_type: illusion_mask

  acid:
    id: 3
    name: Кислотное Болото
    damage_type: rupture
    base_damage: 12
    artifact_type: toxic_crystal

  ice_crack:
    id: 4
    name: Ледяная Трещина
    damage_type: thermal
    base_damage: 18
    artifact_type: crystal_glacier
```

---

### 1.5 Карта Зоны — ZoneMap

**Файл:** `world/zone_map.py`

Главный класс карты. Хранит все слои как NumPy-массивы.

```python
class ZoneMap:
    """Карта Зоны 8000x8000 на слоевых NumPy-массивах.

    Слои:
        terrain:       uint8  [8000x8000] — тип местности
        elevation:     float16[8000x8000] — высота (-5..+20)
        passability:   uint8  [8000x8000] — битовые флаги проходимости (8 направлений)
        anomaly_type:  uint8  [8000x8000] — тип аномалии (0 = нет)
        anomaly_power: uint8  [8000x8000] — сила аномалии (0 = нет)
        location_id:   uint16 [8000x8000] — ID локации
    """

    def __init__(self, width: int = 8000, height: int = 8000): ...

    # --- Доступ к узлам ---
    def get_terrain(self, x: int, y: int) -> TerrainType: ...
    def set_terrain(self, x: int, y: int, terrain: TerrainType) -> None: ...
    def get_elevation(self, x: int, y: int) -> float: ...
    def set_elevation(self, x: int, y: int, value: float) -> None: ...
    def is_passable(self, x: int, y: int) -> bool: ...
    def is_in_bounds(self, x: int, y: int) -> bool: ...

    # --- Массовые операции ---
    def fill_terrain_polygon(self, vertices: list[tuple[int,int]], terrain: TerrainType) -> None:
        """Заполняет все узлы внутри полигона указанным типом местности.
        Использует matplotlib.path или skimage для растеризации полигона."""

    def fill_elevation_polygon(self, vertices: list[tuple[int,int]], elevation: float) -> None: ...

    # --- Проходимость ---
    def recompute_passability(self) -> None:
        """Пересчитывает слой passability на основе terrain и elevation.
        Учитывает: тип местности, разницу высот с соседями, аномалии."""

    def get_movement_cost(self, x1: int, y1: int, x2: int, y2: int) -> float:
        """Стоимость перемещения между соседними узлами.
        Учитывает: тип местности (speed_modifier), разницу высот, диагональ."""

    def get_neighbors(self, x: int, y: int) -> list[tuple[int, int, float]]:
        """Возвращает список проходимых соседей с cost: [(x, y, cost), ...]"""

    # --- Аномалии ---
    def apply_anomaly_to_layer(self, cx: int, cy: int, radius: float,
                                atype: AnomalyType, power: int) -> None:
        """Применяет эффект аномалии к слоям anomaly_type и anomaly_power.
        Использует евклидово расстояние: (x-cx)^2 + (y-cy)^2 <= R^2"""

    def clear_anomaly_from_layer(self, cx: int, cy: int, radius: float) -> None: ...

    # --- Локации ---
    def assign_location_to_polygon(self, vertices: list[tuple[int,int]], location_id: int) -> None: ...
    def get_location_id(self, x: int, y: int) -> int: ...
```

**Ключевые решения:**
- Координаты (x, y) соответствуют индексам массива `[y, x]` (row-major NumPy)
- Границы карты (x=0, x=7999, y=0, y=7999) всегда непроходимы (FR-1.1.9)
- Passability — битовая маска 8 направлений (N, NE, E, SE, S, SW, W, NW)

---

### 1.6 Типы местности

**Файл:** `world/terrain.py`

```python
@dataclass(frozen=True)
class TerrainProperties:
    """Свойства типа местности, загружаемые из YAML."""
    id: int
    name: str
    speed_modifier: float
    passable: bool
    visibility_modifier: float
    cover_bonus: float

class TerrainRegistry:
    """Реестр типов местности. Загружается из terrain_types.yaml."""

    def __init__(self, config_path: str): ...
    def get(self, terrain_type: TerrainType) -> TerrainProperties: ...
    def get_speed_modifier(self, terrain_type: TerrainType) -> float: ...
    def is_passable(self, terrain_type: TerrainType) -> bool: ...
```

---

### 1.7 Локации

**Файл:** `world/location.py`

```python
@dataclass
class Location:
    """Локация — область карты, заданная полигоном."""
    id: int
    name: str
    danger_level: int  # 1-5
    polygon: list[tuple[int, int]]  # Вершины замкнутого полигона
    _path: matplotlib.path.Path | None = None  # Кэш для point-in-polygon

    def contains_point(self, x: int, y: int) -> bool:
        """Проверяет, находится ли точка внутри полигона локации."""

    def get_bounding_box(self) -> tuple[int, int, int, int]:
        """Возвращает (min_x, min_y, max_x, max_y) для оптимизации."""

class LocationManager:
    """Управляет всеми локациями на карте."""

    def __init__(self): ...
    def add_location(self, location: Location) -> None: ...
    def remove_location(self, location_id: int) -> None: ...
    def get_location_at(self, x: int, y: int) -> Location | None: ...
    def get_all_locations(self) -> list[Location]: ...
    def rasterize_to_map(self, zone_map: ZoneMap) -> None:
        """Растеризует все полигоны локаций в слой location_id карты."""
```

---

### 1.8 Точки интереса

**Файл:** `world/poi.py`

```python
@dataclass
class PointOfInterest:
    """Точка интереса (подлокация) внутри локации."""
    id: int
    name: str
    poi_type: POIType
    parent_location_id: int
    polygon: list[tuple[int, int]]
    loot_table: list[dict] | None = None  # Для интересных объектов

    @property
    def danger_level(self) -> int:
        """Наследует уровень опасности родительской локации."""

    def contains_point(self, x: int, y: int) -> bool: ...

class POIManager:
    def __init__(self): ...
    def add_poi(self, poi: PointOfInterest) -> None: ...
    def get_pois_in_location(self, location_id: int) -> list[PointOfInterest]: ...
    def get_poi_at(self, x: int, y: int) -> PointOfInterest | None: ...
```

---

### 1.9 Сервисные точки

**Файл:** `world/service_point.py`

```python
@dataclass
class ServicePoint:
    """Сервисная точка на карте."""
    id: int
    name: str
    sp_type: ServicePointType
    x: int
    y: int
    location_id: int
    properties: dict = field(default_factory=dict)
    # properties может содержать: price_modifier, available_items, heal_rate и т.д.

class ServicePointManager:
    def __init__(self): ...
    def add_service_point(self, sp: ServicePoint) -> None: ...
    def get_by_type(self, sp_type: ServicePointType) -> list[ServicePoint]: ...
    def get_nearest(self, x: int, y: int, sp_type: ServicePointType) -> ServicePoint | None: ...
```

---

### 1.10 Аномалии

**Файл:** `world/anomaly.py`

```python
@dataclass
class AnomalyConfig:
    """Конфигурация типа аномалии, загружаемая из YAML."""
    id: int
    name: str
    damage_type: DamageType
    base_damage: float
    artifact_type: str

class AnomalyRegistry:
    """Реестр типов аномалий."""
    def __init__(self, config_path: str): ...
    def get(self, anomaly_type: AnomalyType) -> AnomalyConfig: ...

@dataclass
class Anomaly:
    """Экземпляр аномалии на карте."""
    id: int
    anomaly_type: AnomalyType
    center_x: int
    center_y: int
    radius: float
    power: float  # Множитель к base_damage
    is_dynamic: bool = False
    is_active: bool = True

    def get_damage(self, registry: AnomalyRegistry) -> tuple[DamageType, float]:
        """Возвращает (тип урона, сила урона) для этой аномалии."""

    def get_affected_mask(self, map_width: int, map_height: int) -> np.ndarray:
        """Возвращает булеву маску узлов в радиусе действия.
        Использует: (x-cx)^2 + (y-cy)^2 <= R^2"""

class AnomalyManager:
    """Управляет всеми аномалиями на карте."""

    def __init__(self, zone_map: ZoneMap, registry: AnomalyRegistry): ...
    def spawn_anomaly(self, anomaly_type: AnomalyType, cx: int, cy: int,
                      radius: float, power: float, is_dynamic: bool = False) -> Anomaly: ...
    def remove_anomaly(self, anomaly_id: int) -> None: ...
    def get_anomaly_at(self, x: int, y: int) -> Anomaly | None: ...
    def get_all_anomalies(self) -> list[Anomaly]: ...
    def sync_to_map(self) -> None:
        """Синхронизирует все аномалии с слоями карты."""
```

---

### 1.11 Pathfinding — A*

**Файл:** `world/pathfinding.py`

```python
@dataclass
class PathResult:
    """Результат поиска пути."""
    found: bool
    path: list[tuple[int, int]]  # Список узлов от старта до цели
    total_cost: float
    nodes_explored: int

class Pathfinder:
    """A* pathfinding по карте ZoneMap.

    Оптимизации:
    - Использует heapq для open set
    - Эвристика: евклидово расстояние (допустимая для диагонального движения)
    - Ограничение максимального числа исследованных узлов (для производительности)
    - Кэширование стоимости перемещения
    """

    def __init__(self, zone_map: ZoneMap, max_nodes: int = 100_000): ...

    def find_path(self, start_x: int, start_y: int,
                  goal_x: int, goal_y: int) -> PathResult:
        """Находит кратчайший путь от start до goal.

        Учитывает:
        - Проходимость узлов (passability layer)
        - Стоимость перемещения (terrain speed_modifier)
        - Разницу высот (elevation layer)
        - Диагональное движение (cost * sqrt(2))
        - Аномалии (anomaly layer — высокая стоимость или непроходимость)
        """

    def find_nearest_reachable(self, start_x: int, start_y: int,
                                target_x: int, target_y: int) -> PathResult:
        """Если цель недостижима, находит ближайший достижимый узел к цели."""

    def _heuristic(self, x1: int, y1: int, x2: int, y2: int) -> float:
        """Евклидова эвристика: sqrt((x2-x1)^2 + (y2-y1)^2)"""

    def _get_neighbors(self, x: int, y: int) -> list[tuple[int, int, float]]:
        """Делегирует в ZoneMap.get_neighbors()"""
```

**Оптимизация для больших карт:**
- Ограничение `max_nodes` предотвращает зависание на недостижимых целях
- В будущем: иерархический A* (HPA*) — разбиение карты на кластеры для дальних маршрутов

---

### 1.12 Сериализация карты

**Файл:** `serialization/map_io.py`

```python
class MapIO:
    """Сохранение и загрузка карты."""

    @staticmethod
    def save_map(zone_map: ZoneMap, locations: list[Location],
                 pois: list[PointOfInterest], anomalies: list[Anomaly],
                 service_points: list[ServicePoint],
                 filepath: str) -> None:
        """Сохраняет карту в .npz (NumPy-слои) + .yaml (метаданные).

        Формат:
        - {name}_layers.npz — все NumPy-слои
        - {name}_meta.yaml — локации, POI, аномалии, сервисные точки
        """

    @staticmethod
    def load_map(filepath: str) -> tuple[ZoneMap, list[Location],
                                          list[PointOfInterest],
                                          list[Anomaly],
                                          list[ServicePoint]]:
        """Загружает карту из файлов."""
```

---

### 1.13 Утилита растеризации полигонов

**Файл:** `world/rasterize.py`

```python
def rasterize_polygon(vertices: list[tuple[int, int]],
                      width: int, height: int) -> np.ndarray:
    """Растеризует полигон в булеву маску [height x width].

    Используется для:
    - Заполнения типов местности внутри полигона
    - Назначения location_id
    - Определения зон POI

    Реализация: scanline алгоритм или matplotlib.path.Path.contains_points()
    """

def rasterize_circle(cx: int, cy: int, radius: float,
                     width: int, height: int) -> np.ndarray:
    """Растеризует круг в булеву маску.
    Используется для зон влияния аномалий.
    Формула: (x-cx)^2 + (y-cy)^2 <= R^2
    """
```

---

### 1.14 Тесты

**Файл:** `tests/test_zone_map.py`
- Создание карты, проверка размеров слоёв
- Установка/чтение terrain, elevation
- Проверка границ (непроходимость)
- Заполнение полигона типом местности
- Пересчёт passability

**Файл:** `tests/test_pathfinding.py`
- Путь по пустой карте (только ground)
- Путь с препятствиями (deep_water)
- Путь с разницей высот
- Недостижимая цель
- Диагональное движение

**Файл:** `tests/test_locations.py`
- Создание локации с полигоном
- Point-in-polygon проверка
- Растеризация в слой карты

**Файл:** `tests/test_anomalies.py`
- Создание аномалии
- Маска радиуса (евклидово расстояние)
- Синхронизация с слоями карты
- Удаление аномалии

**Файл:** `tests/test_event_bus.py`
- Подписка и публикация событий
- Несколько подписчиков на один тип
- Отписка

---

## Порядок реализации задач Фазы 1

```mermaid
graph TD
    T1[1.1 Инициализация проекта] --> T2[1.2 Перечисления и типы]
    T2 --> T3[1.3 Шина событий]
    T2 --> T4[1.4 Конфигурация YAML]
    T4 --> T5[1.6 TerrainRegistry]
    T4 --> T6[1.10 AnomalyRegistry]
    T5 --> T7[1.5 ZoneMap - слои]
    T7 --> T8[1.13 Растеризация полигонов]
    T8 --> T9[1.7 Локации + LocationManager]
    T8 --> T10[1.8 POI + POIManager]
    T8 --> T11[1.10 Anomaly + AnomalyManager]
    T7 --> T12[1.11 Pathfinding A*]
    T9 --> T13[1.9 Сервисные точки]
    T11 --> T14[1.12 Сериализация]
    T9 --> T14
    T10 --> T14
    T13 --> T14
    T3 --> T15[1.14 Тесты]
    T12 --> T15
    T14 --> T15
```

## Критерии завершения Фазы 1

- [ ] Все файлы структуры проекта созданы
- [ ] pyproject.toml с зависимостями, проект устанавливается через pip
- [ ] ZoneMap создаёт 6 слоёв NumPy-массивов корректных размеров
- [ ] Типы местности загружаются из YAML
- [ ] Полигоны растеризуются в слои карты
- [ ] Локации и POI создаются и привязываются к карте
- [ ] Аномалии создаются с круговыми зонами влияния
- [ ] A* pathfinding находит путь с учётом terrain, elevation, anomalies
- [ ] Карта сохраняется и загружается из файлов
- [ ] Event Bus работает (pub/sub)
- [ ] Все unit-тесты проходят
