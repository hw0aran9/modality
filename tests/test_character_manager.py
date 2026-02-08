"""Тесты CharacterManager."""
import pytest
from characters.manager import CharacterManager
from characters.stalker import Stalker
from characters.mutant import Mutant
from core.enums import MutantSpecies
from core.event_bus import EventBus
from world.zone_map import ZoneMap


@pytest.fixture
def small_map():
    """Создаёт маленькую карту для тестов."""
    return ZoneMap(width=100, height=100)


@pytest.fixture
def event_bus():
    return EventBus()


@pytest.fixture
def manager(small_map, event_bus):
    return CharacterManager(small_map, event_bus)


class TestCharacterManager:
    def test_create_stalker(self, manager):
        s = manager.create_stalker("Тест", x=50, y=50)
        assert isinstance(s, Stalker)
        assert s.name == "Тест"
        assert manager.character_count == 1
        assert manager.stalker_count == 1

    def test_create_mutant(self, manager):
        m = manager.create_mutant(MutantSpecies.BLIND_DOG, x=30, y=30)
        assert isinstance(m, Mutant)
        assert manager.character_count == 1
        assert manager.mutant_count == 1

    def test_unique_ids(self, manager):
        s1 = manager.create_stalker("A", x=10, y=10)
        s2 = manager.create_stalker("B", x=20, y=20)
        m1 = manager.create_mutant(MutantSpecies.BOAR, x=30, y=30)
        assert s1.id != s2.id
        assert s2.id != m1.id

    def test_get_character(self, manager):
        s = manager.create_stalker("Test", x=50, y=50)
        found = manager.get_character(s.id)
        assert found is s

    def test_get_character_not_found(self, manager):
        assert manager.get_character(999) is None

    def test_remove_character(self, manager):
        s = manager.create_stalker("Test", x=50, y=50)
        manager.remove_character(s.id)
        assert manager.character_count == 0
        assert manager.get_character(s.id) is None

    def test_get_characters_at(self, manager):
        manager.create_stalker("A", x=50, y=50)
        manager.create_stalker("B", x=50, y=50)
        manager.create_stalker("C", x=60, y=60)
        chars = manager.get_characters_at(50, 50)
        assert len(chars) == 2

    def test_get_characters_in_radius(self, manager):
        manager.create_stalker("A", x=50, y=50)
        manager.create_stalker("B", x=52, y=50)
        manager.create_stalker("C", x=90, y=90)
        chars = manager.get_characters_in_radius(50, 50, 5.0)
        assert len(chars) == 2

    def test_get_all_stalkers(self, manager):
        manager.create_stalker("S1", x=10, y=10)
        manager.create_stalker("S2", x=20, y=20)
        manager.create_mutant(MutantSpecies.RAT, x=30, y=30)
        assert len(manager.get_all_stalkers()) == 2

    def test_get_all_mutants(self, manager):
        manager.create_stalker("S1", x=10, y=10)
        manager.create_mutant(MutantSpecies.RAT, x=30, y=30)
        manager.create_mutant(MutantSpecies.BOAR, x=40, y=40)
        assert len(manager.get_all_mutants()) == 2

    def test_update_all(self, manager):
        """update_all обновляет всех персонажей."""
        s = manager.create_stalker("Test", x=50, y=50, endurance=0)
        initial_hunger = s.current_hunger
        manager.update_all(delta_time=61.0, game_time=100.0)
        assert s.current_hunger < initial_hunger

    def test_counts(self, manager):
        manager.create_stalker("S", x=10, y=10)
        manager.create_mutant(MutantSpecies.FLESH, x=20, y=20)
        manager.create_mutant(MutantSpecies.BOAR, x=30, y=30)
        assert manager.character_count == 3
        assert manager.stalker_count == 1
        assert manager.mutant_count == 2
