"""
Шина событий для pub/sub паттерна.
"""

import threading
from collections import defaultdict
from queue import Queue
from typing import Any, Callable

from core.events import Event


class EventBus:
    """Thread-safe event bus с поддержкой подписки по типу события."""

    def __init__(self) -> None:
        """Инициализирует шину событий."""
        self._subscribers: dict[type, list[Callable[[Event], None]]] = defaultdict(list)
        self._event_queue: Queue[Event] = Queue()
        self._lock = threading.Lock()

    def subscribe(self, event_type: type, callback: Callable[[Event], None]) -> None:
        """
        Подписывается на события определённого типа.

        Args:
            event_type: Тип события (класс)
            callback: Функция-обработчик события
        """
        with self._lock:
            if callback not in self._subscribers[event_type]:
                self._subscribers[event_type].append(callback)

    def unsubscribe(self, event_type: type, callback: Callable[[Event], None]) -> None:
        """
        Отписывается от событий определённого типа.

        Args:
            event_type: Тип события (класс)
            callback: Функция-обработчик события
        """
        with self._lock:
            if callback in self._subscribers[event_type]:
                self._subscribers[event_type].remove(callback)

    def publish(self, event: Event) -> None:
        """
        Публикует событие в очередь.

        Args:
            event: Событие для публикации
        """
        self._event_queue.put(event)

    def process_pending(self) -> None:
        """
        Обрабатывает все ожидающие события в очереди.
        Должна вызываться в основном потоке.
        """
        while not self._event_queue.empty():
            event = self._event_queue.get()
            self._dispatch_event(event)

    def _dispatch_event(self, event: Event) -> None:
        """
        Отправляет событие всем подписчикам.

        Args:
            event: Событие для отправки
        """
        event_type = type(event)
        with self._lock:
            # Копируем список подписчиков, чтобы избежать проблем при изменении во время итерации
            subscribers = self._subscribers[event_type].copy()

        for callback in subscribers:
            try:
                callback(event)
            except Exception as e:
                # Логируем ошибку, но продолжаем обработку других подписчиков
                print(f"Error in event handler {callback.__name__}: {e}")

    def clear_all(self) -> None:
        """Очищает все подписки и очередь событий."""
        with self._lock:
            self._subscribers.clear()
            while not self._event_queue.empty():
                self._event_queue.get()
