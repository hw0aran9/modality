"""Главный контроллер приложения — объединяет все компоненты."""
from __future__ import annotations
from typing import TYPE_CHECKING

import pygame

from config.settings import (
    WINDOW_WIDTH, WINDOW_HEIGHT, FPS,
    CAMERA_MOVE_SPEED, CAMERA_ZOOM_SPEED,
    FULLSCREEN_ENABLED, FULLSCREEN_ASPECT_RATIO,
    RESOLUTIONS_16_9, RESOLUTIONS_21_9
)
from core.event_bus import EventBus
from characters.manager import CharacterManager
from simulation.time_manager import TimeManager
from simulation.phase_manager import PhaseManager
from simulation.tick_manager import TickManager
from world.pathfinding import Pathfinder
from ai.decision_engine import DecisionEngine
from logging_.sim_logger import SimLogger
from ui.camera import Camera
from ui.map_renderer import MapRenderer
from ui.character_renderer import CharacterRenderer
from ui.hud import HUD
from ui.inspector import CharacterInspector
from ui.log_viewer import LogViewer

if TYPE_CHECKING:
    from world.zone_map import ZoneMap


class Application:
    """Главный контроллер приложения — объединяет все компоненты."""

    def __init__(self, zone_map: ZoneMap | None = None) -> None:
        """Инициализирует приложение.

        Args:
            zone_map: Карта зоны (если None, создаётся новая).
        """
        # Инициализация pygame
        pygame.init()
        
        # Создание окна с поддержкой полноэкранного режима
        self.fullscreen = FULLSCREEN_ENABLED
        self.aspect_ratio = FULLSCREEN_ASPECT_RATIO
        
        if self.fullscreen:
            # Определить разрешение для полноэкранного режима
            resolution = self._get_fullscreen_resolution()
            self.screen = pygame.display.set_mode(resolution, pygame.FULLSCREEN)
        else:
            self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.RESIZABLE)
        
        pygame.display.set_caption("Modality — Zone Simulator")
        
        # Часы для FPS
        self.clock = pygame.time.Clock()
        
        # Создание компонентов
        self.event_bus = EventBus()
        
        # Карта
        if zone_map is None:
            from world.zone_map import ZoneMap
            self.zone_map = ZoneMap()
        else:
            self.zone_map = zone_map
        
        # Менеджеры
        self.character_manager = CharacterManager(self.zone_map, self.event_bus)
        self.time_manager = TimeManager()
        self.phase_manager = PhaseManager(self.event_bus)
        
        # AI и симуляция (Фаза 3)
        self.pathfinder = Pathfinder(self.zone_map)
        self.decision_engine = DecisionEngine(
            self.character_manager,
            self.zone_map,
            self.pathfinder,
            self.event_bus
        )
        self.sim_logger = SimLogger(self.event_bus)
        self.tick_manager = TickManager(
            self.time_manager,
            self.character_manager,
            self.decision_engine,
            self.sim_logger,
            self.event_bus
        )
        
        # UI компоненты
        self.camera = Camera(WINDOW_WIDTH, WINDOW_HEIGHT)
        self.map_renderer = MapRenderer(self.zone_map)
        self.character_renderer = CharacterRenderer(self.character_manager)
        self.hud = HUD(self.time_manager, self.phase_manager, self.character_manager)
        self.inspector = CharacterInspector(self.character_manager)
        self.log_viewer = LogViewer(self.sim_logger)
        
        # Состояние приложения
        self.running = True
        self._mouse_dragging = False
        self._last_mouse_pos: tuple[int, int] | None = None

    def run(self) -> None:
        """Главный игровой цикл."""
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0  # секунды
            self._handle_events()
            self._update(dt)
            self._render()
        
        pygame.quit()

    def _handle_events(self) -> None:
        """Обработка событий pygame."""
        for event in pygame.event.get():
            # Выход
            if event.type == pygame.QUIT:
                self.running = False
            
            # Клавиатура
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                
                elif event.key == pygame.K_SPACE:
                    # Пауза
                    self.phase_manager.toggle_pause()
                    self.time_manager.toggle_pause()
                
                elif event.key == pygame.K_1:
                    self.time_manager.set_speed(1.0)
                
                elif event.key == pygame.K_2:
                    self.time_manager.set_speed(5.0)
                
                elif event.key == pygame.K_3:
                    self.time_manager.set_speed(10.0)
                
                elif event.key == pygame.K_4:
                    self.time_manager.set_speed(50.0)
                
                elif event.key == pygame.K_i:
                    # Переключить инспектор
                    self.inspector.toggle()
                
                elif event.key == pygame.K_c:
                    # Центрировать на выбранном персонаже
                    selected_id = self.character_renderer.get_selected()
                    if selected_id is not None:
                        self._center_on_character(selected_id)
                
                elif event.key == pygame.K_F11:
                    # Переключить полноэкранный режим
                    self._toggle_fullscreen()
                
                elif event.key == pygame.K_l:
                    # Переключить панель логов
                    self.log_viewer.toggle()
            
            # Мышь — кнопки
            elif event.type == pygame.MOUSEBUTTONDOWN:
                mouse_x, mouse_y = event.pos
                
                if event.button == 1:  # ЛКМ — выбор персонажа
                    selected_id = self.character_renderer.select_character_at(
                        mouse_x, mouse_y, self.camera
                    )
                    if selected_id is not None:
                        self.inspector.show(selected_id)
                    else:
                        self.inspector.hide()
                
                elif event.button == 2 or event.button == 3:  # СКМ или ПКМ — перетаскивание
                    self._mouse_dragging = True
                    self._last_mouse_pos = event.pos
                
                elif event.button == 4:  # Колёсико вверх — зум
                    self.camera.zoom_at(mouse_x, mouse_y, 1.0 + CAMERA_ZOOM_SPEED)
                
                elif event.button == 5:  # Колёсико вниз — зум
                    self.camera.zoom_at(mouse_x, mouse_y, 1.0 - CAMERA_ZOOM_SPEED)
            
            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 2 or event.button == 3:
                    self._mouse_dragging = False
                    self._last_mouse_pos = None
            
            # Мышь — движение
            elif event.type == pygame.MOUSEMOTION:
                if self._mouse_dragging and self._last_mouse_pos is not None:
                    # Вычислить смещение в пикселях
                    dx_pixels = event.pos[0] - self._last_mouse_pos[0]
                    dy_pixels = event.pos[1] - self._last_mouse_pos[1]
                    
                    # Преобразовать в мировые координаты
                    dx_world = dx_pixels / self.camera.zoom
                    dy_world = dy_pixels / self.camera.zoom
                    
                    # Панорамировать камеру (инвертировать направление)
                    self.camera.pan(-dx_world, -dy_world)
                    
                    self._last_mouse_pos = event.pos
            
            # Колёсико мыши (альтернативный способ)
            elif event.type == pygame.MOUSEWHEEL:
                mouse_x, mouse_y = pygame.mouse.get_pos()
                if event.y > 0:
                    # Зум вверх
                    self.camera.zoom_at(mouse_x, mouse_y, 1.0 + CAMERA_ZOOM_SPEED * event.y)
                elif event.y < 0:
                    # Зум вниз
                    self.camera.zoom_at(mouse_x, mouse_y, 1.0 + CAMERA_ZOOM_SPEED * event.y)

    def _update(self, dt: float) -> None:
        """Обновление состояния.

        Args:
            dt: Время кадра в секундах.
        """
        # Выполнить тик симуляции (только если симуляция активна)
        if self.phase_manager.is_active:
            self.tick_manager.tick(dt)
        else:
            # Если симуляция не активна, просто обновить время
            self.time_manager.advance(dt)
            self.event_bus.process_pending()
        
        # Обработка клавиш-стрелок для панорамирования камеры
        keys = pygame.key.get_pressed()
        pan_speed = CAMERA_MOVE_SPEED * dt / self.camera.zoom
        
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.camera.pan(-pan_speed, 0)
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.camera.pan(pan_speed, 0)
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            self.camera.pan(0, -pan_speed)
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            self.camera.pan(0, pan_speed)

    def _render(self) -> None:
        """Рендеринг кадра."""
        # Очистить экран
        self.screen.fill((0, 0, 0))
        
        # Отрисовать карту
        self.map_renderer.render(self.screen, self.camera)
        
        # Отрисовать персонажей
        self.character_renderer.render(self.screen, self.camera)
        
        # Отрисовать HUD
        self.hud.render(self.screen, self.camera)
        
        # Отрисовать инспектор
        self.inspector.render(self.screen)
        
        # Отрисовать панель логов
        self.log_viewer.render(self.screen)
        
        # Обновить экран
        pygame.display.flip()

    def _center_on_character(self, character_id: int) -> None:
        """Центрировать камеру на персонаже.

        Args:
            character_id: ID персонажа.
        """
        character = self.character_manager.get(character_id)
        if character is not None:
            self.camera.x = character.x
            self.camera.y = character.y
    
    def _get_fullscreen_resolution(self) -> tuple[int, int]:
        """Определить разрешение для полноэкранного режима.
        
        Returns:
            Кортеж (ширина, высота).
        """
        # Получить текущее разрешение дисплея
        display_info = pygame.display.Info()
        display_width = display_info.current_w
        display_height = display_info.current_h
        
        # Выбрать подходящее разрешение из списка
        resolutions = RESOLUTIONS_16_9 if self.aspect_ratio == "16:9" else RESOLUTIONS_21_9
        
        # Найти наибольшее разрешение, которое помещается на экран
        for width, height in sorted(resolutions, reverse=True):
            if width <= display_width and height <= display_height:
                return (width, height)
        
        # Если ничего не подошло, использовать разрешение дисплея
        return (display_width, display_height)
    
    def _toggle_fullscreen(self) -> None:
        """Переключить полноэкранный режим."""
        self.fullscreen = not self.fullscreen
        
        if self.fullscreen:
            resolution = self._get_fullscreen_resolution()
            self.screen = pygame.display.set_mode(resolution, pygame.FULLSCREEN)
            # Обновить размеры камеры
            self.camera.screen_width = resolution[0]
            self.camera.screen_height = resolution[1]
        else:
            self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.RESIZABLE)
            # Обновить размеры камеры
            self.camera.screen_width = WINDOW_WIDTH
            self.camera.screen_height = WINDOW_HEIGHT
