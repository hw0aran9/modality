"""
Демонстрация Фазы 2: визуализация карты и персонажей.

Управление:
    WASD / Стрелки — перемещение камеры
    Колёсико мыши — зум
    ПКМ + перетаскивание — панорамирование
    ЛКМ — выбор персонажа
    I — инспектор персонажа
    C — центрировать на выбранном персонаже
    SPACE — пауза
    1/2/3/4 — скорость (1x/5x/10x/50x)
    ESC — выход
"""

from core.enums import MutantSpecies, TerrainType
from world.zone_map import ZoneMap
from ui.app import Application


def setup_terrain(zone_map: ZoneMap) -> None:
    """Заполнить карту разнообразным террейном."""
    # Базовый террейн — земля
    zone_map.terrain[:] = TerrainType.GROUND.value
    
    # Большое озеро в центре
    # Прямоугольник воды примерно 3500-4500 x 3500-4500
    zone_map.terrain[3500:4500, 3500:4500] = TerrainType.DEEP_WATER.value
    
    # Болото на юго-западе
    zone_map.terrain[5500:7000, 500:2000] = TerrainType.SWAMP.value
    
    # Лес на севере
    zone_map.terrain[200:800, 2000:6000] = TerrainType.FOREST.value
    
    # Кустарники на востоке
    zone_map.terrain[2000:3500, 5500:7500] = TerrainType.BUSHES.value
    
    # Асфальтовые дороги
    zone_map.terrain[3900:4100, :] = TerrainType.ASPHALT.value  # горизонтальная
    zone_map.terrain[:, 3900:4100] = TerrainType.ASPHALT.value  # вертикальная
    
    # Неглубокая вода на юго-востоке
    zone_map.terrain[6000:7500, 5500:7500] = TerrainType.SHALLOW_WATER.value
    
    # Земля (грунтовые дороги)
    zone_map.terrain[1900:2100, 1000:7000] = TerrainType.GROUND.value
    
    # Пересчитать проходимость
    zone_map.recompute_passability()


def setup_characters(app: Application) -> None:
    """Создать демонстрационных персонажей."""
    cm = app.character_manager
    
    # Сталкеры с разными характеристиками
    cm.create_stalker("Стрелок", 4000, 3000, strength=7, endurance=8, agility=6)
    cm.create_stalker("Волк", 4200, 3100, strength=6, endurance=7, agility=7)
    cm.create_stalker("Генерал Воронин", 2500, 6000, strength=8, endurance=9, agility=5, karma=50)
    cm.create_stalker("Лукаш", 5000, 1500, strength=5, endurance=6, agility=8, karma=-20)
    cm.create_stalker("Сахаров", 6500, 2500, strength=3, endurance=4, agility=3, intellect=10)
    cm.create_stalker("Череп", 1500, 5000, strength=7, endurance=6, agility=8, karma=-40)
    cm.create_stalker("Лейтенант Кузнецов", 3000, 2000, strength=8, endurance=8, agility=6)
    cm.create_stalker("Наёмник Хант", 6000, 5000, strength=9, endurance=7, agility=7)
    cm.create_stalker("Хранитель", 7000, 7000, strength=10, endurance=10, agility=5, psi_endurance=10)
    cm.create_stalker("Новичок", 4100, 3200, strength=3, endurance=3, agility=4)
    
    # Мутанты разных видов
    cm.create_mutant(MutantSpecies.BLIND_DOG, 3000, 4500, "Слепой пёс")
    cm.create_mutant(MutantSpecies.BLIND_DOG, 3050, 4520, "Слепой пёс-2")
    cm.create_mutant(MutantSpecies.BLIND_DOG, 3020, 4480, "Слепой пёс-3")
    cm.create_mutant(MutantSpecies.PSEUDODOG, 5500, 3000, "Псевдопёс")
    cm.create_mutant(MutantSpecies.BOAR, 1000, 3000, "Кабан")
    cm.create_mutant(MutantSpecies.FLESH, 2000, 4000, "Плоть")
    cm.create_mutant(MutantSpecies.ZOMBIE, 6500, 3500, "Зомби")
    cm.create_mutant(MutantSpecies.BLOODSUCKER, 5000, 5500, "Кровосос")
    cm.create_mutant(MutantSpecies.CONTROLLER, 7000, 4000, "Контролёр")
    cm.create_mutant(MutantSpecies.BURER, 1500, 6500, "Бюрер")
    cm.create_mutant(MutantSpecies.TUSHKANO, 6000, 6500, "Тушкано")
    cm.create_mutant(MutantSpecies.RAT, 4500, 4500, "Крыса")


def main() -> int:
    """Запуск демонстрации Фазы 2."""
    # Создать карту
    zone_map = ZoneMap()
    setup_terrain(zone_map)
    
    # Создать приложение
    app = Application(zone_map)
    
    # Создать персонажей
    setup_characters(app)
    
    # Стартовать симуляцию
    app.phase_manager.start_simulation()
    
    # Запустить
    print("Запуск демонстрации Фазы 2...")
    print("Управление: WASD/стрелки — камера, колёсико — зум, ЛКМ — выбор, I — инспектор, SPACE — пауза, ESC — выход")
    app.run()
    
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
