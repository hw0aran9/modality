"""Тесты формул вычисления свойств персонажей."""
import math
import pytest
from characters.stats import (
    compute_max_hp,
    compute_hp_regen_rate,
    compute_movement_speed,
    compute_hunger_decay_interval,
    compute_max_hunger,
    compute_max_stamina,
    compute_stamina_regen_rate,
    compute_max_psi_health,
    compute_melee_damage,
    compute_accuracy,
    compute_view_range,
    compute_rank_title,
    compute_height_view_bonus,
    compute_explosion_reduction,
)


class TestComputeMaxHP:
    def test_base_value(self):
        """MaxHP при endurance=0 должно быть 100."""
        assert compute_max_hp(0) == 100.0

    def test_with_endurance(self):
        """MaxHP = 100 + 10 * endurance."""
        assert compute_max_hp(5) == 150.0
        assert compute_max_hp(10) == 200.0


class TestComputeHPRegenRate:
    def test_base_value(self):
        assert compute_hp_regen_rate(0) == 1.0

    def test_with_endurance(self):
        assert compute_hp_regen_rate(10) == pytest.approx(2.0)


class TestComputeMovementSpeed:
    def test_base_value(self):
        assert compute_movement_speed(0) == 1.0

    def test_with_agility(self):
        assert compute_movement_speed(5) == pytest.approx(1.5)


class TestComputeHungerDecayInterval:
    def test_base_value(self):
        assert compute_hunger_decay_interval(0) == 60.0

    def test_with_endurance(self):
        assert compute_hunger_decay_interval(5) == 85.0


class TestComputeMaxHunger:
    def test_base_value(self):
        assert compute_max_hunger(0) == 100.0

    def test_with_endurance(self):
        assert compute_max_hunger(10) == 150.0


class TestComputeMaxStamina:
    def test_base_value(self):
        assert compute_max_stamina(0) == 100.0

    def test_with_endurance(self):
        assert compute_max_stamina(5) == 150.0


class TestComputeStaminaRegenRate:
    def test_base_value(self):
        assert compute_stamina_regen_rate(0) == 1.0

    def test_with_endurance(self):
        assert compute_stamina_regen_rate(10) == pytest.approx(2.0)


class TestComputeMaxPsiHealth:
    def test_base_value(self):
        assert compute_max_psi_health(0) == 100.0

    def test_with_psi_endurance(self):
        assert compute_max_psi_health(5) == 150.0


class TestComputeMeleeDamage:
    def test_base_value(self):
        assert compute_melee_damage(0) == 10.0

    def test_with_strength(self):
        assert compute_melee_damage(5) == 20.0


class TestComputeAccuracy:
    def test_base_value(self):
        assert compute_accuracy(0) == 50.0

    def test_with_agility(self):
        assert compute_accuracy(5) == 65.0


class TestComputeViewRange:
    def test_base_value(self):
        assert compute_view_range(0) == 10.0

    def test_with_perception(self):
        assert compute_view_range(5) == 20.0


class TestComputeRankTitle:
    def test_novice(self):
        assert compute_rank_title(0) == "Новичок"
        assert compute_rank_title(200) == "Новичок"

    def test_experienced(self):
        assert compute_rank_title(201) == "Опытный"
        assert compute_rank_title(500) == "Опытный"

    def test_veteran(self):
        assert compute_rank_title(501) == "Ветеран"
        assert compute_rank_title(1000) == "Ветеран"

    def test_master(self):
        assert compute_rank_title(1001) == "Мастер"
        assert compute_rank_title(1500) == "Мастер"

    def test_legend(self):
        assert compute_rank_title(1501) == "Легенда Зоны"
        assert compute_rank_title(5000) == "Легенда Зоны"


class TestComputeHeightViewBonus:
    def test_no_height(self):
        assert compute_height_view_bonus(10.0, 0.0) == pytest.approx(10.0)

    def test_with_height(self):
        result = compute_height_view_bonus(10.0, 10.0)
        expected = 10.0 * math.sqrt(1.0 + 10.0 / 10.0)
        assert result == pytest.approx(expected)

    def test_negative_height_treated_as_zero(self):
        """Отрицательная высота не даёт бонуса."""
        assert compute_height_view_bonus(10.0, -5.0) == pytest.approx(10.0)


class TestComputeExplosionReduction:
    def test_no_depth(self):
        assert compute_explosion_reduction(100.0, 0.0) == pytest.approx(100.0)

    def test_with_depth(self):
        result = compute_explosion_reduction(100.0, 5.0)
        expected = 100.0 * math.exp(-1.0)
        assert result == pytest.approx(expected)
