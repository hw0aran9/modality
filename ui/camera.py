"""
Камера с поддержкой панорамирования и масштабирования.
"""

from config.settings import (
    CAMERA_ZOOM_DEFAULT,
    CAMERA_ZOOM_MAX,
    CAMERA_ZOOM_MIN,
    MAP_HEIGHT,
    MAP_WIDTH,
)


class Camera:
    """Камера с поддержкой панорамирования и масштабирования."""

    def __init__(self, screen_width: int, screen_height: int) -> None:
        """
        Инициализация камеры.

        Args:
            screen_width: Ширина экрана в пикселях
            screen_height: Высота экрана в пикселях
        """
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.x = MAP_WIDTH / 2.0
        self.y = MAP_HEIGHT / 2.0
        self.zoom = CAMERA_ZOOM_DEFAULT

    def world_to_screen(self, wx: float, wy: float) -> tuple[int, int]:
        """
        Конвертация мировых координат в экранные.

        Args:
            wx: X-координата в мировых координатах (тайлах)
            wy: Y-координата в мировых координатах (тайлах)

        Returns:
            Кортеж (sx, sy) экранных координат в пикселях
        """
        # Смещение относительно центра камеры
        dx = wx - self.x
        dy = wy - self.y

        # Применяем масштаб и смещаем в центр экрана
        sx = int(dx * self.zoom + self.screen_width / 2)
        sy = int(dy * self.zoom + self.screen_height / 2)

        return sx, sy

    def screen_to_world(self, sx: int, sy: int) -> tuple[float, float]:
        """
        Конвертация экранных координат в мировые.

        Args:
            sx: X-координата на экране в пикселях
            sy: Y-координата на экране в пикселях

        Returns:
            Кортеж (wx, wy) мировых координат в тайлах
        """
        # Смещение от центра экрана
        dx = sx - self.screen_width / 2
        dy = sy - self.screen_height / 2

        # Применяем обратный масштаб и смещаем к позиции камеры
        wx = dx / self.zoom + self.x
        wy = dy / self.zoom + self.y

        return wx, wy

    def get_visible_rect(self) -> tuple[int, int, int, int]:
        """
        Возвращает видимую область в мировых координатах.

        Returns:
            Кортеж (x_min, y_min, x_max, y_max) в мировых координатах,
            ограниченный границами карты (0..MAP_WIDTH-1, 0..MAP_HEIGHT-1)
        """
        # Вычисляем углы экрана в мировых координатах
        wx_min, wy_min = self.screen_to_world(0, 0)
        wx_max, wy_max = self.screen_to_world(self.screen_width, self.screen_height)

        # Ограничиваем границами карты
        x_min = max(0, int(wx_min))
        y_min = max(0, int(wy_min))
        x_max = min(MAP_WIDTH - 1, int(wx_max) + 1)
        y_max = min(MAP_HEIGHT - 1, int(wy_max) + 1)

        return x_min, y_min, x_max, y_max

    def pan(self, dx: float, dy: float) -> None:
        """
        Сдвиг камеры на dx, dy в мировых координатах.

        Args:
            dx: Смещение по X в мировых координатах
            dy: Смещение по Y в мировых координатах
        """
        self.x += dx
        self.y += dy
        self.clamp_position()

    def zoom_at(self, screen_x: int, screen_y: int, factor: float) -> None:
        """
        Зум к точке на экране.

        Args:
            screen_x: X-координата точки на экране
            screen_y: Y-координата точки на экране
            factor: Множитель зума (>1 для приближения, <1 для отдаления)
        """
        # Вычисляем мировую точку под курсором до зума
        wx_before, wy_before = self.screen_to_world(screen_x, screen_y)

        # Изменяем зум
        new_zoom = self.zoom * factor
        self.zoom = max(CAMERA_ZOOM_MIN, min(CAMERA_ZOOM_MAX, new_zoom))

        # Вычисляем мировую точку под курсором после зума
        wx_after, wy_after = self.screen_to_world(screen_x, screen_y)

        # Корректируем позицию камеры, чтобы мировая точка осталась под курсором
        self.x += wx_before - wx_after
        self.y += wy_before - wy_after

        self.clamp_position()

    def get_zoom_level(self) -> int:
        """
        Возвращает уровень детализации на основе текущего зума.

        Returns:
            0 - максимальная детализация (zoom >= 4.0, сетка 1м)
            1 - средняя детализация (0.1 <= zoom < 4.0, сетка 100м)
            2 - минимальная детализация (zoom < 0.1, сетка 1км)
        """
        if self.zoom >= 4.0:
            return 0
        elif self.zoom >= 0.1:
            return 1
        else:
            return 2

    def clamp_position(self) -> None:
        """Ограничить позицию камеры границами карты."""
        self.x = max(0.0, min(float(MAP_WIDTH), self.x))
        self.y = max(0.0, min(float(MAP_HEIGHT), self.y))
