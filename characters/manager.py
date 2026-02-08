"""Менеджер персонажей симуляции."""
from characters.character import Character
from characters.stalker import Stalker
from characters.mutant import Mutant
from core.enums import MutantSpecies, CharacterState
from core.event_bus import EventBus
from core.events import CharacterMovedEvent, CharacterDiedEvent
from world.zone_map import ZoneMap
from world.pathfinding import Pathfinder


class CharacterManager:
    """Управляет всеми персонажами в симуляции."""

    def __init__(self, zone_map: ZoneMap, event_bus: EventBus) -> None:
        """Инициализирует менеджер персонажей.

        Args:
            zone_map: Карта зоны.
            event_bus: Шина событий для публикации событий персонажей.
        """
        self._zone_map = zone_map
        self._event_bus = event_bus
        self._characters: dict[int, Character] = {}
        self._next_id = 1

    def _get_next_id(self) -> int:
        """Генерирует следующий уникальный ID персонажа.

        Returns:
            Уникальный ID.
        """
        char_id = self._next_id
        self._next_id += 1
        return char_id

    def create_stalker(self, name: str, x: int, y: int,
                       strength: int = 5, endurance: int = 5, agility: int = 5,
                       karma: float = 0.0, intellect: int = 5,
                       psi_endurance: int = 5, luck: int = 5,
                       perception: int = 5) -> Stalker:
        """Создаёт нового сталкера.

        Args:
            name: Имя сталкера.
            x: Координата X.
            y: Координата Y.
            strength: Сила (по умолчанию 5).
            endurance: Выносливость (по умолчанию 5).
            agility: Ловкость (по умолчанию 5).
            karma: Карма (по умолчанию 0.0).
            intellect: Интеллект (по умолчанию 5).
            psi_endurance: Пси-выносливость (по умолчанию 5).
            luck: Удача (по умолчанию 5).
            perception: Восприятие (по умолчанию 5).

        Returns:
            Созданный сталкер.
        """
        char_id = self._get_next_id()
        stalker = Stalker(
            char_id=char_id, name=name,
            strength=strength, endurance=endurance, agility=agility,
            karma=karma, intellect=intellect, psi_endurance=psi_endurance,
            luck=luck, perception=perception,
            x=x, y=y
        )
        self._characters[char_id] = stalker
        return stalker

    def create_mutant(self, species: MutantSpecies, x: int, y: int,
                      name: str | None = None) -> Mutant:
        """Создаёт нового мутанта.

        Args:
            species: Вид мутанта.
            x: Координата X.
            y: Координата Y.
            name: Имя мутанта (если None, генерируется автоматически).

        Returns:
            Созданный мутант.
        """
        char_id = self._get_next_id()
        if name is None:
            name = f"{species.name.replace('_', ' ').title()} #{char_id}"
        mutant = Mutant(
            char_id=char_id, name=name,
            species=species, x=x, y=y
        )
        self._characters[char_id] = mutant
        return mutant

    def remove_character(self, char_id: int) -> None:
        """Удаляет персонажа.

        Args:
            char_id: ID персонажа для удаления.
        """
        self._characters.pop(char_id, None)

    def get_character(self, char_id: int) -> Character | None:
        """Получает персонажа по ID.

        Args:
            char_id: ID персонажа.

        Returns:
            Персонаж или None, если не найден.
        """
        return self._characters.get(char_id)

    def get_characters_at(self, x: int, y: int) -> list[Character]:
        """Получает всех живых персонажей в указанной позиции.

        Args:
            x: Координата X.
            y: Координата Y.

        Returns:
            Список персонажей в позиции.
        """
        return [c for c in self._characters.values() if c.x == x and c.y == y and c.is_alive]

    def get_characters_in_radius(self, cx: int, cy: int, radius: float) -> list[Character]:
        """Получает всех живых персонажей в радиусе от точки.

        Args:
            cx: Координата X центра.
            cy: Координата Y центра.
            radius: Радиус поиска.

        Returns:
            Список персонажей в радиусе.
        """
        r_sq = radius * radius
        result = []
        for c in self._characters.values():
            if not c.is_alive:
                continue
            dx = c.x - cx
            dy = c.y - cy
            if dx * dx + dy * dy <= r_sq:
                result.append(c)
        return result

    def get_all_characters(self) -> list[Character]:
        """Получает всех персонажей.

        Returns:
            Список всех персонажей.
        """
        return list(self._characters.values())

    def get_all_stalkers(self) -> list[Stalker]:
        """Получает всех сталкеров.

        Returns:
            Список всех сталкеров.
        """
        return [c for c in self._characters.values() if isinstance(c, Stalker)]

    def get_all_mutants(self) -> list[Mutant]:
        """Получает всех мутантов.

        Returns:
            Список всех мутантов.
        """
        return [c for c in self._characters.values() if isinstance(c, Mutant)]

    def update_all(self, delta_time: float, game_time: float = 0.0) -> None:
        """Обновляет всех персонажей за один тик.

        Args:
            delta_time: Время тика в секундах.
            game_time: Текущее игровое время.
        """
        for character in list(self._characters.values()):
            old_x, old_y = character.x, character.y
            was_alive = character.is_alive

            character.update(delta_time, game_time)

            # Публикуем события
            if character.x != old_x or character.y != old_y:
                self._event_bus.publish(CharacterMovedEvent(
                    timestamp=game_time, real_time=0.0,
                    character_id=character.id,
                    from_x=old_x, from_y=old_y,
                    to_x=character.x, to_y=character.y
                ))

            if was_alive and not character.is_alive:
                self._event_bus.publish(CharacterDiedEvent(
                    timestamp=game_time, real_time=0.0,
                    character_id=character.id,
                    cause="unknown"
                ))

    def move_character_to(self, char_id: int, target_x: int, target_y: int,
                          pathfinder: Pathfinder) -> bool:
        """Прокладывает маршрут и начинает движение персонажа.

        Args:
            char_id: ID персонажа.
            target_x: Целевая координата X.
            target_y: Целевая координата Y.
            pathfinder: Экземпляр поиска пути.

        Returns:
            True, если маршрут найден и установлен.
        """
        character = self.get_character(char_id)
        if character is None or not character.is_alive:
            return False

        result = pathfinder.find_path(character.x, character.y, target_x, target_y)
        if result.found:
            character.set_path(result.path)
            return True
        return False

    @property
    def character_count(self) -> int:
        """Общее количество персонажей.

        Returns:
            Количество персонажей.
        """
        return len(self._characters)

    @property
    def stalker_count(self) -> int:
        """Количество сталкеров.

        Returns:
            Количество сталкеров.
        """
        return len(self.get_all_stalkers())

    @property
    def mutant_count(self) -> int:
        """Количество мутантов.

        Returns:
            Количество мутантов.
        """
        return len(self.get_all_mutants())
