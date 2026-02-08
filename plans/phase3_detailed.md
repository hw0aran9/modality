# Фаза 3: Симуляция и AI — Детальный план

## Обзор

Фаза 3 превращает проект из визуализатора в полноценный симулятор. Персонажи получают автономное поведение: они ставят цели, декомпозируют их на задачи, принимают решения на основе приоритетов и выполняют действия. Добавляется тиковая модель вычислений, система логирования и отображение логов в UI.

**Ключевые компоненты Фазы 3 (из architecture.md):**
- Тиковая модель (TickManager)
- Обновление состояний персонажей на тике
- DAG-система целей и задач
- Фоновые задачи (еда, сон, выживание)
- Система приоритетов
- Алгоритм целеполагания
- Поле зрения персонажа
- Шаблоны целей для сталкеров и мутантов
- Логирование событий симуляции
- Просмотр логов в UI

---

## Архитектура Фазы 3

```mermaid
graph TB
    subgraph SimulationCore [Simulation Core]
        TickMgr[TickManager]
        TimeMgr[TimeManager - существует]
        PhaseMgr[PhaseManager - существует]
    end

    subgraph AIPackage [ai/]
        GoalNode[GoalNode - узел DAG]
        GoalTree[GoalTree - дерево целей]
        Priority[PriorityCalculator]
        Decision[DecisionEngine]
        BGTasks[BackgroundTasks]
        Templates[GoalTemplates]
        FOV[FieldOfView]
    end

    subgraph LoggingPackage [logging_/]
        LogEntry[LogEntry - запись лога]
        SimLogger[SimLogger - логгер]
        LogFilter[LogFilter - фильтрация]
    end

    subgraph UIExtensions [ui/ расширения]
        LogViewer[LogViewer - просмотр логов]
        InspectorExt[Inspector - расширение целями]
    end

    TickMgr --> TimeMgr
    TickMgr --> CharMgr[CharacterManager - существует]
    TickMgr --> Decision
    TickMgr --> SimLogger

    Decision --> GoalTree
    Decision --> Priority
    Decision --> BGTasks
    Decision --> FOV

    GoalTree --> GoalNode
    Templates --> GoalNode

    SimLogger --> LogEntry
    LogViewer --> SimLogger
    LogViewer --> LogFilter

    CharMgr --> GoalTree
```

---

## Порядок обработки тика (FR-0.2.2)

```mermaid
sequenceDiagram
    participant TM as TickManager
    participant Time as TimeManager
    participant Chars as CharacterManager
    participant AI as DecisionEngine
    participant FOV as FieldOfView
    participant Log as SimLogger
    participant EB as EventBus

    loop Каждый тик
        TM->>Time: advance - tick_delta
        TM->>Chars: update_states - голод, HP, стамина, радиация
        TM->>FOV: update_vision - пересчёт видимых объектов
        TM->>AI: evaluate_goals - пересчёт приоритетов
        TM->>AI: select_actions - выбор действий
        TM->>Chars: execute_actions - движение, взаимодействия
        TM->>Log: flush_tick - запись событий тика
        TM->>EB: process_pending - синхронизация с UI
    end
```

---

## Задачи

### Задача 3.1: Расширение core/ — новые перечисления и события

**Файлы:** [`core/enums.py`](../core/enums.py), [`core/events.py`](../core/events.py)

**Новые перечисления в `core/enums.py`:**

```python
class GoalStatus(Enum):
    PENDING = auto()       # Ожидает выполнения
    IN_PROGRESS = auto()   # В процессе
    COMPLETED = auto()     # Завершена
    FAILED = auto()        # Провалена

class LogicOperator(Enum):
    ALL = auto()   # Выполнить все подзадачи
    ANY = auto()   # Выполнить любую одну

class GoalType(Enum):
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
    IDLE = auto()
    WALK = auto()
    RUN = auto()
    ATTACK = auto()
    SEARCH = auto()
    REST = auto()
    TRADE = auto()
    HIDE = auto()

class LogEventType(Enum):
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
```

**Новые события в `core/events.py`:**

```python
@dataclass(frozen=True)
class GoalStartedEvent(Event):
    character_id: int
    goal_id: int
    goal_type: str

@dataclass(frozen=True)
class GoalCompletedEvent(Event):
    character_id: int
    goal_id: int
    goal_type: str

@dataclass(frozen=True)
class GoalFailedEvent(Event):
    character_id: int
    goal_id: int
    goal_type: str
    reason: str = ""

@dataclass(frozen=True)
class VisionEvent(Event):
    observer_id: int
    spotted_id: int
    distance: float
```

---

### Задача 3.2: Тиковая модель — TickManager

**Файл:** `simulation/tick_manager.py`

TickManager управляет порядком обработки тика (FR-0.2.2). Он вызывает подсистемы в правильном порядке.

**API:**

```python
class TickManager:
    def __init__(
        self,
        time_manager: TimeManager,
        character_manager: CharacterManager,
        decision_engine: DecisionEngine,
        sim_logger: SimLogger,
        event_bus: EventBus,
    ) -> None: ...

    def tick(self, real_delta: float) -> float:
        """Выполняет один тик симуляции.
        
        Порядок:
        1. time_manager.advance(real_delta) -> game_delta
        2. character_manager.update_states(game_delta) — голод, HP, стамина
        3. decision_engine.evaluate_all(game_delta) — пересчёт приоритетов
        4. decision_engine.execute_all(game_delta) — выполнение действий
        5. sim_logger.flush_tick() — запись событий
        6. event_bus.process_pending() — синхронизация
        
        Returns:
            game_delta — продвижение игрового времени.
        """

    @property
    def tick_count(self) -> int:
        """Общее количество выполненных тиков."""
```

**Интеграция с Application:**
- [`ui/app.py`](../ui/app.py) `_update()` заменяет прямые вызовы `time_manager.update()` и `character_manager.update()` на единый `tick_manager.tick(dt)`

---

### Задача 3.3: DAG-система целей — GoalNode и GoalTree

**Файлы:** `ai/__init__.py`, `ai/goal.py`, `ai/goal_tree.py`

#### GoalNode (FR-6.1.4 — FR-6.1.7)

```python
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
    children: list[GoalNode]      # Подзадачи
    dependencies: list[int]       # ID зависимостей (должны быть завершены)
    
    # Целевая позиция (для задач перемещения)
    target_x: int | None = None
    target_y: int | None = None
    
    # Проверка завершения
    completion_check: Callable[[Character, GoalNode], bool] | None = None
    
    def compute_priority(self, state_modifier: float = 0.0) -> float:
        """Вычисляет приоритет: (weight + state_modifier) * urgency_factor"""
    
    def is_completable(self) -> bool:
        """Проверяет, выполнены ли все зависимости."""
    
    def check_completion(self, character: Character) -> bool:
        """Проверяет критерии завершения."""
    
    def set_status(self, status: GoalStatus) -> None:
        """Устанавливает статус."""
```

#### GoalTree (FR-6.1.1 — FR-6.1.3)

```python
class GoalTree:
    """DAG-дерево целей персонажа."""
    
    def __init__(self, owner_id: int) -> None: ...
    
    def add_goal(self, goal: GoalNode, parent_id: int | None = None) -> None:
        """Добавляет цель в дерево."""
    
    def remove_goal(self, goal_id: int) -> None:
        """Удаляет цель и все подзадачи."""
    
    def get_root_goals(self) -> list[GoalNode]:
        """Возвращает корневые цели."""
    
    def get_active_goal(self) -> GoalNode | None:
        """Возвращает текущую активную цель (IN_PROGRESS с наивысшим приоритетом)."""
    
    def get_current_leaf(self) -> GoalNode | None:
        """Возвращает текущую элементарную задачу (лист дерева)."""
    
    def update_priorities(self, character: Character) -> None:
        """Пересчитывает приоритеты всех целей на основе состояния персонажа."""
    
    def tick(self, character: Character) -> GoalNode | None:
        """Обновляет дерево: проверяет завершение, выбирает следующую задачу.
        
        Returns:
            Текущая элементарная задача для выполнения.
        """
    
    def get_all_goals(self) -> list[GoalNode]:
        """Все цели в дереве (для инспектора)."""
    
    _next_goal_id: int  # Генератор ID целей
```

---

### Задача 3.4: Система приоритетов

**Файл:** `ai/priority.py`

```python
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
        """
    
    @staticmethod
    def compute_urgency(character: Character, goal: GoalNode) -> float:
        """Вычисляет фактор срочности.
        
        Учитывает:
        - Время с момента создания цели
        - Критичность состояния персонажа
        - Расстояние до цели
        """
    
    @staticmethod
    def should_interrupt(character: Character, current_goal: GoalNode) -> GoalType | None:
        """Проверяет, нужно ли прервать текущую цель (FR-6.6.5).
        
        Возвращает тип цели-прерывания или None.
        Прерывания:
        - HP < 20% → SURVIVE / FLEE
        - Голод = 0 → FIND_FOOD
        - Бодрость = 0 → SLEEP
        """
```

---

### Задача 3.5: Фоновые задачи

**Файл:** `ai/background_tasks.py`

```python
class BackgroundTaskFactory:
    """Создаёт фоновые задачи для персонажей (FR-6.2)."""
    
    @staticmethod
    def create_survival_goals(character: Character, goal_tree: GoalTree) -> None:
        """Добавляет фоновые задачи выживания в дерево целей.
        
        Создаёт:
        - SURVIVE (корневая) → FIND_FOOD → EAT
        - SURVIVE → FIND_SHELTER → SLEEP
        - SURVIVE → FLEE (при опасности)
        """
    
    @staticmethod
    def create_find_food_goal(target_x: int, target_y: int) -> GoalNode:
        """Создаёт цель 'Найти еду'."""
    
    @staticmethod
    def create_rest_goal(shelter_x: int, shelter_y: int) -> GoalNode:
        """Создаёт цель 'Отдохнуть'."""
    
    @staticmethod
    def create_flee_goal(away_from_x: int, away_from_y: int) -> GoalNode:
        """Создаёт цель 'Бежать'."""
```

---

### Задача 3.6: Шаблоны целей для сталкеров и мутантов

**Файл:** `ai/goal_templates.py`

```python
class StalkerGoalTemplates:
    """Шаблоны целей для сталкеров (FR-6.4)."""
    
    @staticmethod
    def create_explore_goal(poi_x: int, poi_y: int, poi_name: str) -> GoalNode:
        """Цель: исследовать точку интереса."""
    
    @staticmethod
    def create_hunt_mutant_goal(target_area_x: int, target_area_y: int) -> GoalNode:
        """Цель: охота на мутантов в области."""
    
    @staticmethod
    def create_trade_goal(trader_x: int, trader_y: int) -> GoalNode:
        """Цель: торговля у торговца."""
    
    @staticmethod
    def create_patrol_goal(waypoints: list[tuple[int, int]]) -> GoalNode:
        """Цель: патрулирование по маршруту."""
    
    @staticmethod
    def create_rest_at_base_goal(base_x: int, base_y: int) -> GoalNode:
        """Цель: отдых на базе."""
    
    @staticmethod
    def generate_random_goal(character: Stalker, zone_map: ZoneMap) -> GoalNode:
        """Генерирует случайную цель на основе ранга и состояния сталкера."""


class MutantGoalTemplates:
    """Шаблоны целей для мутантов (FR-6.3)."""
    
    @staticmethod
    def create_hunt_prey_goal(prey_x: int, prey_y: int) -> GoalNode:
        """Цель: охота на добычу."""
    
    @staticmethod
    def create_defend_territory_goal(lair_x: int, lair_y: int, radius: float) -> GoalNode:
        """Цель: защита территории."""
    
    @staticmethod
    def create_wander_goal(center_x: int, center_y: int, radius: float) -> GoalNode:
        """Цель: бродить в области."""
    
    @staticmethod
    def create_flee_goal(threat_x: int, threat_y: int) -> GoalNode:
        """Цель: бежать от угрозы."""
    
    @staticmethod
    def generate_random_goal(character: Mutant, zone_map: ZoneMap) -> GoalNode:
        """Генерирует случайную цель на основе вида и состояния мутанта."""
```

---

### Задача 3.7: Алгоритм целеполагания — DecisionEngine

**Файл:** `ai/decision_engine.py`

```python
class DecisionEngine:
    """Движок принятия решений (FR-6.6)."""
    
    def __init__(
        self,
        character_manager: CharacterManager,
        zone_map: ZoneMap,
        pathfinder: Pathfinder,
        event_bus: EventBus,
    ) -> None: ...
    
    # Хранилище деревьев целей
    _goal_trees: dict[int, GoalTree]  # char_id -> GoalTree
    
    def register_character(self, character: Character) -> None:
        """Регистрирует персонажа и создаёт начальное дерево целей.
        
        - Для сталкеров: фоновые задачи + случайная цель
        - Для мутантов: фоновые задачи + wander/hunt
        """
    
    def unregister_character(self, char_id: int) -> None:
        """Удаляет дерево целей персонажа."""
    
    def evaluate_all(self, game_delta: float) -> None:
        """Пересчитывает приоритеты и выбирает задачи для всех персонажей.
        
        Для каждого живого персонажа:
        1. Проверить прерывания (PriorityCalculator.should_interrupt)
        2. Обновить приоритеты (GoalTree.update_priorities)
        3. Обновить дерево (GoalTree.tick) — проверка завершения, выбор задачи
        4. Если нет активной цели — сгенерировать новую
        """
    
    def execute_all(self, game_delta: float) -> None:
        """Выполняет текущие действия для всех персонажей.
        
        Для каждого персонажа с активной задачей:
        - MOVE_TO / EXPLORE / PATROL: прокладка маршрута и движение
        - HUNT_MUTANT / HUNT_PREY: поиск цели в поле зрения, движение к ней
        - FIND_FOOD: поиск ближайшей сервисной точки с едой
        - REST_AT_BASE / SLEEP: движение к укрытию, переход в RESTING
        - FLEE: движение от угрозы
        - WANDER: случайное перемещение в радиусе
        """
    
    def get_goal_tree(self, char_id: int) -> GoalTree | None:
        """Возвращает дерево целей персонажа (для инспектора)."""
    
    def _execute_move_to(self, character: Character, goal: GoalNode, game_delta: float) -> None:
        """Выполняет задачу перемещения."""
    
    def _execute_wander(self, character: Character, goal: GoalNode, game_delta: float) -> None:
        """Выполняет случайное блуждание."""
    
    def _execute_hunt(self, character: Character, goal: GoalNode, game_delta: float) -> None:
        """Выполняет охоту."""
    
    def _execute_flee(self, character: Character, goal: GoalNode, game_delta: float) -> None:
        """Выполняет бегство."""
    
    def _execute_rest(self, character: Character, goal: GoalNode, game_delta: float) -> None:
        """Выполняет отдых."""
```

---

### Задача 3.8: Поле зрения

**Файл:** `ai/field_of_view.py`

```python
class FieldOfView:
    """Поле зрения персонажа (FR-8.1 — FR-8.7)."""
    
    def __init__(self, zone_map: ZoneMap, character_manager: CharacterManager) -> None: ...
    
    def get_view_range(self, character: Character) -> float:
        """Вычисляет дальность обзора персонажа.
        
        Базовая дальность:
        - Сталкер: stalker.view_range (из stats.compute_view_range)
        - Мутант: из mutant_species.yaml
        
        Модификаторы:
        - Тип местности (FR-8.6): лес/кустарники уменьшают на 50%
        - Высота (FR-8.7, FR-2.5.1): +10% за каждые 10м высоты
        - День/ночь: ночью -30% для сталкеров, +20% для мутантов
        """
    
    def get_visible_characters(
        self, observer: Character, is_day: bool
    ) -> list[tuple[Character, float]]:
        """Возвращает список видимых персонажей с расстояниями.
        
        Args:
            observer: Наблюдатель.
            is_day: Сейчас день.
        
        Returns:
            Список (персонаж, расстояние), отсортированный по расстоянию.
        """
    
    def can_see(self, observer: Character, target: Character, is_day: bool) -> bool:
        """Проверяет, видит ли observer цель target."""
    
    def _get_terrain_modifier(self, x: int, y: int) -> float:
        """Модификатор видимости от типа местности."""
    
    def _get_elevation_bonus(self, x: int, y: int) -> float:
        """Бонус обзора от высоты."""
```

---

### Задача 3.9: Система логирования

**Файлы:** `logging_/__init__.py`, `logging_/log_entry.py`, `logging_/sim_logger.py`, `logging_/log_filter.py`

#### LogEntry (FR-0.5.2)

```python
@dataclass(frozen=True)
class LogEntry:
    """Запись лога симуляции."""
    game_time: float          # Игровое время (секунды)
    real_time: float          # Реальное время (timestamp)
    character_id: int | None  # ID персонажа (None для глобальных)
    character_name: str       # Имя персонажа
    event_type: LogEventType  # Тип события
    message: str              # Описание
    details: dict | None = None  # Дополнительные данные
```

#### SimLogger (FR-0.5.1, FR-0.5.3)

```python
class SimLogger:
    """Логгер событий симуляции."""
    
    def __init__(self, event_bus: EventBus, max_entries: int = 10000) -> None:
        """Инициализирует логгер и подписывается на события EventBus."""
    
    def log(self, entry: LogEntry) -> None:
        """Добавляет запись в лог."""
    
    def log_event(
        self, game_time: float, character_id: int | None,
        character_name: str, event_type: LogEventType, message: str,
        details: dict | None = None
    ) -> None:
        """Удобный метод для создания и добавления записи."""
    
    def get_entries(
        self, limit: int = 100, offset: int = 0
    ) -> list[LogEntry]:
        """Возвращает записи лога (новые первыми)."""
    
    def get_filtered(self, log_filter: LogFilter) -> list[LogEntry]:
        """Возвращает отфильтрованные записи."""
    
    def flush_tick(self) -> None:
        """Вызывается в конце тика — финализация записей."""
    
    def clear(self) -> None:
        """Очищает лог."""
    
    @property
    def entry_count(self) -> int:
        """Количество записей в логе."""
    
    # Обработчики событий EventBus
    def _on_character_moved(self, event: CharacterMovedEvent) -> None: ...
    def _on_character_died(self, event: CharacterDiedEvent) -> None: ...
    def _on_goal_started(self, event: GoalStartedEvent) -> None: ...
    def _on_goal_completed(self, event: GoalCompletedEvent) -> None: ...
    def _on_goal_failed(self, event: GoalFailedEvent) -> None: ...
```

#### LogFilter (FR-0.5.5)

```python
@dataclass
class LogFilter:
    """Фильтр для записей лога."""
    event_types: set[LogEventType] | None = None  # Фильтр по типу
    character_id: int | None = None               # Фильтр по персонажу
    time_from: float | None = None                # Фильтр по времени (от)
    time_to: float | None = None                  # Фильтр по времени (до)
    search_text: str | None = None                # Поиск по тексту
    
    def matches(self, entry: LogEntry) -> bool:
        """Проверяет, соответствует ли запись фильтру."""
```

---

### Задача 3.10: Интеграция GoalTree в Character

**Файлы:** [`characters/character.py`](../characters/character.py), [`characters/manager.py`](../characters/manager.py)

**Изменения в Character:**
- Добавить атрибут `goal_tree: GoalTree | None = None`
- Добавить метод `get_current_goal_info() -> dict | None` — для инспектора

**Изменения в CharacterManager:**
- При создании персонажа — вызывать `decision_engine.register_character()`
- При удалении — вызывать `decision_engine.unregister_character()`
- Добавить ссылку на `decision_engine` (опциональную)

---

### Задача 3.11: Расширение config/settings.py

**Файл:** [`config/settings.py`](../config/settings.py)

```python
# AI
GOAL_TREE_MAX_DEPTH: int = 10
GOAL_REEVALUATION_INTERVAL: float = 30.0  # Игровых секунд между пересчётами приоритетов
WANDER_RADIUS: int = 500                  # Радиус блуждания мутантов
HUNT_SEARCH_RADIUS: float = 200.0         # Радиус поиска добычи
FLEE_DISTANCE: float = 300.0              # Дистанция бегства

# FOV
FOV_BASE_STALKER: float = 150.0           # Базовый обзор сталкера (тайлов)
FOV_BASE_MUTANT: float = 100.0            # Базовый обзор мутанта
FOV_FOREST_MODIFIER: float = 0.5          # Модификатор леса
FOV_NIGHT_STALKER_MODIFIER: float = 0.7   # Ночной модификатор сталкера
FOV_NIGHT_MUTANT_MODIFIER: float = 1.2    # Ночной модификатор мутанта

# Logging
LOG_MAX_ENTRIES: int = 10000
LOG_MOVEMENT_THROTTLE: float = 10.0       # Минимальный интервал логирования движения (сек)

# Tick
TICK_RATE: int = 10                       # Тиков в секунду реального времени
```

---

### Задача 3.12: Просмотр логов в UI

**Файл:** `ui/log_viewer.py`

```python
class LogViewer:
    """Панель просмотра логов в UI."""
    
    def __init__(self, sim_logger: SimLogger) -> None: ...
    
    # Атрибуты
    visible: bool = False
    _scroll_offset: int = 0
    _filter: LogFilter
    _font: pygame.font.Font
    
    def toggle(self) -> None:
        """Переключить видимость."""
    
    def render(self, surface: pygame.Surface) -> None:
        """Рендеринг панели логов.
        
        Расположение: нижняя часть экрана, высота ~200px.
        Полупрозрачный фон.
        Записи лога с цветовой кодировкой по типу:
        - DEATH: красный
        - COMBAT: оранжевый
        - GOAL_COMPLETED: зелёный
        - MOVEMENT: серый
        - TRADE: жёлтый
        - Остальные: белый
        """
    
    def scroll_up(self) -> None: ...
    def scroll_down(self) -> None: ...
    
    def set_character_filter(self, char_id: int | None) -> None:
        """Фильтр по персонажу."""
    
    def set_type_filter(self, event_types: set[LogEventType] | None) -> None:
        """Фильтр по типу события."""
```

---

### Задача 3.13: Расширение инспектора — отображение целей

**Файл:** [`ui/inspector.py`](../ui/inspector.py)

**Изменения:**
- Добавить секцию "Текущая цель" в панель инспектора
- Отображать: название цели, тип, статус, приоритет
- Отображать дерево целей (упрощённо — список с отступами)
- Добавить ссылку на `decision_engine` для получения `GoalTree`

---

### Задача 3.14: Интеграция в Application

**Файл:** [`ui/app.py`](../ui/app.py)

**Изменения:**
- Создать `Pathfinder` в `__init__`
- Создать `DecisionEngine` в `__init__`
- Создать `SimLogger` в `__init__`
- Создать `TickManager` в `__init__`
- Создать `LogViewer` в `__init__`
- Заменить прямые вызовы `time_manager.update()` / `character_manager.update()` на `tick_manager.tick(dt)`
- Добавить клавишу `L` для переключения LogViewer
- Передать `decision_engine` в `inspector`
- Добавить рендеринг `log_viewer` в `_render()`

---

### Задача 3.15: Обновление pyproject.toml

**Файл:** [`pyproject.toml`](../pyproject.toml)

- Добавить `"ai*"` и `"logging_*"` в packages.find include

---

### Задача 3.16: Тесты

**Файлы:**
- `tests/test_goal_tree.py` — тесты GoalNode и GoalTree
- `tests/test_priority.py` — тесты PriorityCalculator
- `tests/test_decision_engine.py` — тесты DecisionEngine
- `tests/test_field_of_view.py` — тесты FieldOfView
- `tests/test_sim_logger.py` — тесты SimLogger и LogFilter
- `tests/test_tick_manager.py` — тесты TickManager

**Минимальное покрытие:**
- GoalNode: создание, приоритет, статусы, завершение
- GoalTree: добавление/удаление целей, tick, выбор активной
- PriorityCalculator: модификаторы для разных состояний
- DecisionEngine: регистрация, evaluate, execute
- FieldOfView: дальность обзора, модификаторы, видимость
- SimLogger: логирование, фильтрация, лимит записей
- TickManager: порядок вызовов, tick_count

---

### Задача 3.17: Демонстрация

**Файл:** `examples/demo_phase3.py`

Демонстрационный скрипт:
1. Создаёт карту с разнообразным террейном
2. Создаёт 15-20 сталкеров разных группировок
3. Создаёт 20-30 мутантов разных видов
4. Каждому персонажу назначаются начальные цели
5. Запускает симуляцию — персонажи автономно действуют
6. Логи отображаются в UI

**Управление (дополнительно к Фазе 2):**
- `L` — переключить панель логов
- Инспектор показывает текущую цель персонажа

---

## Порядок реализации (подзадачи для Orchestrator)

```mermaid
graph LR
    S1[3.1 Enums + Events] --> S3[3.3 GoalNode + GoalTree]
    S1 --> S9[3.9 Логирование]
    S3 --> S4[3.4 Приоритеты]
    S3 --> S5[3.5 Фоновые задачи]
    S3 --> S6[3.6 Шаблоны целей]
    S4 --> S7[3.7 DecisionEngine]
    S5 --> S7
    S6 --> S7
    S8[3.8 Поле зрения] --> S7
    S7 --> S2[3.2 TickManager]
    S9 --> S2
    S2 --> S10[3.10 Интеграция в Character]
    S10 --> S14[3.14 Интеграция в App]
    S11[3.11 Settings] --> S7
    S12[3.12 LogViewer] --> S14
    S13[3.13 Inspector расширение] --> S14
    S14 --> S16[3.16 Тесты]
    S16 --> S17[3.17 Демонстрация]
    S15[3.15 pyproject.toml] --> S16
```

**Рекомендуемая группировка в подзадачи:**

| # | Подзадача | Задачи | Зависимости |
|---|-----------|--------|-------------|
| 1 | Core расширения + Settings | 3.1, 3.11, 3.15 | — |
| 2 | DAG-система целей | 3.3, 3.4, 3.5 | Подзадача 1 |
| 3 | Шаблоны целей + Поле зрения | 3.6, 3.8 | Подзадача 2 |
| 4 | DecisionEngine | 3.7 | Подзадачи 2, 3 |
| 5 | Логирование | 3.9 | Подзадача 1 |
| 6 | TickManager + интеграция в Character | 3.2, 3.10 | Подзадачи 4, 5 |
| 7 | UI расширения | 3.12, 3.13 | Подзадачи 5, 6 |
| 8 | Интеграция в Application | 3.14 | Подзадачи 6, 7 |
| 9 | Тесты | 3.16 | Подзадача 8 |
| 10 | Демонстрация + PHASE3_SUMMARY | 3.17 | Подзадача 9 |

---

## Критерии завершения Фазы 3

- [ ] Персонажи автономно ставят цели и выполняют задачи
- [ ] Фоновые задачи (еда, сон) прерывают долгосрочные цели при критическом состоянии
- [ ] Сталкеры: исследуют, патрулируют, охотятся, отдыхают
- [ ] Мутанты: бродят, охотятся, защищают территорию, бегут
- [ ] Поле зрения работает с модификаторами (местность, высота, день/ночь)
- [ ] Тиковая модель обрабатывает все подсистемы в правильном порядке
- [ ] Логирование фиксирует все значимые действия
- [ ] Панель логов в UI с фильтрацией
- [ ] Инспектор показывает текущую цель и дерево целей
- [ ] Все новые тесты проходят
- [ ] Демонстрация показывает автономное поведение 30+ персонажей
- [ ] PHASE3_SUMMARY.md создан
