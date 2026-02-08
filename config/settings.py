"""
Глобальные настройки симуляции.
"""

# Размеры карты
MAP_WIDTH = 8000
MAP_HEIGHT = 8000

# Высоты
MIN_ELEVATION = -5.0
MAX_ELEVATION = 20.0
ELEVATION_IMPASSABLE_THRESHOLD = 3.0  # Разница высот для непроходимости

# Pathfinding
DIAGONAL_COST_MULTIPLIER = 1.414  # sqrt(2)
MAX_PATHFINDING_NODES = 100_000  # Ограничение для производительности

# Аномалии
ANOMALY_POWER_MIN = 0.5
ANOMALY_POWER_MAX = 2.0
ANOMALY_RADIUS_MIN = 5.0
ANOMALY_RADIUS_MAX = 50.0

# Симуляция
DEFAULT_TIME_SCALE = 1.0
TICK_RATE = 60  # Тиков в секунду

# --- UI ---
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720
FPS = 60
WINDOW_TITLE = "Modality - Симулятор Зоны"

# Полноэкранный режим
FULLSCREEN_ENABLED = False
FULLSCREEN_ASPECT_RATIO = "16:9"  # "16:9" или "21:9"

# Разрешения для разных соотношений сторон
RESOLUTIONS_16_9 = [
    (1920, 1080),
    (2560, 1440),
    (3840, 2160),
]

RESOLUTIONS_21_9 = [
    (2560, 1080),
    (3440, 1440),
    (5120, 2160),
]

# --- Камера ---
CAMERA_MOVE_SPEED = 500.0  # Пикселей в секунду
CAMERA_ZOOM_MIN = 0.02
CAMERA_ZOOM_DEFAULT = 0.1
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

# --- AI ---
GOAL_TREE_MAX_DEPTH = 10
GOAL_REEVALUATION_INTERVAL = 30.0  # Игровых секунд между пересчётами приоритетов
WANDER_RADIUS = 500                # Радиус блуждания мутантов (тайлов)
HUNT_SEARCH_RADIUS = 200.0         # Радиус поиска добычи (тайлов)
FLEE_DISTANCE = 300.0              # Дистанция бегства (тайлов)

# --- FOV (Field of View) ---
FOV_BASE_STALKER = 150.0           # Базовый обзор сталкера (тайлов)
FOV_BASE_MUTANT = 100.0            # Базовый обзор мутанта (тайлов)
FOV_FOREST_MODIFIER = 0.5          # Модификатор леса
FOV_NIGHT_STALKER_MODIFIER = 0.7   # Ночной модификатор сталкера
FOV_NIGHT_MUTANT_MODIFIER = 1.2    # Ночной модификатор мутанта
FOV_ELEVATION_BONUS_PER_10M = 0.1  # Бонус за каждые 10м высоты

# --- Logging ---
LOG_MAX_ENTRIES = 10000
LOG_MOVEMENT_THROTTLE = 10.0       # Минимальный интервал логирования движения (сек)

# --- Tick ---
TICK_RATE_SIMULATION = 10          # Тиков симуляции в секунду реального времени
