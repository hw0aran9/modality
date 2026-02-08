"""Тесты управления временем и фазами."""
import pytest
from simulation.time_manager import TimeManager
from simulation.phase_manager import PhaseManager
from core.enums import SimPhase
from core.event_bus import EventBus
from core.events import SimPhaseChangedEvent


class TestTimeManager:
    def test_initial_state(self):
        tm = TimeManager()
        assert tm.game_time == 0.0
        assert tm.get_speed() == 10.0
        assert not tm.paused

    def test_advance(self):
        tm = TimeManager(speed_multiplier=10.0)
        game_delta = tm.advance(1.0)  # 1 реальная секунда
        assert game_delta == pytest.approx(10.0)
        assert tm.game_time == pytest.approx(10.0)

    def test_advance_paused(self):
        tm = TimeManager()
        tm.set_paused(True)
        game_delta = tm.advance(1.0)
        assert game_delta == 0.0
        assert tm.game_time == 0.0

    def test_speed_change(self):
        tm = TimeManager()
        tm.set_speed(20.0)
        assert tm.get_speed() == 20.0
        game_delta = tm.advance(1.0)
        assert game_delta == pytest.approx(20.0)

    def test_speed_clamped(self):
        tm = TimeManager()
        tm.set_speed(999.0)
        assert tm.get_speed() == 100.0  # MAX_SPEED_MULTIPLIER
        tm.set_speed(-10.0)
        assert tm.get_speed() == 0.0  # MIN_SPEED_MULTIPLIER

    def test_speed_up_down(self):
        tm = TimeManager(speed_multiplier=10.0)
        tm.speed_up()
        assert tm.get_speed() == 12.0  # 10 + SPEED_STEP(2)
        tm.speed_down()
        assert tm.get_speed() == 10.0

    def test_game_time_formatted(self):
        tm = TimeManager()
        # Устанавливаем время: 1 день, 14 часов, 30 минут
        seconds = 1 * 86400 + 14 * 3600 + 30 * 60
        tm.set_game_time(float(seconds))
        assert "День 2" in tm.game_time_formatted
        assert "14:30" in tm.game_time_formatted

    def test_is_day(self):
        tm = TimeManager()
        # 12:00 — день
        tm.set_game_time(12.0 * 3600)
        assert tm.is_day
        assert not tm.is_night

    def test_is_night(self):
        tm = TimeManager()
        # 23:00 — ночь
        tm.set_game_time(23.0 * 3600)
        assert tm.is_night
        assert not tm.is_day

    def test_day_number(self):
        tm = TimeManager()
        assert tm.day_number == 1
        tm.set_game_time(86400.0)  # Ровно 1 день
        assert tm.day_number == 2

    def test_current_hour(self):
        tm = TimeManager()
        tm.set_game_time(14.5 * 3600)  # 14:30
        assert tm.current_hour == 14


class TestPhaseManager:
    @pytest.fixture
    def event_bus(self):
        return EventBus()

    @pytest.fixture
    def pm(self, event_bus):
        return PhaseManager(event_bus)

    def test_initial_phase(self, pm):
        assert pm.current_phase == SimPhase.PREPARATION
        assert pm.is_preparation

    def test_start_simulation(self, pm):
        assert pm.start_simulation()
        assert pm.current_phase == SimPhase.ACTIVE
        assert pm.is_active

    def test_pause(self, pm):
        pm.start_simulation()
        assert pm.pause()
        assert pm.current_phase == SimPhase.PAUSED
        assert pm.is_paused

    def test_resume(self, pm):
        pm.start_simulation()
        pm.pause()
        assert pm.resume()
        assert pm.current_phase == SimPhase.ACTIVE

    def test_toggle_pause(self, pm):
        pm.start_simulation()
        pm.toggle_pause()
        assert pm.is_paused
        pm.toggle_pause()
        assert pm.is_active

    def test_invalid_transitions(self, pm):
        # Нельзя поставить на паузу из PREPARATION
        assert not pm.pause()
        # Нельзя возобновить из PREPARATION
        assert not pm.resume()

    def test_cannot_start_twice(self, pm):
        pm.start_simulation()
        assert not pm.start_simulation()

    def test_event_published(self, event_bus, pm):
        """При смене фазы публикуется событие."""
        events_received = []
        event_bus.subscribe(SimPhaseChangedEvent,
                           lambda e: events_received.append(e))
        pm.start_simulation()
        event_bus.process_pending()
        assert len(events_received) == 1
        assert events_received[0].old_phase == SimPhase.PREPARATION
        assert events_received[0].new_phase == SimPhase.ACTIVE
