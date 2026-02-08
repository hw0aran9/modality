"""Формулы вычисления свойств персонажей из характеристик.

Все функции являются чистыми (pure functions) и реализуют формулы
из функциональных требований (FR).
"""
import math


def compute_max_hp(endurance: int) -> float:
    """Вычисляет максимальное здоровье из выносливости.

    Args:
        endurance: Характеристика выносливости (обычно 1-10).

    Returns:
        Максимальное здоровье.

    Note:
        FR-2.2.5: max_hp = 100 + 10 * endurance
    """
    return 100.0 + 10.0 * endurance


def compute_hp_regen_rate(endurance: int) -> float:
    """Вычисляет скорость регенерации здоровья.

    Args:
        endurance: Характеристика выносливости.

    Returns:
        Скорость регенерации HP в единицах/минуту.

    Note:
        FR-2.2.6: hp_regen_rate = 1 + endurance * 0.1 (в минуту)
    """
    return 1.0 + endurance * 0.1


def compute_movement_speed(agility: int) -> float:
    """Вычисляет базовую скорость движения из ловкости.

    Args:
        agility: Характеристика ловкости.

    Returns:
        Базовая скорость движения в узлах/секунду.

    Note:
        FR-2.2.7: base_movement_speed = 1 + agility * 0.1
    """
    return 1.0 + agility * 0.1


def compute_hunger_decay_interval(endurance: int) -> float:
    """Вычисляет интервал убывания сытости.

    Args:
        endurance: Характеристика выносливости.

    Returns:
        Интервал в секундах между убыванием сытости на 1 единицу.

    Note:
        FR-2.2.9: hunger_decay_interval = 60 + endurance * 5 (секунд)
    """
    return 60.0 + endurance * 5.0


def compute_max_hunger(endurance: int) -> float:
    """Вычисляет максимальную сытость.

    Args:
        endurance: Характеристика выносливости.

    Returns:
        Максимальная сытость.

    Note:
        FR-2.2.10: max_hunger = 100 + 5 * endurance
    """
    return 100.0 + 5.0 * endurance


def compute_max_stamina(endurance: int) -> float:
    """Вычисляет максимальную бодрость.

    Args:
        endurance: Характеристика выносливости.

    Returns:
        Максимальная бодрость.

    Note:
        FR-2.2.12: max_stamina = 100 + 10 * endurance
    """
    return 100.0 + 10.0 * endurance


def compute_stamina_regen_rate(endurance: int) -> float:
    """Вычисляет скорость восстановления бодрости.

    Args:
        endurance: Характеристика выносливости.

    Returns:
        Скорость восстановления бодрости в единицах/секунду.

    Note:
        FR-2.2.13: stamina_regen_rate = 1 + endurance * 0.1 (в секунду)
    """
    return 1.0 + endurance * 0.1


def compute_max_psi_health(psi_endurance: int) -> float:
    """Вычисляет максимальное пси-здоровье.

    Args:
        psi_endurance: Характеристика пси-выносливости.

    Returns:
        Максимальное пси-здоровье.

    Note:
        FR-2.3.6: max_psi_health = 100 + 10 * psi_endurance
    """
    return 100.0 + 10.0 * psi_endurance


def compute_melee_damage(strength: int) -> float:
    """Вычисляет урон в ближнем бою.

    Args:
        strength: Характеристика силы.

    Returns:
        Базовый урон в ближнем бою.

    Note:
        FR-2.3.13: melee_damage = 10 + strength * 2
    """
    return 10.0 + strength * 2.0


def compute_accuracy(agility: int) -> float:
    """Вычисляет точность стрельбы.

    Args:
        agility: Характеристика ловкости.

    Returns:
        Точность стрельбы (процент).

    Note:
        FR-2.3.14: accuracy = 50 + agility * 3
    """
    return 50.0 + agility * 3.0


def compute_view_range(perception: int) -> float:
    """Вычисляет дальность обзора.

    Args:
        perception: Характеристика восприятия.

    Returns:
        Дальность обзора в узлах.

    Note:
        FR-2.3.16: view_range = 10 + perception * 2
    """
    return 10.0 + perception * 2.0


def compute_rank_title(rank_points: int) -> str:
    """Вычисляет звание сталкера по очкам ранга.

    Args:
        rank_points: Очки ранга.

    Returns:
        Название звания.

    Note:
        FR-2.3.19: Новичок (0-200), Опытный (201-500),
        Ветеран (501-1000), Мастер (1001-1500), Легенда (1501+)
    """
    if rank_points <= 200:
        return "Новичок"
    elif rank_points <= 500:
        return "Опытный"
    elif rank_points <= 1000:
        return "Ветеран"
    elif rank_points <= 1500:
        return "Мастер"
    else:
        return "Легенда Зоны"


def compute_height_view_bonus(base_range: float, height: float) -> float:
    """Вычисляет бонус к дальности обзора от высоты.

    Args:
        base_range: Базовая дальность обзора.
        height: Высота над уровнем моря (в метрах).

    Returns:
        Модифицированная дальность обзора.

    Note:
        FR-2.5.1: view_range = base_range * sqrt(1 + max(height, 0) / 10)
    """
    return base_range * math.sqrt(1.0 + max(height, 0.0) / 10.0)


def compute_explosion_reduction(base_power: float, depth: float) -> float:
    """Вычисляет снижение мощности взрыва от глубины укрытия.

    Args:
        base_power: Базовая мощность взрыва.
        depth: Глубина укрытия (в метрах, положительная = под землёй).

    Returns:
        Модифицированная мощность взрыва.

    Note:
        FR-2.5.2: power = base_power * exp(-abs(depth) / 5)
    """
    return base_power * math.exp(-abs(depth) / 5.0)
