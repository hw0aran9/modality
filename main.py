"""
Modality — Zone Simulator.

Точка входа приложения.
"""

import sys


def main() -> int:
    """Точка входа приложения."""
    if len(sys.argv) > 1 and sys.argv[1] == "--phase1":
        from examples.demo_phase1 import main as demo_phase1
        return demo_phase1()
    
    # По умолчанию — запуск визуализации (Фаза 2)
    from examples.demo_phase2 import main as demo_phase2
    return demo_phase2()


if __name__ == "__main__":
    raise SystemExit(main())
