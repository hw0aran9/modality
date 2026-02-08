"""Класс сталкера — человека-персонажа."""
from characters.character import Character
from characters import stats
from core.enums import CharacterState, DamageType


class Stalker(Character):
    """Сталкер — человек-персонаж (FR-2.3)."""

    def __init__(self, char_id: int, name: str,
                 strength: int, endurance: int, agility: int,
                 karma: float, intellect: int, psi_endurance: int,
                 luck: int, perception: int,
                 x: int, y: int) -> None:
        """Инициализирует сталкера.

        Args:
            char_id: Уникальный идентификатор.
            name: Имя сталкера.
            strength: Сила.
            endurance: Выносливость.
            agility: Ловкость.
            karma: Карма (-100..+100).
            intellect: Интеллект.
            psi_endurance: Пси-выносливость.
            luck: Удача.
            perception: Восприятие.
            x: Координата X.
            y: Координата Y.
        """
        # Дополнительные характеристики (FR-2.3.1-2.3.5)
        self.karma = max(-100.0, min(100.0, karma))
        self.intellect = intellect
        self.psi_endurance = psi_endurance
        self.luck = luck
        self.perception = perception

        # Дополнительные свойства (инициализируются в compute_properties)
        self.max_psi_health: float = 0.0
        self.current_psi_health: float = 0.0
        self.morale: float = 0.0  # -100..+100 (FR-2.3.7)
        self.armor: float = 0.0  # (FR-2.3.10)
        self.intoxication: float = 0.0  # (FR-2.3.11)
        self._intox_timer: float = 0.0
        self.melee_damage: float = 0.0
        self.accuracy: float = 0.0
        self.fire_range: float = 0.0
        self.view_range: float = 0.0
        self.reputation: float = 0.0  # (FR-2.3.17)
        self.rank_points: int = 0  # (FR-2.3.18)
        self.rank_title: str = ""
        self.faction_id: int = 0  # 0 = одиночка
        self.money: float = 0.0

        # Вызываем конструктор базового класса (он вызовет compute_properties)
        super().__init__(char_id, name, strength, endurance, agility, x, y)

        # Масса сталкера по умолчанию
        from config.settings import DEFAULT_STALKER_MASS
        self.mass_grams = DEFAULT_STALKER_MASS

    def compute_properties(self) -> None:
        """Пересчитывает свойства сталкера."""
        super().compute_properties()

        self.max_psi_health = stats.compute_max_psi_health(self.psi_endurance)
        if self.current_psi_health <= 0:
            self.current_psi_health = self.max_psi_health
        self.current_psi_health = min(self.current_psi_health, self.max_psi_health)

        self.melee_damage = stats.compute_melee_damage(self.strength)
        self.accuracy = stats.compute_accuracy(self.agility)
        self.view_range = stats.compute_view_range(self.perception)
        self.rank_title = stats.compute_rank_title(self.rank_points)

    def update(self, delta_time: float, game_time: float = 0.0) -> None:
        """Обновляет состояние сталкера.

        Args:
            delta_time: Время тика в секундах.
            game_time: Текущее игровое время.
        """
        super().update(delta_time, game_time)

        if not self.is_alive:
            return

        # Убывание интоксикации (FR-2.3.11): -1 каждые 60 секунд
        if self.intoxication > 0:
            self._intox_timer += delta_time
            if self._intox_timer >= 60.0:
                self.intoxication = max(0.0, self.intoxication - 1.0)
                self._intox_timer -= 60.0

        # Проверка пси-здоровья (FR-2.3.6)
        if self.current_psi_health <= 0 and self.is_alive:
            self.state = CharacterState.DEAD  # Сходит с ума

    def get_effective_speed(self) -> float:
        """Эффективная скорость сталкера с учётом интоксикации.

        Returns:
            Эффективная скорость в узлах/секунду.
        """
        speed = super().get_effective_speed()

        # Интоксикация снижает скорость (FR-2.3.11)
        if self.intoxication > 0:
            speed *= max(0.5, 1.0 - self.intoxication * 0.005)

        return max(0.1, speed)

    def to_dict(self) -> dict:
        """Сериализация сталкера.

        Returns:
            Словарь с данными сталкера.
        """
        data = super().to_dict()
        data.update({
            "karma": f"{self.karma:.1f}",
            "intellect": self.intellect,
            "psi_endurance": self.psi_endurance,
            "luck": self.luck,
            "perception": self.perception,
            "psi_health": f"{self.current_psi_health:.1f}/{self.max_psi_health:.1f}",
            "morale": f"{self.morale:.1f}",
            "armor": f"{self.armor:.1f}",
            "intoxication": f"{self.intoxication:.1f}",
            "melee_damage": f"{self.melee_damage:.1f}",
            "accuracy": f"{self.accuracy:.1f}",
            "view_range": f"{self.view_range:.1f}",
            "reputation": f"{self.reputation:.1f}",
            "rank": f"{self.rank_title} ({self.rank_points})",
            "faction_id": self.faction_id,
            "money": f"{self.money:.0f}",
        })
        return data
