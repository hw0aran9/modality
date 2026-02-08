"""
Тесты для event bus.
"""

import pytest

from core.event_bus import EventBus
from core.events import Event, MapChangedEvent, AnomalySpawnedEvent
from core.enums import AnomalyType


class TestEventBus:
    """Тесты для EventBus."""

    def test_subscribe_and_publish(self):
        """Тест подписки и публикации событий."""
        bus = EventBus()
        received_events = []

        def handler(event: Event) -> None:
            received_events.append(event)

        # Подписываемся на события
        bus.subscribe(MapChangedEvent, handler)

        # Публикуем событие
        event = MapChangedEvent(
            timestamp=1.0,
            real_time=0.0,
            x=10,
            y=20,
            change_type="terrain"
        )
        bus.publish(event)

        # Обрабатываем очередь
        bus.process_pending()

        # Проверяем, что событие получено
        assert len(received_events) == 1
        assert received_events[0] == event

    def test_multiple_subscribers(self):
        """Тест нескольких подписчиков на один тип события."""
        bus = EventBus()
        received_1 = []
        received_2 = []

        def handler1(event: Event) -> None:
            received_1.append(event)

        def handler2(event: Event) -> None:
            received_2.append(event)

        bus.subscribe(MapChangedEvent, handler1)
        bus.subscribe(MapChangedEvent, handler2)

        event = MapChangedEvent(
            timestamp=1.0,
            real_time=0.0,
            x=10,
            y=20,
            change_type="terrain"
        )
        bus.publish(event)
        bus.process_pending()

        # Оба подписчика должны получить событие
        assert len(received_1) == 1
        assert len(received_2) == 1

    def test_unsubscribe(self):
        """Тест отписки от событий."""
        bus = EventBus()
        received_events = []

        def handler(event: Event) -> None:
            received_events.append(event)

        bus.subscribe(MapChangedEvent, handler)

        # Публикуем первое событие
        event1 = MapChangedEvent(
            timestamp=1.0,
            real_time=0.0,
            x=10,
            y=20,
            change_type="terrain"
        )
        bus.publish(event1)
        bus.process_pending()

        assert len(received_events) == 1

        # Отписываемся
        bus.unsubscribe(MapChangedEvent, handler)

        # Публикуем второе событие
        event2 = MapChangedEvent(
            timestamp=2.0,
            real_time=0.0,
            x=15,
            y=25,
            change_type="elevation"
        )
        bus.publish(event2)
        bus.process_pending()

        # Второе событие не должно быть получено
        assert len(received_events) == 1

    def test_different_event_types(self):
        """Тест разных типов событий."""
        bus = EventBus()
        map_events = []
        anomaly_events = []

        def map_handler(event: Event) -> None:
            map_events.append(event)

        def anomaly_handler(event: Event) -> None:
            anomaly_events.append(event)

        bus.subscribe(MapChangedEvent, map_handler)
        bus.subscribe(AnomalySpawnedEvent, anomaly_handler)

        # Публикуем события разных типов
        map_event = MapChangedEvent(
            timestamp=1.0,
            real_time=0.0,
            x=10,
            y=20,
            change_type="terrain"
        )
        anomaly_event = AnomalySpawnedEvent(
            timestamp=2.0,
            real_time=0.0,
            anomaly_id=1,
            anomaly_type=AnomalyType.BURNER,
            center_x=50,
            center_y=50,
            radius=10.0
        )

        bus.publish(map_event)
        bus.publish(anomaly_event)
        bus.process_pending()

        # Каждый подписчик должен получить только свой тип события
        assert len(map_events) == 1
        assert len(anomaly_events) == 1
        assert map_events[0] == map_event
        assert anomaly_events[0] == anomaly_event

    def test_handler_exception(self):
        """Тест обработки исключений в обработчиках."""
        bus = EventBus()
        received_events = []

        def failing_handler(event: Event) -> None:
            raise ValueError("Test exception")

        def working_handler(event: Event) -> None:
            received_events.append(event)

        bus.subscribe(MapChangedEvent, failing_handler)
        bus.subscribe(MapChangedEvent, working_handler)

        event = MapChangedEvent(
            timestamp=1.0,
            real_time=0.0,
            x=10,
            y=20,
            change_type="terrain"
        )
        bus.publish(event)

        # Не должно быть исключения, несмотря на ошибку в одном из обработчиков
        bus.process_pending()

        # Рабочий обработчик должен получить событие
        assert len(received_events) == 1

    def test_clear_all(self):
        """Тест очистки всех подписок и событий."""
        bus = EventBus()
        received_events = []

        def handler(event: Event) -> None:
            received_events.append(event)

        bus.subscribe(MapChangedEvent, handler)

        event = MapChangedEvent(
            timestamp=1.0,
            real_time=0.0,
            x=10,
            y=20,
            change_type="terrain"
        )
        bus.publish(event)

        # Очищаем всё
        bus.clear_all()

        # Обрабатываем (не должно быть событий)
        bus.process_pending()

        assert len(received_events) == 0

    def test_multiple_events_in_queue(self):
        """Тест обработки нескольких событий в очереди."""
        bus = EventBus()
        received_events = []

        def handler(event: Event) -> None:
            received_events.append(event)

        bus.subscribe(MapChangedEvent, handler)

        # Публикуем несколько событий
        for i in range(5):
            event = MapChangedEvent(
                timestamp=float(i),
                real_time=0.0,
                x=i * 10,
                y=i * 20,
                change_type="terrain"
            )
            bus.publish(event)

        # Обрабатываем все сразу
        bus.process_pending()

        # Все события должны быть обработаны
        assert len(received_events) == 5
