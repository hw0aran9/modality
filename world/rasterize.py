"""
Утилиты для растеризации геометрических фигур в массивы NumPy.
"""

import numpy as np
from matplotlib.path import Path


def rasterize_polygon(
    vertices: list[tuple[int, int]],
    width: int,
    height: int
) -> np.ndarray:
    """
    Растеризует полигон в булеву маску [height x width].

    Используется для:
    - Заполнения типов местности внутри полигона
    - Назначения location_id
    - Определения зон POI

    Args:
        vertices: Список вершин полигона [(x, y), ...]
        width: Ширина результирующего массива
        height: Высота результирующего массива

    Returns:
        Булев массив [height x width], где True = внутри полигона
    """
    if len(vertices) < 3:
        # Полигон должен иметь минимум 3 вершины
        return np.zeros((height, width), dtype=bool)

    # Создаём Path из matplotlib для эффективной проверки point-in-polygon
    path = Path(vertices)

    # Создаём сетку координат
    x_coords, y_coords = np.meshgrid(np.arange(width), np.arange(height))
    points = np.column_stack((x_coords.ravel(), y_coords.ravel()))

    # Проверяем, какие точки внутри полигона
    mask = path.contains_points(points)
    mask = mask.reshape((height, width))

    return mask


def rasterize_circle(
    cx: int,
    cy: int,
    radius: float,
    width: int,
    height: int
) -> np.ndarray:
    """
    Растеризует круг в булеву маску.

    Используется для зон влияния аномалий.
    Формула: (x-cx)^2 + (y-cy)^2 <= R^2

    Args:
        cx: X-координата центра круга
        cy: Y-координата центра круга
        radius: Радиус круга
        width: Ширина результирующего массива
        height: Высота результирующего массива

    Returns:
        Булев массив [height x width], где True = внутри круга
    """
    # Создаём сетку координат
    y_coords, x_coords = np.ogrid[:height, :width]

    # Вычисляем квадрат расстояния от каждой точки до центра
    dist_squared = (x_coords - cx) ** 2 + (y_coords - cy) ** 2

    # Точки внутри круга: dist^2 <= R^2
    mask = dist_squared <= (radius ** 2)

    return mask


def get_bounding_box(vertices: list[tuple[int, int]]) -> tuple[int, int, int, int]:
    """
    Вычисляет ограничивающий прямоугольник для полигона.

    Args:
        vertices: Список вершин полигона [(x, y), ...]

    Returns:
        Кортеж (min_x, min_y, max_x, max_y)
    """
    if not vertices:
        return (0, 0, 0, 0)

    xs = [v[0] for v in vertices]
    ys = [v[1] for v in vertices]

    return (min(xs), min(ys), max(xs), max(ys))


def rasterize_polygon_optimized(
    vertices: list[tuple[int, int]],
    width: int,
    height: int
) -> np.ndarray:
    """
    Оптимизированная версия растеризации полигона.
    Проверяет только точки внутри bounding box.

    Args:
        vertices: Список вершин полигона [(x, y), ...]
        width: Ширина результирующего массива
        height: Высота результирующего массива

    Returns:
        Булев массив [height x width], где True = внутри полигона
    """
    if len(vertices) < 3:
        return np.zeros((height, width), dtype=bool)

    # Получаем bounding box
    min_x, min_y, max_x, max_y = get_bounding_box(vertices)

    # Ограничиваем bounding box размерами массива
    min_x = max(0, min_x)
    min_y = max(0, min_y)
    max_x = min(width - 1, max_x)
    max_y = min(height - 1, max_y)

    # Создаём результирующий массив
    mask = np.zeros((height, width), dtype=bool)

    # Если bounding box пустой, возвращаем пустую маску
    if min_x > max_x or min_y > max_y:
        return mask

    # Создаём Path для проверки
    path = Path(vertices)

    # Создаём сетку только для bounding box
    bb_width = max_x - min_x + 1
    bb_height = max_y - min_y + 1
    x_coords, y_coords = np.meshgrid(
        np.arange(min_x, max_x + 1),
        np.arange(min_y, max_y + 1)
    )
    points = np.column_stack((x_coords.ravel(), y_coords.ravel()))

    # Проверяем точки
    bb_mask = path.contains_points(points)
    bb_mask = bb_mask.reshape((bb_height, bb_width))

    # Копируем результат в нужную область
    mask[min_y:max_y + 1, min_x:max_x + 1] = bb_mask

    return mask
