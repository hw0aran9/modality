# Фаза 2 — Визуализация карты + базовые персонажи: Детальный план

## Обзор

Фаза 2 создаёт визуальное представление мира и систему персонажей. На выходе — работающее Pygame-CE окно с рендерингом карты, масштабированием, базовыми персонажами (Stalker/Mutant), их движением по карте, инспектором персонажа и управлением временем.

**Зависимости от Фазы 1:** ZoneMap (слои NumPy), TerrainRegistry, LocationManager, AnomalyManager, Pathfinder, EventBus.

---

## Архитектура Фазы 2

```mermaid
graph TB
    subgraph UI [ui/ — Визуализация]
        App[app.py — Application Controller]
        Renderer[renderer.py — Главный рендерер]
        Camera[camera.py — Камера]
        MapRenderer[map_renderer.py — Рендеринг карты]
        CharRenderer[character_renderer.py — Рендеринг персонажей]
        HUD[hud.py — HUD панели]
        Inspector[inspector.py — Инспектор персонажа]
    end

    subgraph Characters [characters/ — Персонажи]
        Character[character.py — Базовый класс]
        Stalker[stalker.py — Сталкер]
        Mutant[mutant.py — Мутант]
        Stats[stats.py — Формулы характеристик]
        CharManager[manager.py — CharacterManager]
    end

    subgraph Simulation [simulation/ — Управление временем]
        TimeManager[time_manager.py — Игровое время]
        PhaseManager[phase_manager.py — Фазы симуляции]
    end

    App --> Renderer
    App --> TimeManager
    App --> PhaseManager
    App --> CharManager
    Renderer --> Camera
    Renderer --> MapRenderer
    Renderer --> CharRenderer
    Renderer --> HUD
    Renderer --> Inspector
    MapRenderer --> Camera
    CharRenderer --> Camera
    CharRenderer --> CharManager
    CharManager --> Character
    Character --> Stalker
    Character --> Mutant
    Character --> Stats
```

---

## Задачи Фазы 2

### 2.1 Расширение перечислений и событий

**Файл:** `core/enums.py` — добавить новые перечисления

```python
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
    """Звания сталкеров."""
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
```

**Файл:** `core/events.py` — добавить события персонажей

```python
@dataclass(frozen=True)
class CharacterMovedEvent(Event):
    character_id: int
    from_x: int
    from_y: int
    to_x: int
    to_y: int

@dataclass(frozen=True)
class CharacterDamagedEvent(Event):
    character_id: int
    damage: float
    damage_type: DamageType
    source_id: int | None

@dataclass(frozen=True)
class CharacterDiedEvent(Event):
    character_id: int
    cause: str

@dataclass(frozen=True)
class CharacterStateChangedEvent(Event):
    character_id: int
    old_state: CharacterState
    new_state: CharacterState

@dataclass(frozen=True)
class SimPhaseChangedEvent(Event):
    old_phase: SimPhase
    new_phase: SimPhase

@dataclass(frozen=True)
class TimeSpeedChangedEvent(Event):
    old_speed: float
    new_speed: float
```

---

### 2.2 Конфигурация видов мутантов

**Файл:** `config/mutant_species.yaml`

```yaml
mutant_species:
  blind_dog:
    species: BLIND_DOG
    genus: CANINE
    name: Слепой пёс
    base_strength: 3
    base_endurance: 4
    base_agility: 7
    base_aggression: 60
    base_organization: 40
    base_survival_instinct: 50
    base_hp: 80
    mass_grams: 25000
    view_range: 8
    resistances:
      impact: 5
      rupture: 0
      electric: 0
      thermal: 5
      psi: 0
      radiation: 10
      kinetic: 0

  pseudodog:
    species: PSEUDODOG
    genus: CANINE
    name: Псевдопёс
    base_strength: 5
    base_endurance: 6
    base_agility: 8
    base_aggression: 75
    base_organization: 60
    base_survival_instinct: 40
    base_hp: 120
    mass_grams: 35000
    view_range: 12
    resistances:
      impact: 10
      rupture: 5
      electric: 0
      thermal: 10
      psi: 20
      radiation: 15
      kinetic: 5

  flesh:
    species: FLESH
    genus: UNGULATE
    name: Плоть
    base_strength: 4
    base_endurance: 5
    base_agility: 3
    base_aggression: 30
    base_organization: 20
    base_survival_instinct: 70
    base_hp: 100
    mass_grams: 60000
    view_range: 10
    resistances:
      impact: 15
      rupture: 10
      electric: 0
      thermal: 5
      psi: 0
      radiation: 20
      kinetic: 10

  boar:
    species: BOAR
    genus: UNGULATE
    name: Кабан
    base_strength: 8
    base_endurance: 8
    base_agility: 4
    base_aggression: 50
    base_organization: 30
    base_survival_instinct: 40
    base_hp: 200
    mass_grams: 80000
    view_range: 8
    resistances:
      impact: 25
      rupture: 15
      electric: 0
      thermal: 10
      psi: 0
      radiation: 15
      kinetic: 20

  controller:
    species: CONTROLLER
    genus: PSI_CREATURE
    name: Контролёр
    base_strength: 4
    base_endurance: 5
    base_agility: 3
    base_aggression: 80
    base_organization: 90
    base_survival_instinct: 60
    base_hp: 150
    mass_grams: 70000
    view_range: 20
    resistances:
      impact: 5
      rupture: 5
      electric: 10
      thermal: 5
      psi: 80
      radiation: 30
      kinetic: 5

  burer:
    species: BURER
    genus: PSI_CREATURE
    name: Бюрер
    base_strength: 6
    base_endurance: 7
    base_agility: 3
    base_aggression: 70
    base_organization: 70
    base_survival_instinct: 50
    base_hp: 180
    mass_grams: 90000
    view_range: 15
    resistances:
      impact: 20
      rupture: 15
      electric: 10
      thermal: 10
      psi: 60
      radiation: 25
      kinetic: 30

  zombie:
    species: ZOMBIE
    genus: HUMANOID
    name: Зомби
    base_strength: 5
    base_endurance: 10
    base_agility: 1
    base_aggression: 90
    base_organization: 5
    base_survival_instinct: 0
    base_hp: 250
    mass_grams: 75000
    view_range: 6
    resistances:
      impact: 30
      rupture: 20
      electric: 0
      thermal: 0
      psi: 100
      radiation: 100
      kinetic: 15

  bloodsucker:
    species: BLOODSUCKER
    genus: HUMANOID
    name: Кровосос
    base_strength: 9
    base_endurance: 8
    base_agility: 9
    base_aggression: 85
    base_organization: 30
    base_survival_instinct: 50
    base_hp: 300
    mass_grams: 100000
    view_range: 18
    resistances:
      impact: 20
      rupture: 15
      electric: 5
      thermal: 10
      psi: 30
      radiation: 20
      kinetic: 15

  tushkano:
    species: TUSHKANO
    genus: RODENT
    name: Тушкано
    base_strength: 1
    base_endurance: 2
    base_agility: 10
    base_aggression: 40
    base_organization: 70
    base_survival_instinct: 80
    base_hp: 20
    mass_grams: 3000
    view_range: 6
    resistances:
      impact: 0
      rupture: 0
      electric: 0
      thermal: 0
      psi: 0
      radiation: 5
      kinetic: 0

  rat:
    species: RAT
    genus: RODENT
    name: Крыса
    base_strength: 1
    base_endurance: 2
    base_agility: 8
    base_aggression: 30
    base_organization: 50
    base_survival_instinct: 90
    base_hp: 15
    mass_grams: 2000
    view_range: 5
    resistances:
      impact: 0
      rupture: 0
      electric: 0
      thermal: 0
      psi: 0
      radiation: 10
      kinetic: 0
```

---

### 2.3 Система характеристик и свойств

**Файл:** `characters/stats.py`

Модуль с формулами вычисления свойств из характеристик (FR-2.2.4 — FR-2.3.19).

```python
"""Формулы вычисления свойств персонажей из характеристик."""

def compute_max_hp(endurance: int) -> float:
    """MaxHP = 100 + 10 * Выносливость (FR-2.2.5)"""
    return 100.0 + 10.0 * endurance

def compute_hp_regen_rate(endurance: int) -> float:
    """Скорость регенерации: 1 + Выносливость * 0.1 в минуту (FR-2.2.6)"""
    return 1.0 + endurance * 0.1

def compute_movement_speed(agility: int) -> float:
    """Скорость передвижения: 1 + Ловкость * 0.1 (FR-2.2.7)"""
    return 1.0 + agility * 0.1

def compute_hunger_decay_interval(endurance: int) -> float:
    """Интервал убывания сытости: 60 + Выносливость * 5 секунд (FR-2.2.9)"""
    return 60.0 + endurance * 5.0

def compute_max_hunger(endurance: int) -> float:
    """Максимальная сытость: 100 + 5 * Выносливость (FR-2.2.10)"""
    return 100.0 + 5.0 * endurance

def compute_max_stamina(endurance: int) -> float:
    """Максимальная бодрость: 100 + 10 * Выносливость (FR-2.2.12)"""
    return 100.0 + 10.0 * endurance

def compute_stamina_regen_rate(endurance: int) -> float:
    """Скорость восстановления бодрости: 1 + Выносливость * 0.1 в секунду (FR-2.2.13)"""
    return 1.0 + endurance * 0.1

def compute_max_psi_health(psi_endurance: int) -> float:
    """Максимум пси-здоровья: 100 + 10 * Пси-выносливость (FR-2.3.6)"""
    return 100.0 + 10.0 * psi_endurance

def compute_melee_damage(strength: int) -> float:
    """Урон в ближнем бою без оружия: 10 + Сила * 2 (FR-2.3.13)"""
    return 10.0 + strength * 2.0

def compute_accuracy(agility: int) -> float:
    """Точность стрельбы: 50 + Ловкость * 3 (FR-2.3.14)"""
    return 50.0 + agility * 3.0

def compute_view_range(perception: int) -> float:
    """Дальность обзора: 10 + Восприятие * 2 метров (FR-2.3.16)"""
    return 10.0 + perception * 2.0

def compute_rank_title(rank_points: int) -> str:
    """Определяет звание по очкам ранга (FR-2.3.19)"""
    if rank_points <= 200:
        return "Новичок"
    elif rank_points <= 500:
        return "Опытный"
    elif rank_points <= 1000:
        return "Ветеран"
    elif rank_points <= 1500:
        return "Мастер"
    else:
        return "Легенда Зоны"

def compute_height_view_bonus(base_range: float, height: float) -> float:
    """Бонус обзора от высоты: Dv = Db * sqrt(1 + H/10) (FR-2.5.1)"""
    import math
    return base_range * math.sqrt(1.0 + max(height, 0.0) / 10.0)

def compute_explosion_reduction(base_power: float, depth: float) -> float:
    """Снижение урона взрыва в низине: Pe = Pb * e^(-|H|/5) (FR-2.5.2)"""
    import math
    return base_power * math.exp(-abs(depth) / 5.0)
```

---

### 2.4 Базовый класс Character

**Файл:** `characters/character.py`

```python
class Character:
    """
    Базовый класс персонажа.

    Характеристики (постоянные):
        strength, endurance, agility

    Свойства (вычисляемые/текущие):
        current_hp, max_hp, hunger, max_hunger, stamina, max_stamina,
        movement_speed, mass_grams, radiation_msv, resistances

    Позиция:
        x, y — координаты на карте (узел графа)

    Состояние:
        state — текущее состояние (IDLE, MOVING, ...)
        current_path — текущий маршрут
        path_index — индекс текущего узла в маршруте
    """

    def __init__(self, char_id: int, name: str,
                 strength: int, endurance: int, agility: int,
                 x: int, y: int) -> None: ...

    def compute_properties(self) -> None:
        """Пересчитывает все вычисляемые свойства из характеристик."""

    def update(self, delta_time: float) -> None:
        """Обновляет состояние персонажа за один тик.
        - Убывание сытости
        - Регенерация HP (если не получает урон)
        - Убывание/восстановление бодрости
        - Продвижение по маршруту
        """

    def take_damage(self, amount: float, damage_type: DamageType) -> float:
        """Применяет урон с учётом сопротивлений. Возвращает фактический урон."""

    def set_path(self, path: list[tuple[int, int]]) -> None:
        """Устанавливает маршрут для движения."""

    def move_step(self, delta_time: float) -> bool:
        """Делает один шаг по маршруту. Возвращает True, если достиг конца."""

    @property
    def is_alive(self) -> bool: ...

    @property
    def is_moving(self) -> bool: ...

    def to_dict(self) -> dict:
        """Сериализация в словарь для инспектора."""
```

---

### 2.5 Класс Stalker

**Файл:** `characters/stalker.py`

```python
class Stalker(Character):
    """
    Сталкер — человек-персонаж.

    Дополнительные характеристики:
        karma, intellect, psi_endurance, luck, perception

    Дополнительные свойства:
        psi_health, morale, armor, intoxication,
        accuracy, fire_range, view_range,
        reputation, rank_points, rank_title, faction_id
    """

    def __init__(self, char_id: int, name: str,
                 strength: int, endurance: int, agility: int,
                 karma: float, intellect: int, psi_endurance: int,
                 luck: int, perception: int,
                 x: int, y: int) -> None: ...

    def compute_properties(self) -> None:
        """Пересчитывает свойства сталкера (включая пси-здоровье, точность и т.д.)."""

    def update(self, delta_time: float) -> None:
        """Обновляет состояние сталкера (+ интоксикация, мораль)."""
```

---

### 2.6 Класс Mutant

**Файл:** `characters/mutant.py`

```python
class Mutant(Character):
    """
    Мутант — нечеловеческий персонаж.

    Дополнительные характеристики:
        aggression, genus, species, organization_level, survival_instinct

    Дополнительные свойства:
        abilities, food_need, lair_id, view_range
    """

    def __init__(self, char_id: int, name: str,
                 species: MutantSpecies,
                 x: int, y: int,
                 species_config: dict | None = None) -> None: ...

    def compute_properties(self) -> None:
        """Пересчитывает свойства мутанта из конфигурации вида."""

    def update(self, delta_time: float) -> None:
        """Обновляет состояние мутанта (+ потребность в пище)."""
```

---

### 2.7 CharacterManager

**Файл:** `characters/manager.py`

```python
class CharacterManager:
    """
    Управляет всеми персонажами в симуляции.

    Ответственности:
    - Создание/удаление персонажей
    - Обновление всех персонажей на тике
    - Поиск персонажей по координатам, ID, типу
    - Генерация уникальных ID
    """

    def __init__(self, zone_map: ZoneMap, event_bus: EventBus) -> None: ...

    def create_stalker(self, name: str, x: int, y: int, **kwargs) -> Stalker: ...
    def create_mutant(self, species: MutantSpecies, x: int, y: int, **kwargs) -> Mutant: ...
    def remove_character(self, char_id: int) -> None: ...

    def get_character(self, char_id: int) -> Character | None: ...
    def get_characters_at(self, x: int, y: int) -> list[Character]: ...
    def get_characters_in_radius(self, cx: int, cy: int, radius: float) -> list[Character]: ...
    def get_all_stalkers(self) -> list[Stalker]: ...
    def get_all_mutants(self) -> list[Mutant]: ...

    def update_all(self, delta_time: float) -> None:
        """Обновляет всех персонажей за один тик."""

    def move_character_to(self, char_id: int, target_x: int, target_y: int,
                          pathfinder: Pathfinder) -> bool:
        """Прокладывает маршрут и начинает движение персонажа."""

    @property
    def character_count(self) -> int: ...
    @property
    def stalker_count(self) -> int: ...
    @property
    def mutant_count(self) -> int: ...
```

---

### 2.8 Управление временем

**Файл:** `simulation/time_manager.py`

```python
class TimeManager:
    """
    Управление игровым временем.

    - game_time — текущее игровое время (в секундах симуляции)
    - speed_multiplier — множитель скорости (по умолчанию 10x)
    - Конвертация: 1 игровая минута = 6 реальных секунд при x10
    """

    def __init__(self, speed_multiplier: float = 10.0) -> None: ...

    def advance(self, real_delta: float) -> float:
        """Продвигает игровое время. Возвращает game_delta."""

    @property
    def game_time(self) -> float: ...

    @property
    def game_time_formatted(self) -> str:
        """Возвращает время в формате 'День X, HH:MM'."""

    @property
    def is_day(self) -> bool:
        """True, если сейчас день (06:00-22:00)."""

    def set_speed(self, multiplier: float) -> None: ...
    def get_speed(self) -> float: ...
```

**Файл:** `simulation/phase_manager.py`

```python
class PhaseManager:
    """
    Управление фазами симуляции (подготовка / активная / пауза).
    """

    def __init__(self, event_bus: EventBus) -> None: ...

    @property
    def current_phase(self) -> SimPhase: ...

    def start_simulation(self) -> None:
        """Переход: PREPARATION -> ACTIVE."""

    def pause(self) -> None:
        """Переход: ACTIVE -> PAUSED."""

    def resume(self) -> None:
        """Переход: PAUSED -> ACTIVE."""

    def toggle_pause(self) -> None:
        """Переключает между ACTIVE и PAUSED."""

    @property
    def is_active(self) -> bool: ...

    @property
    def is_paused(self) -> bool: ...
```

---

### 2.9 Камера

**Файл:** `ui/camera.py`

```python
class Camera:
    """
    Камера для навигации по карте.

    Свойства:
    - position (world_x, world_y) — центр камеры в мировых координатах
    - zoom — уровень масштабирования
    - viewport_size — размер окна в пикселях

    Масштабы сетки (FR-9.1.3 — FR-9.1.5):
    - Максимальное приближение: 1x1 метр (zoom >= 8.0)
    - Среднее: 100x100 метров (zoom 0.1 — 8.0)
    - Максимальное отдаление: 1x1 км (zoom < 0.1)
    """

    ZOOM_MIN = 0.02   # Вся карта 8км на экране
    ZOOM_MAX = 32.0   # Максимальное приближение
    ZOOM_SPEED = 0.1  # Скорость зума

    def __init__(self, viewport_width: int, viewport_height: int,
                 map_width: int = 8000, map_height: int = 8000) -> None: ...

    def move(self, dx: float, dy: float) -> None:
        """Перемещает камеру (в мировых координатах)."""

    def zoom_in(self, factor: float = 1.2) -> None: ...
    def zoom_out(self, factor: float = 1.2) -> None: ...
    def set_zoom(self, zoom: float) -> None: ...

    def world_to_screen(self, world_x: float, world_y: float) -> tuple[int, int]:
        """Конвертирует мировые координаты в экранные."""

    def screen_to_world(self, screen_x: int, screen_y: int) -> tuple[float, float]:
        """Конвертирует экранные координаты в мировые."""

    def get_visible_rect(self) -> tuple[int, int, int, int]:
        """Возвращает видимую область в мировых координатах (x, y, w, h)."""

    @property
    def grid_level(self) -> str:
        """Текущий уровень сетки: '1m', '100m', '1km'."""

    def center_on(self, world_x: float, world_y: float) -> None:
        """Центрирует камеру на точке."""

    def clamp_to_map(self) -> None:
        """Ограничивает камеру границами карты."""
```

---

### 2.10 Рендеринг карты

**Файл:** `ui/map_renderer.py`

```python
class MapRenderer:
    """
    Рендеринг карты Зоны на Pygame-CE surface.

    Стратегия рендеринга по масштабу:
    - zoom >= 8.0 (1м сетка): рисуем каждый узел как цветной квадрат
    - zoom 0.1-8.0 (100м сетка): рисуем усреднённые блоки 100x100
    - zoom < 0.1 (1км сетка): рисуем усреднённые блоки 1000x1000

    Цветовая схема типов местности:
    - Земля: коричневый
    - Асфальт: серый
    - Лес: тёмно-зелёный
    - Кустарники: светло-зелёный
    - Мелкая вода: голубой
    - Болото: тёмно-оливковый
    - Глубокая вода: тёмно-синий

    Слои отображения:
    1. Фоновое изображение (если есть)
    2. Типы местности (цветовые блоки)
    3. Локации (полупрозрачные границы)
    4. Аномалии (цветные круги с анимацией)
    5. Сетка (при достаточном приближении)
    """

    # Цвета типов местности
    TERRAIN_COLORS = {
        TerrainType.GROUND: (139, 119, 101),
        TerrainType.ASPHALT: (128, 128, 128),
        TerrainType.FOREST: (34, 100, 34),
        TerrainType.BUSHES: (85, 140, 60),
        TerrainType.SHALLOW_WATER: (100, 180, 220),
        TerrainType.SWAMP: (85, 100, 50),
        TerrainType.DEEP_WATER: (30, 60, 150),
    }

    def __init__(self, zone_map: ZoneMap, camera: Camera) -> None: ...

    def render(self, surface: pygame.Surface) -> None:
        """Рендерит карту на surface с учётом камеры."""

    def _render_detailed(self, surface: pygame.Surface, visible_rect: tuple) -> None:
        """Рендеринг при максимальном приближении (1м сетка)."""

    def _render_medium(self, surface: pygame.Surface, visible_rect: tuple) -> None:
        """Рендеринг при среднем масштабе (100м блоки)."""

    def _render_overview(self, surface: pygame.Surface, visible_rect: tuple) -> None:
        """Рендеринг при максимальном отдалении (1км блоки)."""

    def _render_grid(self, surface: pygame.Surface) -> None:
        """Рисует сетку поверх карты."""

    def _render_anomalies(self, surface: pygame.Surface) -> None:
        """Рисует аномалии (полупрозрачные цветные круги)."""

    def _render_locations(self, surface: pygame.Surface) -> None:
        """Рисует границы локаций."""

    def set_background_image(self, image_path: str) -> None:
        """Устанавливает фоновое изображение карты (FR-1.7.1)."""

    def _precompute_terrain_cache(self) -> None:
        """Предвычисляет кэш для средних и обзорных масштабов."""
```

**Оптимизации рендеринга:**
- Рендерим только видимую область (`get_visible_rect`)
- Для средних/обзорных масштабов предвычисляем усреднённые блоки
- Используем `pygame.Surface.fill()` для заливки блоков
- Dirty-rect обновление при малых изменениях камеры

---

### 2.11 Рендеринг персонажей

**Файл:** `ui/character_renderer.py`

```python
class CharacterRenderer:
    """
    Рендеринг персонажей на карте.

    Стратегия по масштабу:
    - Приближение (zoom >= 4.0): иконки PNG с прозрачностью
    - Среднее (zoom 0.5-4.0): упрощённые цветные точки
    - Отдаление (zoom < 0.5): кластеризация — один значок с числом

    Кластеризация (FR-9.2.4):
    - При отдалении близкие персонажи группируются
    - Отображается значок + число персонажей в кластере
    - Разные цвета для сталкеров и мутантов

    Направление движения (FR-9.3.4):
    - При приближении рисуется стрелка/линия к цели
    """

    # Цвета по умолчанию
    STALKER_COLOR = (0, 200, 0)      # Зелёный
    MUTANT_COLOR = (200, 0, 0)       # Красный
    SELECTED_COLOR = (255, 255, 0)   # Жёлтый (выделенный)
    PATH_COLOR = (255, 255, 100, 128) # Полупрозрачный жёлтый (маршрут)

    def __init__(self, character_manager: CharacterManager, camera: Camera) -> None: ...

    def render(self, surface: pygame.Surface) -> None:
        """Рендерит всех видимых персонажей."""

    def _render_detailed(self, surface: pygame.Surface, characters: list) -> None:
        """Рендеринг иконок при приближении."""

    def _render_dots(self, surface: pygame.Surface, characters: list) -> None:
        """Рендеринг точек при среднем масштабе."""

    def _render_clusters(self, surface: pygame.Surface, characters: list) -> None:
        """Рендеринг кластеров при отдалении."""

    def _render_path(self, surface: pygame.Surface, character: Character) -> None:
        """Рисует маршрут выделенного персонажа."""

    def _render_direction_arrow(self, surface: pygame.Surface, character: Character) -> None:
        """Рисует стрелку направления движения."""

    def set_selected(self, char_id: int | None) -> None:
        """Устанавливает выделенного персонажа."""

    def load_icons(self, icons_dir: str) -> None:
        """Загружает иконки персонажей из директории."""

    def _cluster_characters(self, characters: list, cluster_radius: float) -> list:
        """Группирует близких персонажей в кластеры."""
```

---

### 2.12 HUD — информационные панели

**Файл:** `ui/hud.py`

```python
class HUD:
    """
    Heads-Up Display — информационные панели поверх карты.

    Элементы:
    - Верхняя панель: игровое время, день/ночь, скорость симуляции, фаза
    - Нижняя панель: координаты курсора, тип местности, локация
    - Мини-карта (опционально)
    - Счётчик персонажей
    """

    def __init__(self, screen_width: int, screen_height: int,
                 time_manager: TimeManager, phase_manager: PhaseManager,
                 character_manager: CharacterManager, camera: Camera) -> None: ...

    def render(self, surface: pygame.Surface) -> None:
        """Рендерит все HUD-элементы."""

    def _render_top_bar(self, surface: pygame.Surface) -> None:
        """Верхняя панель: время, скорость, фаза."""

    def _render_bottom_bar(self, surface: pygame.Surface) -> None:
        """Нижняя панель: координаты, местность."""

    def _render_minimap(self, surface: pygame.Surface) -> None:
        """Мини-карта в углу."""

    def update_cursor_info(self, world_x: int, world_y: int) -> None:
        """Обновляет информацию о позиции курсора."""
```

---

### 2.13 Инспектор персонажа

**Файл:** `ui/inspector.py`

```python
class CharacterInspector:
    """
    Панель детальной информации о выбранном персонаже (FR-9.3.1 — FR-9.3.3).

    Использует pygame-gui для создания UI-панели.

    Отображает:
    - Имя, тип (сталкер/мутант), состояние
    - Характеристики (сила, выносливость, ловкость, ...)
    - Свойства (HP, сытость, бодрость, ...)
    - Сопротивления
    - Текущая цель/задача (заглушка для Фазы 3)
    - Координаты, локация
    - Для сталкеров: ранг, карма, мораль, репутация
    - Для мутантов: вид, род, агрессивность
    """

    def __init__(self, screen_width: int, screen_height: int,
                 ui_manager: pygame_gui.UIManager) -> None: ...

    def show(self, character: Character) -> None:
        """Показывает панель с информацией о персонаже."""

    def hide(self) -> None:
        """Скрывает панель."""

    def update(self, delta_time: float) -> None:
        """Обновляет отображаемые данные."""

    def _build_stalker_panel(self, stalker: Stalker) -> None: ...
    def _build_mutant_panel(self, mutant: Mutant) -> None: ...

    @property
    def is_visible(self) -> bool: ...

    @property
    def selected_character_id(self) -> int | None: ...
```

---

### 2.14 Application Controller — главный цикл

**Файл:** `ui/app.py`

```python
class Application:
    """
    Главный контроллер приложения.

    Управляет:
    - Pygame-CE окном и игровым циклом
    - Обработкой ввода (клавиатура, мышь)
    - Координацией между рендерером, камерой, менеджерами
    - Фазами симуляции

    Управление:
    - WASD / стрелки — перемещение камеры
    - Колёсико мыши — зум
    - Пробел — пауза/возобновление
    - +/- — ускорение/замедление
    - ЛКМ на персонаже — выбор и инспектор
    - ПКМ — перемещение выбранного персонажа (в режиме отладки)
    - Escape — закрытие инспектора / выход
    """

    WINDOW_WIDTH = 1280
    WINDOW_HEIGHT = 720
    FPS = 60

    def __init__(self) -> None: ...

    def run(self) -> None:
        """Главный цикл приложения."""

    def _init_pygame(self) -> None:
        """Инициализация Pygame-CE и pygame-gui."""

    def _init_world(self) -> None:
        """Создание карты, загрузка конфигурации, создание тестовых персонажей."""

    def _handle_events(self) -> None:
        """Обработка событий Pygame (ввод пользователя)."""

    def _handle_key_down(self, key: int) -> None:
        """Обработка нажатия клавиши."""

    def _handle_mouse_click(self, pos: tuple[int, int], button: int) -> None:
        """Обработка клика мыши."""

    def _handle_mouse_wheel(self, y: int) -> None:
        """Обработка колёсика мыши (зум)."""

    def _update(self, delta_time: float) -> None:
        """Обновление логики (время, персонажи)."""

    def _render(self) -> None:
        """Рендеринг кадра."""

    def _cleanup(self) -> None:
        """Очистка ресурсов при выходе."""

    def _create_demo_characters(self) -> None:
        """Создаёт тестовых персонажей для демонстрации."""
```

---

### 2.15 Обновление настроек

**Файл:** `config/settings.py` — добавить настройки UI и персонажей

```python
# --- UI ---
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720
FPS = 60
WINDOW_TITLE = "Modality - Симулятор Зоны"

# --- Камера ---
CAMERA_MOVE_SPEED = 500.0  # Пикселей в секунду
CAMERA_ZOOM_MIN = 0.02
CAMERA_ZOOM_MAX = 32.0
CAMERA_ZOOM_SPEED = 1.2

# --- Время симуляции ---
DEFAULT_SPEED_MULTIPLIER = 10.0  # 1 игровая минута = 6 реальных секунд
MIN_SPEED_MULTIPLIER = 0.0
MAX_SPEED_MULTIPLIER = 100.0
SPEED_STEP = 2.0

# --- Персонажи ---
MAX_CHARACTERS = 1000
DEFAULT_STALKER_MASS = 80000  # граммов
STALKER_BASE_VIEW_RANGE = 10  # метров (без учёта Восприятия)
```

---

### 2.16 Тесты

**Файл:** `tests/test_characters.py`
- Создание Character, Stalker, Mutant
- Вычисление свойств из характеристик (все формулы из FR)
- Получение урона с учётом сопротивлений
- Обновление состояния (убывание сытости, регенерация HP)
- Движение по маршруту

**Файл:** `tests/test_character_manager.py`
- Создание и удаление персонажей
- Поиск по координатам и радиусу
- Обновление всех персонажей
- Уникальность ID

**Файл:** `tests/test_time_manager.py`
- Продвижение времени
- Форматирование времени
- Изменение скорости
- Определение дня/ночи

**Файл:** `tests/test_stats.py`
- Все формулы из stats.py
- Граничные значения
- Корректность вычислений

---

### 2.17 Демонстрация

**Файл:** `examples/demo_phase2.py`

Демонстрационный скрипт, который:
1. Создаёт карту с несколькими локациями и типами местности
2. Размещает аномалии
3. Создаёт 10-20 сталкеров и 30-50 мутантов
4. Запускает Pygame-CE окно с рендерингом
5. Позволяет навигировать по карте, выбирать персонажей, управлять временем

---

## Структура файлов Фазы 2

```
modality/
├── characters/                    # НОВЫЙ пакет
│   ├── __init__.py
│   ├── character.py               # Базовый класс Character
│   ├── stalker.py                 # Класс Stalker
│   ├── mutant.py                  # Класс Mutant
│   ├── stats.py                   # Формулы характеристик
│   └── manager.py                 # CharacterManager
├── simulation/                    # НОВЫЙ пакет
│   ├── __init__.py
│   ├── time_manager.py            # Управление игровым временем
│   └── phase_manager.py           # Управление фазами
├── ui/                            # НОВЫЙ пакет
│   ├── __init__.py
│   ├── app.py                     # Application Controller
│   ├── renderer.py                # Главный рендерер (опционально, может быть в app.py)
│   ├── camera.py                  # Камера
│   ├── map_renderer.py            # Рендеринг карты
│   ├── character_renderer.py      # Рендеринг персонажей
│   ├── hud.py                     # HUD панели
│   └── inspector.py               # Инспектор персонажа
├── config/
│   └── mutant_species.yaml        # НОВЫЙ — конфигурация видов мутантов
├── core/
│   ├── enums.py                   # ОБНОВИТЬ — новые перечисления
│   └── events.py                  # ОБНОВИТЬ — новые события
├── config/
│   └── settings.py                # ОБНОВИТЬ — настройки UI и персонажей
├── tests/
│   ├── test_characters.py         # НОВЫЙ
│   ├── test_character_manager.py  # НОВЫЙ
│   ├── test_time_manager.py       # НОВЫЙ
│   └── test_stats.py              # НОВЫЙ
├── examples/
│   └── demo_phase2.py             # НОВЫЙ
└── main.py                        # ОБНОВИТЬ — запуск UI
```

---

## Порядок реализации задач Фазы 2

```mermaid
graph TD
    T1[2.1 Расширение enums + events] --> T3[2.3 stats.py — формулы]
    T1 --> T2[2.2 mutant_species.yaml]
    T3 --> T4[2.4 Character — базовый класс]
    T2 --> T6[2.6 Mutant]
    T4 --> T5[2.5 Stalker]
    T4 --> T6
    T5 --> T7[2.7 CharacterManager]
    T6 --> T7
    T1 --> T8[2.8 TimeManager + PhaseManager]
    T7 --> T16[2.16 Тесты персонажей]
    T8 --> T16
    T3 --> T16
    T8 --> T9[2.9 Camera]
    T9 --> T10[2.10 MapRenderer]
    T9 --> T11[2.11 CharacterRenderer]
    T7 --> T11
    T10 --> T12[2.12 HUD]
    T8 --> T12
    T7 --> T12
    T11 --> T13[2.13 Inspector]
    T10 --> T14[2.14 Application Controller]
    T11 --> T14
    T12 --> T14
    T13 --> T14
    T8 --> T14
    T14 --> T15[2.15 Обновление settings.py]
    T14 --> T17[2.17 demo_phase2.py]
    T16 --> T17
```

---

## Ключевые технические решения

### Рендеринг карты — стратегия масштабирования

Карта 8000x8000 не может быть отрисована целиком попиксельно. Стратегия:

| Масштаб | Размер блока | Узлов на экран | Метод |
|---------|-------------|----------------|-------|
| zoom >= 8.0 | 1x1 м | ~160x90 | Прямой рендеринг каждого узла |
| zoom 0.1-8.0 | 100x100 м | ~80x45 блоков | Предвычисленный кэш усреднённых цветов |
| zoom < 0.1 | 1000x1000 м | ~8x8 блоков | Предвычисленный кэш усреднённых цветов |

### Движение персонажей

Персонаж перемещается по маршруту (список узлов от A*). На каждом тике:
1. Вычисляется `effective_speed = base_speed * terrain_modifier * hunger_modifier * stamina_modifier * weight_modifier`
2. Персонаж продвигается на `effective_speed * delta_time` метров по маршруту
3. Если достиг следующего узла — обновляет координаты
4. Если маршрут завершён — переходит в состояние IDLE

### Кластеризация персонажей

При отдалении камеры (zoom < 0.5):
1. Определяем видимую область
2. Делим на ячейки размером `cluster_radius` в мировых координатах
3. Группируем персонажей по ячейкам
4. Для каждой ячейки с > 1 персонажем рисуем один значок + число

### Взаимодействие UI и симуляции

```
UI Thread (60 FPS):
  ├── handle_input()
  ├── update_camera()
  ├── render_map()
  ├── render_characters()
  ├── render_hud()
  └── render_inspector()

Simulation (в том же потоке, Фаза 2 — однопоточная):
  ├── time_manager.advance(real_delta)
  ├── character_manager.update_all(game_delta)
  └── event_bus.process_pending()
```

В Фазе 2 симуляция и рендеринг работают в одном потоке. Многопоточность — задача Фазы 6.

---

## Критерии завершения Фазы 2

- [ ] Pygame-CE окно открывается, работает игровой цикл 60 FPS
- [ ] Карта рендерится с цветовыми индикаторами типов местности
- [ ] Камера: перемещение (WASD), зум (колёсико), 3 уровня сетки
- [ ] Фоновое изображение карты поддерживается
- [ ] Character, Stalker, Mutant созданы с характеристиками и свойствами
- [ ] Все формулы из FR реализованы в stats.py
- [ ] CharacterManager управляет персонажами
- [ ] Персонажи отображаются на карте (иконки/точки/кластеры)
- [ ] Базовое движение персонажей по маршруту A*
- [ ] Инспектор персонажа показывает детальную информацию
- [ ] Управление временем: пауза (пробел), ускорение (+/-), отображение времени
- [ ] Фазы симуляции работают (подготовка → активная → пауза)
- [ ] Все unit-тесты проходят
- [ ] Демонстрация demo_phase2.py работает
