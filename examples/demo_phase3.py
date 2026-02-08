"""
Демонстрация Phase 3: Автономное поведение персонажей с AI.

Показывает:
- Систему целей (GoalTree) с приоритетами
- Автономное принятие решений (DecisionEngine)
- Поле зрения (FieldOfView) с модификаторами местности
- Логирование событий симуляции (SimLogger)
- Тиковую систему (TickManager)
- Фоновые задачи выживания (голод, сон, укрытие)
- Инспектор целей и просмотр логов

Управление:
- Стрелки / WASD: перемещение камеры
- Колесо мыши: зум
- ЛКМ на персонаже: открыть инспектор
- I: переключить инспектор
- L: переключить просмотр логов
- F11: полноэкранный режим (16:9 / 21:9)
- SPACE: пауза/возобновление
- +/-: изменить скорость времени
- ESC: выход
"""

from world.zone_map import ZoneMap
from world.terrain import TerrainGenerator
from world.anomaly import AnomalyManager
from world.location import LocationManager
from characters.manager import CharacterManager
from characters.stalker import Stalker
from characters.mutant import Mutant
from core.enums import MutantGenus, MutantSpecies, StalkerRank
from ui.app import Application


def create_demo_map() -> ZoneMap:
    """Создать демонстрационную карту с разнообразной местностью."""
    print("Генерация карты 256x256...")
    terrain_gen = TerrainGenerator(width=256, height=256, seed=42)
    zone_map = terrain_gen.generate()
    
    print("Добавление аномалий...")
    anomaly_mgr = AnomalyManager(zone_map)
    anomaly_mgr.spawn_random_anomalies(count=15, seed=42)
    
    print("Добавление локаций...")
    location_mgr = LocationManager(zone_map)
    # Бар в центре карты
    location_mgr.add_location(
        name="Бар '100 рентген'",
        center=(128, 128),
        radius=8,
        poi_types=["bar", "trader", "mechanic"]
    )
    # База на севере
    location_mgr.add_location(
        name="База 'Скадовск'",
        center=(128, 64),
        radius=10,
        poi_types=["base", "medic", "trader"]
    )
    # Заброшенная деревня на юге
    location_mgr.add_location(
        name="Деревня Затон",
        center=(128, 192),
        radius=12,
        poi_types=["shelter"]
    )
    
    return zone_map


def create_demo_characters(char_mgr: CharacterManager) -> None:
    """Создать демонстрационных персонажей с разными целями."""
    print("Создание персонажей...")
    
    # Сталкеры разных рангов
    stalker1 = Stalker(
        char_id=1,
        name="Меченый",
        rank=StalkerRank.VETERAN,
        position=(120, 120),
        faction="Одиночки"
    )
    char_mgr.add_character(stalker1)
    
    stalker2 = Stalker(
        char_id=2,
        name="Сидорович",
        rank=StalkerRank.MASTER,
        position=(128, 128),
        faction="Торговцы"
    )
    char_mgr.add_character(stalker2)
    
    stalker3 = Stalker(
        char_id=3,
        name="Новичок",
        rank=StalkerRank.ROOKIE,
        position=(100, 100),
        faction="Одиночки"
    )
    char_mgr.add_character(stalker3)
    
    # Мутанты разных видов
    mutant1 = Mutant(
        char_id=4,
        name="Плоть-1",
        genus=MutantGenus.FLESH,
        species=MutantSpecies.FLESH_COMMON,
        position=(150, 150)
    )
    char_mgr.add_character(mutant1)
    
    mutant2 = Mutant(
        char_id=5,
        name="Слепой пёс",
        genus=MutantGenus.DOG,
        species=MutantSpecies.DOG_BLIND,
        position=(180, 180)
    )
    char_mgr.add_character(mutant2)
    
    mutant3 = Mutant(
        char_id=6,
        name="Кабан",
        genus=MutantGenus.BOAR,
        species=MutantSpecies.BOAR_COMMON,
        position=(80, 80)
    )
    char_mgr.add_character(mutant3)
    
    print(f"Создано персонажей: {len(char_mgr.characters)}")
    print("  - Сталкеры: 3 (Ветеран, Мастер, Новичок)")
    print("  - Мутанты: 3 (Плоть, Слепой пёс, Кабан)")


def main() -> None:
    """Запустить демонстрацию Phase 3."""
    print("=" * 60)
    print("MODALITY - Phase 3 Demo")
    print("Автономное поведение персонажей с AI")
    print("=" * 60)
    print()
    
    # Создать карту и персонажей
    zone_map = create_demo_map()
    create_demo_characters(zone_map.character_manager)
    
    print()
    print("Запуск симуляции...")
    print()
    print("Возможности Phase 3:")
    print("  ✓ Система целей (GoalTree) с DAG структурой")
    print("  ✓ Приоритеты целей на основе состояния персонажа")
    print("  ✓ Автономное принятие решений (DecisionEngine)")
    print("  ✓ Поле зрения с модификаторами местности и высоты")
    print("  ✓ Фоновые задачи выживания (голод, сон, укрытие)")
    print("  ✓ Логирование событий с фильтрацией и троттлингом")
    print("  ✓ Тиковая система координации компонентов")
    print("  ✓ Инспектор целей персонажей")
    print("  ✓ Просмотр логов симуляции (клавиша L)")
    print("  ✓ Полноэкранный режим (F11) с поддержкой 16:9 и 21:9")
    print()
    print("Управление:")
    print("  Стрелки/WASD - перемещение камеры")
    print("  Колесо мыши - зум")
    print("  ЛКМ на персонаже - открыть инспектор")
    print("  I - переключить инспектор")
    print("  L - переключить просмотр логов")
    print("  F11 - полноэкранный режим")
    print("  SPACE - пауза/возобновление")
    print("  +/- - изменить скорость времени")
    print("  ESC - выход")
    print()
    print("Наблюдайте за автономным поведением персонажей:")
    print("  - Сталкеры будут исследовать, торговать, отдыхать")
    print("  - Мутанты будут охотиться, патрулировать, искать укрытие")
    print("  - Все персонажи реагируют на голод, усталость, опасность")
    print("  - Цели отображаются в инспекторе (ЛКМ на персонаже)")
    print("  - События записываются в лог (клавиша L)")
    print()
    
    # Запустить приложение
    app = Application(zone_map=zone_map)
    app.run()
    
    print()
    print("Демонстрация завершена.")


if __name__ == "__main__":
    main()
