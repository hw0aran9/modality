# Архитектура проекта: Симуляция жизни в Зоне

## Принятые технические решения

| Решение | Выбор |
|---------|-------|
| UI/Рендеринг | Pygame-CE + pygame-gui |
| Хранение карты | Слоевые NumPy 2D-массивы (~512 МБ) |
| Многопоточность | Фаза 1: однопоточная + UI-thread; Фаза 2: multiprocessing + shared memory |
| Язык | Python 3.12+ |
| Pathfinding | A* на NumPy-массивах |

---

## 1. Высокоуровневая архитектура

```mermaid
graph TB
    subgraph MainProcess [Главный процесс]
        App[Application Controller]
        SimEngine[Simulation Engine]
        EventBus[Event Bus]
        Logger[Logger]
    end

    subgraph UIThread [UI Thread]
        Renderer[Map Renderer]
        GUI[GUI Panels - pygame-gui]
        SoundMgr[Sound Manager]
        MapEditor[Map Editor]
    end

    subgraph SimCore [Simulation Core]
        TickMgr[Tick Manager]
        TimeMgr[Time Manager]
        CharMgr[Character Manager]
        MapMgr[Map Manager]
        GoalEngine[Goal Engine]
        CombatSys[Combat System]
        TradeSys[Trade System]
        AnomalySys[Anomaly System]
        GlobalEvents[Global Events]
    end

    App --> SimEngine
    App --> Renderer
    SimEngine --> TickMgr
    TickMgr --> TimeMgr
    TickMgr --> CharMgr
    TickMgr --> MapMgr
    TickMgr --> GoalEngine
    TickMgr --> CombatSys
    TickMgr --> TradeSys
    TickMgr --> AnomalySys
    TickMgr --> GlobalEvents
    SimEngine --> EventBus
    EventBus --> Logger
    EventBus --> Renderer
    CharMgr --> GoalEngine
    MapMgr --> Renderer
```

### Принцип разделения

- **Simulation Core** — вся логика симуляции, не зависит от UI
- **UI Thread** — рендеринг и ввод пользователя, работает в отдельном потоке
- **Event Bus** — связующее звено: симуляция публикует события, UI подписывается на них
- **Application Controller** — управляет жизненным циклом: подготовка → симуляция → пауза

---

## 2. Структура пакетов проекта

```
modality/
├── main.py                          # Точка входа
├── pyproject.toml                   # Зависимости и метаданные
├── config/
│   ├── settings.py                  # Глобальные настройки симуляции
│   ├── terrain_types.yaml           # Конфигурация типов местности
│   ├── anomaly_types.yaml           # Конфигурация типов аномалий
│   ├── artifact_types.yaml          # Конфигурация типов артефактов
│   ├── mutant_species.yaml          # Конфигурация видов мутантов
│   ├── faction_config.yaml          # Конфигурация группировок
│   └── weapon_types.yaml            # Конфигурация оружия
├── core/
│   ├── __init__.py
│   ├── app.py                       # Application Controller
│   ├── event_bus.py                 # Шина событий (pub/sub)
│   ├── events.py                    # Определения типов событий
│   ├── enums.py                     # Перечисления (SimPhase, TerrainType и др.)
│   └── exceptions.py                # Пользовательские исключения
├── simulation/
│   ├── __init__.py
│   ├── engine.py                    # SimulationEngine — главный цикл
│   ├── tick_manager.py              # Управление тиками
│   ├── time_manager.py              # Игровое время, скорость
│   └── phase_manager.py             # Управление фазами (подготовка/активная/пауза)
├── world/
│   ├── __init__.py
│   ├── zone_map.py                  # ZoneMap — слоевые NumPy-массивы
│   ├── terrain.py                   # Типы местности и их свойства
│   ├── location.py                  # Локации (полигоны)
│   ├── poi.py                       # Точки интереса (подлокации)
│   ├── service_point.py             # Сервисные точки
│   ├── anomaly.py                   # Аномалии (статические и динамические)
│   ├── artifact.py                  # Артефакты
│   └── pathfinding.py               # A* pathfinding по NumPy-карте
├── characters/
│   ├── __init__.py
│   ├── character.py                 # Базовый класс Character
│   ├── stalker.py                   # Класс Stalker
│   ├── mutant.py                    # Класс Mutant
│   ├── stats.py                     # Характеристики и свойства (формулы)
│   ├── inventory.py                 # Инвентарь и снаряжение
│   ├── equipment.py                 # Оружие, броня, артефакты
│   ├── faction.py                   # Группировки
│   └── manager.py                   # CharacterManager — управление всеми персонажами
├── ai/
│   ├── __init__.py
│   ├── goal.py                      # Узел DAG цели/задачи
│   ├── goal_tree.py                 # DAG-дерево целей
│   ├── goal_templates.py            # Шаблоны целей для сталкеров и мутантов
│   ├── priority.py                  # Система приоритетов
│   ├── decision_engine.py           # Алгоритм целеполагания
│   ├── background_tasks.py          # Фоновые задачи (еда, сон, выживание)
│   └── field_of_view.py             # Поле зрения персонажа
├── systems/
│   ├── __init__.py
│   ├── combat.py                    # Боевая система
│   ├── trade.py                     # Торговля
│   ├── crafting.py                  # Крафт и мастерская
│   ├── group.py                     # Формирование групп и рейды
│   ├── global_events.py             # Глобальные события (выбросы, день/ночь)
│   └── interaction.py               # Дружественные взаимодействия
├── ui/
│   ├── __init__.py
│   ├── renderer.py                  # Главный рендерер (Pygame-CE)
│   ├── camera.py                    # Камера (позиция, зум, перемещение)
│   ├── map_renderer.py              # Рендеринг карты (слои, масштабы)
│   ├── character_renderer.py        # Рендеринг персонажей (иконки, кластеры)
│   ├── hud.py                       # HUD — информационные панели
│   ├── inspector.py                 # Инспектор персонажа (детальная информация)
│   ├── log_viewer.py                # Просмотр и фильтрация логов
│   ├── map_editor.py                # Редактор карты
│   ├── sound_manager.py             # Звуковой менеджер (OGG)
│   └── assets/                      # Иконки, фоны, звуки
│       ├── icons/
│       ├── backgrounds/
│       └── sounds/
├── logging_/
│   ├── __init__.py
│   ├── sim_logger.py                # Логгер симуляции
│   ├── log_entry.py                 # Структура записи лога
│   └── log_filter.py                # Фильтрация логов
├── serialization/
│   ├── __init__.py
│   ├── save_load.py                 # Сохранение/загрузка состояния
│   └── map_io.py                    # Импорт/экспорт карты
└── tests/
    ├── test_map.py
    ├── test_characters.py
    ├── test_pathfinding.py
    ├── test_goals.py
    ├── test_combat.py
    └── test_simulation.py
```

---

## 3. Модель данных

### 3.1 Карта — ZoneMap

```mermaid
classDiagram
    class ZoneMap {
        +int width = 8000
        +int height = 8000
        +ndarray terrain : uint8
        +ndarray elevation : float16
        +ndarray passability : uint8
        +ndarray anomaly_type : uint8
        +ndarray anomaly_power : uint8
        +ndarray location_id : uint16
        +list~Location~ locations
        +list~POI~ pois
        +list~ServicePoint~ service_points
        +list~Anomaly~ anomalies
        +get_node(x, y) NodeView
        +is_passable(x, y) bool
        +get_movement_cost(x1, y1, x2, y2) float
        +get_neighbors(x, y) list
        +apply_anomaly(anomaly) void
        +remove_anomaly(anomaly_id) void
    }

    class Location {
        +int id
        +str name
        +int danger_level : 1-5
        +list~tuple~ polygon_vertices
        +contains_point(x, y) bool
    }

    class POI {
        +int id
        +str name
        +POIType type
        +int parent_location_id
        +list~tuple~ polygon_vertices
        +list~Item~ loot_table
    }

    class ServicePoint {
        +int id
        +ServicePointType type
        +int x
        +int y
        +int location_id
        +dict services
    }

    class Anomaly {
        +int id
        +AnomalyType type
        +int center_x
        +int center_y
        +float radius
        +float power
        +bool is_dynamic
        +DamageType damage_type
        +update_tick() void
        +apply_to_map(zone_map) void
    }

    ZoneMap --> Location
    ZoneMap --> POI
    ZoneMap --> ServicePoint
    ZoneMap --> Anomaly
    POI --> Location
```

### 3.2 Иерархия персонажей

```mermaid
classDiagram
    class Character {
        +int id
        +str name
        +int x
        +int y
        +int strength
        +int endurance
        +int agility
        +float current_hp
        +float max_hp
        +float hunger
        +float max_hunger
        +float stamina
        +float max_stamina
        +float mass_grams
        +float radiation_msv
        +dict~DamageType-float~ resistances
        +float movement_speed
        +GoalTree goal_tree
        +compute_properties() void
        +update_tick(delta) void
        +take_damage(amount, type) void
        +move_towards(target_x, target_y) void
    }

    class Stalker {
        +float karma : -100..100
        +int intellect
        +int psi_endurance
        +int luck
        +int perception
        +float psi_health
        +float morale : -100..100
        +float armor
        +float intoxication
        +float accuracy
        +float fire_range
        +float view_range
        +float reputation
        +int rank_points
        +str rank_title
        +int faction_id
        +Inventory inventory
        +Equipment equipment
    }

    class Mutant {
        +int aggression : 1..100
        +MutantGenus genus
        +MutantSpecies species
        +int organization_level
        +int survival_instinct
        +list~SpecialAbility~ abilities
        +float food_need
        +int lair_id
    }

    class Inventory {
        +list~Item~ items
        +float total_weight
        +float max_weight
        +add_item(item) bool
        +remove_item(item_id) Item
    }

    class Equipment {
        +Weapon primary_weapon
        +Weapon secondary_weapon
        +Armor body_armor
        +list~Artifact~ artifact_slots
        +get_total_resistances() dict
    }

    Character <|-- Stalker
    Character <|-- Mutant
    Stalker --> Inventory
    Stalker --> Equipment
```

### 3.3 Система целей — DAG

```mermaid
classDiagram
    class GoalTree {
        +int owner_id
        +GoalNode root
        +list~GoalNode~ all_nodes
        +GoalNode current_active
        +get_highest_priority() GoalNode
        +add_goal(goal, parent_id) void
        +remove_goal(goal_id) void
        +update_priorities(character_state) void
        +tick() void
    }

    class GoalNode {
        +int id
        +str name
        +str description
        +GoalStatus status
        +float priority
        +float weight
        +float urgency_factor
        +LogicOperator child_logic : ALL or ANY
        +list~GoalNode~ children
        +list~GoalNode~ dependencies
        +Callable completion_check
        +set_status(status) void
        +compute_priority(state_modifier) float
        +is_completable() bool
    }

    class GoalStatus {
        <<enumeration>>
        PENDING
        IN_PROGRESS
        COMPLETED
        FAILED
    }

    class LogicOperator {
        <<enumeration>>
        ALL
        ANY
    }

    GoalTree --> GoalNode
    GoalNode --> GoalNode : children
    GoalNode --> GoalNode : dependencies
    GoalNode --> GoalStatus
    GoalNode --> LogicOperator
```

---

## 4. Тиковая модель симуляции

```mermaid
sequenceDiagram
    participant TM as TickManager
    participant Time as TimeManager
    participant Map as MapManager
    participant Chars as CharacterManager
    participant AI as GoalEngine
    participant Combat as CombatSystem
    participant Events as GlobalEvents
    participant EB as EventBus
    participant UI as Renderer

    loop Каждый тик
        TM->>Time: advance_time(tick_delta)
        TM->>Events: check_global_events(time)
        Events-->>EB: publish(global_event)
        TM->>Map: update_anomalies()
        Map-->>EB: publish(map_changes)
        TM->>Chars: update_all_states(tick_delta)
        Note over Chars: hunger, stamina, hp regen, radiation decay
        TM->>AI: evaluate_all_goals()
        Note over AI: priority recalc, task selection
        TM->>Chars: execute_actions()
        Note over Chars: movement, pathfinding, interactions
        TM->>Combat: resolve_combats()
        Combat-->>EB: publish(combat_results)
        TM->>Chars: apply_results()
        EB-->>UI: sync_state_snapshot()
    end
```

### Порядок обработки тика (FR-0.2.2):

1. **Обновление времени** — продвижение игрового timestamp
2. **Глобальные события** — проверка триггеров (день/ночь, выбросы)
3. **Обновление карты** — аномалии: появление/исчезновение/перемещение
4. **Обновление состояний персонажей** — сытость, бодрость, HP, радиация, интоксикация
5. **Оценка целей** — пересчёт приоритетов, выбор текущей задачи
6. **Выполнение действий** — движение, поиск, торговля
7. **Обработка взаимодействий** — бой, торговля, социальные
8. **Применение результатов** — урон, лут, изменение состояний
9. **Публикация событий** — логирование, синхронизация с UI

---

## 5. Управление временем

```
Реальное время:  |--6с--|--6с--|--6с--|--6с--|
Игровое время:   |--1м--|--1м--|--1м--|--1м--|  (x10 ускорение)

При ускорении x20:
Реальное время:  |--3с--|--3с--|--3с--|--3с--|
Игровое время:   |--1м--|--1м--|--1м--|--1м--|

Тики внутри минуты:
Игровая минута = N тиков (настраиваемо, например 60 тиков = 1 минута)
```

- `TimeManager` хранит текущий `game_timestamp` (минуты от начала)
- Скорость симуляции: `speed_multiplier` (по умолчанию 10x)
- UI рендерит с фиксированными 60 FPS, интерполируя позиции между тиками

---

## 6. Шина событий (Event Bus)

```mermaid
graph LR
    subgraph Publishers
        Sim[Simulation Systems]
        Map[Map Manager]
        Chars[Character Manager]
        Combat[Combat System]
    end

    subgraph EventBus
        EB[Event Bus - thread-safe queue]
    end

    subgraph Subscribers
        Logger[Sim Logger]
        UI[UI Renderer]
        AI[Goal Engine]
        Sound[Sound Manager]
    end

    Sim -->|publish| EB
    Map -->|publish| EB
    Chars -->|publish| EB
    Combat -->|publish| EB
    EB -->|notify| Logger
    EB -->|notify| UI
    EB -->|notify| AI
    EB -->|notify| Sound
```

**Типы событий:**
- `CharacterMoved` — персонаж переместился
- `CharacterDamaged` — персонаж получил урон
- `CharacterDied` — персонаж погиб
- `CombatStarted` / `CombatEnded` — начало/конец боя
- `TradeCompleted` — торговля завершена
- `GoalCompleted` / `GoalFailed` — цель достигнута/провалена
- `AnomalySpawned` / `AnomalyRemoved` — аномалия появилась/исчезла
- `ArtifactFound` — артефакт найден
- `GlobalEvent` — глобальное событие (выброс, смена дня/ночи)
- `MapChanged` — изменение карты

---

## 7. Фазы разработки (обновлённые)

### Фаза 1 — Ядро и карта
- Структура проекта, pyproject.toml, конфигурация
- Перечисления и базовые типы (enums.py, events.py)
- Event Bus (pub/sub, thread-safe)
- ZoneMap: слоевые NumPy-массивы
- Типы местности, высоты, проходимость
- Локации (полигоны) и точки интереса
- Сервисные точки
- Аномалии (статические)
- A* pathfinding по NumPy-карте
- Сериализация карты (save/load)
- Unit-тесты для карты и pathfinding

### Фаза 2 — Визуализация карты + базовые персонажи
- Pygame-CE: окно, игровой цикл, камера
- Рендеринг карты: слои местности, цветовые индикаторы
- Масштабирование (зум): 3 уровня сетки (1м, 100м, 1км)
- Фоновое изображение карты (PNG)
- Иерархия Character → Stalker / Mutant
- Характеристики и вычисляемые свойства (формулы из FR)
- Рендеринг персонажей: иконки, кластеризация при отдалении
- Базовое движение персонажей по карте
- Инспектор персонажа (pygame-gui панель)
- Управление временем (пауза, ускорение)

### Фаза 3 — Симуляция и AI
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

### Фаза 4 — Взаимодействия и мир
- Боевая система (расчёт урона, сопротивления)
- Торговля (сервисные точки)
- Инвентарь и снаряжение
- Группировки и репутация
- Формирование групп и рейды
- Динамические аномалии
- Артефакты (генерация, свойства)
- Глобальные события (выбросы, день/ночь, респаун)
- Крафт и мастерская
- Звуковые эффекты

### Фаза 5 — Редактор и полировка
- Редактор карты (рисование полигонов, назначение типов)
- Фильтрация слоёв в редакторе
- Редактирование персонажей в паузе
- Добавление/удаление персонажей и объектов в паузе
- Точка выхода из Зоны (список выживших)
- Квестодатели и миссии группировок
- Полная фильтрация логов (по типу, персонажу, времени)

### Фаза 6 — Параллелизм и оптимизация
- multiprocessing + shared memory для карты
- Распределение персонажей по процессам
- Глобальный менеджер событий (межпроцессный)
- Барьерная синхронизация тиков
- Профилирование и оптимизация pathfinding
- Оптимизация рендеринга (culling, dirty rects)
- Стресс-тесты на 1000 персонажей

---

## 8. Ключевые зависимости (pyproject.toml)

```toml
[project]
name = "modality"
version = "0.1.0"
requires-python = ">=3.12"

[project.dependencies]
pygame-ce = ">=2.4"
pygame-gui = ">=0.6"
numpy = ">=1.26"
pyyaml = ">=6.0"

[project.optional-dependencies]
dev = [
    "pytest>=8.0",
    "pytest-cov>=4.0",
    "ruff>=0.3",
    "mypy>=1.8",
]
```

---

## 9. Конвенции кода

- **Типизация**: все публичные методы с type hints
- **Docstrings**: Google-style для всех классов и публичных методов
- **Конфигурация**: YAML-файлы для данных, Python-модуль `settings.py` для параметров
- **Тестирование**: pytest, минимум unit-тесты для core/world/characters/ai
- **Линтинг**: ruff (замена flake8 + isort + black)
- **Именование**: snake_case для модулей/функций, PascalCase для классов
