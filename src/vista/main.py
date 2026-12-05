"""Ventana Pygame: carga un escenario, dibuja y avanza el motor.

Uso desde la raiz del repo:
  python -m vista.main
  python -m vista.main escenario_demo.json
"""

from __future__ import annotations

import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent
ROOT = SRC.parent
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


def main(ruta_escenario: str | None = None):
    import pygame
    from modelos.simulacion import Simulacion
    from vista.mapa import dibujar_sim

    if ruta_escenario is None:
        ruta = ROOT / "escenario_demo.json"
    else:
        ruta = Path(ruta_escenario)
        if not ruta.is_absolute():
            ruta = ROOT / ruta

    sim = Simulacion.desde_json(str(ruta))

    pygame.init()
    screen = pygame.display.set_mode((960, 640))
    pygame.display.set_caption("Comandante P. Tardo")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("consolas", 18)

    pausado = False
    dt_juego = 0.25  # segundos de simulacion por frame a ~1x
    corriendo = True

    while corriendo:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                corriendo = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    corriendo = False
                elif event.key == pygame.K_SPACE:
                    pausado = not pausado

        if not pausado and sim.estado == "en_curso":
            sim.avanzar(dt_juego)

        dibujar_sim(screen, sim, font)
        pygame.display.flip()
        clock.tick(30)

    pygame.quit()


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else None
    main(arg)
