"""Тесты классов персонажей."""
import pytest
from characters.character import Character
from characters.stalker import Stalker
from characters.mutant import Mutant
from core.enums import CharacterState, DamageType, MutantSpecies


class TestCharacter:
    def test_creation(self):
        """Создание персонажа с корректными свойствами."""
        c = Character(1, "Test", strength=5, endurance=5, agility=5, x=100, y=100)
        assert c.id == 1
        assert c.name == "Test"
        assert c.x == 100
        assert c.y == 100
        assert c.state == CharacterState.IDLE
        assert c.is_alive

    def test_compute_properties(self):
        """Свойства вычисляются из характеристик."""
        c = Character(1, "Test", strength=5, endurance=10, agility=5, x=0, y=0)
        assert c.max_hp == 200.0  # 100 + 10*10
        assert c.current_hp == 200.0
        assert c.max_hunger == 150.0  # 100 + 5*10
        assert c.max_stamina == 200.0  # 100 + 10*10

    def test_take_damage(self):
        """Получение урона с учётом сопротивлений."""
        c = Character(1, "Test", strength=5, endurance=5, agility=5, x=0, y=0)
        initial_hp = c.current_hp
        actual = c.take_damage(50.0, DamageType.KINETIC)
        assert actual == 50.0  # Нет сопротивлений
        assert c.current_hp == initial_hp - 50.0

    def test_take_damage_with_resistance(self):
        """Урон снижается сопротивлением."""
        c = Character(1, "Test", strength=5, endurance=5, agility=5, x=0, y=0)
        c.resistances[DamageType.KINETIC] = 50.0  # 50% сопротивление
        actual = c.take_damage(100.0, DamageType.KINETIC)
        assert actual == pytest.approx(50.0)

    def test_death_on_zero_hp(self):
        """Персонаж умирает при HP <= 0."""
        c = Character(1, "Test", strength=5, endurance=0, agility=5, x=0, y=0)
        c.take_damage(c.max_hp + 10, DamageType.IMPACT)
        assert not c.is_alive
        assert c.state == CharacterState.DEAD

    def test_set_path_and_move(self):
        """Установка маршрута и движение."""
        c = Character(1, "Test", strength=5, endurance=5, agility=5, x=0, y=0)
        path = [(0, 0), (1, 0), (2, 0), (3, 0)]
        c.set_path(path)
        assert c.state == CharacterState.MOVING
        assert c.is_moving

    def test_update_hunger_decay(self):
        """Сытость убывает со временем."""
        c = Character(1, "Test", strength=5, endurance=0, agility=5, x=0, y=0)
        initial_hunger = c.current_hunger
        # Интервал убывания при endurance=0: 60 секунд
        c.update(61.0)  # Чуть больше интервала
        assert c.current_hunger < initial_hunger

    def test_update_hp_regen(self):
        """HP регенерируется, если не получал урон."""
        c = Character(1, "Test", strength=5, endurance=5, agility=5, x=0, y=0)
        c.current_hp = c.max_hp / 2
        # Обновляем с game_time > damage_cooldown
        c.update(60.0, game_time=10.0)
        assert c.current_hp > c.max_hp / 2

    def test_effective_speed_modifiers(self):
        """Эффективная скорость зависит от состояния."""
        c = Character(1, "Test", strength=5, endurance=5, agility=5, x=0, y=0)
        full_speed = c.get_effective_speed()

        # Снижаем сытость до 0
        c.current_hunger = 0
        reduced_speed = c.get_effective_speed()
        assert reduced_speed < full_speed

    def test_to_dict(self):
        """Сериализация в словарь."""
        c = Character(1, "Test", strength=5, endurance=5, agility=5, x=100, y=200)
        d = c.to_dict()
        assert d["id"] == 1
        assert d["name"] == "Test"
        assert d["position"] == (100, 200)
        assert d["type"] == "Character"


class TestStalker:
    def test_creation(self):
        """Создание сталкера с дополнительными характеристиками."""
        s = Stalker(1, "Шрам", strength=6, endurance=7, agility=5,
                    karma=10.0, intellect=6, psi_endurance=5,
                    luck=4, perception=7, x=100, y=100)
        assert s.id == 1
        assert s.name == "Шрам"
        assert s.karma == 10.0
        assert s.intellect == 6
        assert s.perception == 7
        assert s.is_alive

    def test_stalker_properties(self):
        """Свойства сталкера вычисляются корректно."""
        s = Stalker(1, "Test", strength=5, endurance=5, agility=5,
                    karma=0, intellect=5, psi_endurance=5,
                    luck=5, perception=5, x=0, y=0)
        assert s.max_psi_health == 150.0  # 100 + 10*5
        assert s.melee_damage == 20.0  # 10 + 5*2
        assert s.accuracy == 65.0  # 50 + 5*3
        assert s.view_range == 20.0  # 10 + 5*2
        assert s.rank_title == "Новичок"

    def test_karma_clamped(self):
        """Карма ограничена -100..+100."""
        s = Stalker(1, "Test", strength=5, endurance=5, agility=5,
                    karma=200.0, intellect=5, psi_endurance=5,
                    luck=5, perception=5, x=0, y=0)
        assert s.karma == 100.0

    def test_intoxication_decay(self):
        """Интоксикация убывает на 1 каждые 60 секунд."""
        s = Stalker(1, "Test", strength=5, endurance=5, agility=5,
                    karma=0, intellect=5, psi_endurance=5,
                    luck=5, perception=5, x=0, y=0)
        s.intoxication = 5.0
        s.update(61.0)  # Чуть больше 60 секунд
        assert s.intoxication < 5.0

    def test_stalker_to_dict(self):
        """Сериализация сталкера содержит дополнительные поля."""
        s = Stalker(1, "Test", strength=5, endurance=5, agility=5,
                    karma=10.0, intellect=5, psi_endurance=5,
                    luck=5, perception=5, x=0, y=0)
        d = s.to_dict()
        assert "karma" in d
        assert "psi_health" in d
        assert "rank" in d
        assert d["type"] == "Stalker"


class TestMutant:
    def test_creation(self):
        """Создание мутанта из конфигурации вида."""
        m = Mutant(1, "Пёс", species=MutantSpecies.BLIND_DOG, x=50, y=50)
        assert m.id == 1
        assert m.species == MutantSpecies.BLIND_DOG
        assert m.is_alive

    def test_mutant_resistances(self):
        """Мутант получает сопротивления из конфигурации вида."""
        m = Mutant(1, "Зомби", species=MutantSpecies.ZOMBIE, x=0, y=0)
        # Зомби имеет 100% сопротивление к пси и радиации
        assert m.resistances[DamageType.PSI] == 100.0
        assert m.resistances[DamageType.RADIATION] == 100.0

    def test_mutant_to_dict(self):
        """Сериализация мутанта содержит дополнительные поля."""
        m = Mutant(1, "Кабан", species=MutantSpecies.BOAR, x=0, y=0)
        d = m.to_dict()
        assert "species" in d
        assert "genus" in d
        assert "aggression" in d
        assert d["type"] == "Mutant"
