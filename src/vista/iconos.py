"""Custom unit icons (infantry, motorcycle, helicopter) with optional PNG asset overrides."""

from __future__ import annotations

import math
from pathlib import Path

ASSETS_DIR = Path(__file__).resolve().parent / "assets"
_PNG_CACHE: dict[str, object] = {}


def _cargar_png(nombre: str, size: tuple[int, int]):
    """Loads and scales a PNG icon from vista/assets/ if available, caching the result."""
    import pygame

    clave = f"{nombre}:{size[0]}x{size[1]}"
    if clave in _PNG_CACHE:
        return _PNG_CACHE[clave]

    ruta = ASSETS_DIR / nombre
    if ruta.is_file():
        try:
            img = pygame.image.load(str(ruta)).convert_alpha()
            img = pygame.transform.smoothscale(img, size)
            _PNG_CACHE[clave] = img
            return img
        except Exception:
            pass

    _PNG_CACHE[clave] = None
    return None


def dibujar_icono_pie(surface, pos: tuple[int, int], detenido: bool = False):
    """Draws a recognizable infantry soldier icon (or assets/pie.png if provided)."""
    import pygame

    cx, cy = pos
    png = _cargar_png("pie.png", (26, 26))
    if png is not None:
        surface.blit(png, (cx - 13, cy - 13))
    else:
        # Soft tactical backing
        pygame.draw.circle(surface, (28, 72, 44), (cx, cy), 11)
        pygame.draw.circle(surface, (95, 235, 135), (cx, cy), 11, 2)
        # Shoulders / vest
        pygame.draw.ellipse(surface, (95, 235, 135), (cx - 7, cy - 1, 14, 9))
        # Helmet / head
        pygame.draw.circle(surface, (220, 250, 228), (cx, cy - 4), 4)
        # Diagonal rifle silhouette
        pygame.draw.line(surface, (240, 245, 240), (cx - 4, cy + 4), (cx + 8, cy - 7), 2)

    if detenido:
        pygame.draw.circle(surface, (235, 74, 74), (cx, cy), 13, 2)


def dibujar_icono_moto(surface, pos: tuple[int, int], angulo_rad: float = 0.0, detenido: bool = False):
    """Draws a directional motorcycle silhouette (or assets/moto.png if provided)."""
    import pygame

    cx, cy = pos
    deg = -math.degrees(angulo_rad)
    png = _cargar_png("moto.png", (32, 32))
    if png is not None:
        rot = pygame.transform.rotate(png, deg)
        surface.blit(rot, rot.get_rect(center=(cx, cy)))
    else:
        # Draw pointing right (0 rad), then rotate to travel direction
        canvas = pygame.Surface((38, 38), pygame.SRCALPHA)
        mid = 19
        # Headlight cone
        pygame.draw.polygon(
            canvas,
            (255, 235, 140, 75),
            [(mid + 11, mid), (mid + 18, mid - 5), (mid + 18, mid + 5)],
        )
        # Rear and front wheels
        pygame.draw.circle(canvas, (30, 34, 42), (mid - 8, mid + 3), 5)
        pygame.draw.circle(canvas, (210, 218, 228), (mid - 8, mid + 3), 5, 2)
        pygame.draw.circle(canvas, (30, 34, 42), (mid + 9, mid + 3), 5)
        pygame.draw.circle(canvas, (210, 218, 228), (mid + 9, mid + 3), 5, 2)
        # Motorcycle frame & fairing
        pygame.draw.line(canvas, (255, 175, 65), (mid - 8, mid + 3), (mid + 2, mid - 3), 3)
        pygame.draw.line(canvas, (255, 175, 65), (mid + 2, mid - 3), (mid + 9, mid + 3), 3)
        pygame.draw.line(canvas, (255, 215, 120), (mid + 4, mid - 6), (mid + 7, mid - 1), 2)
        # Rider torso & helmet
        pygame.draw.circle(canvas, (255, 230, 165), (mid - 1, mid - 7), 4)

        rot = pygame.transform.rotate(canvas, deg)
        surface.blit(rot, rot.get_rect(center=(cx, cy)))

    if detenido:
        pygame.draw.circle(surface, (235, 74, 74), (cx, cy), 15, 2)


def dibujar_icono_heli(
    surface,
    pos: tuple[int, int],
    angulo_rad: float = 0.0,
    en_vuelo: bool = True,
    sin_usos: bool = False,
):
    """Draws a top-down helicopter with animated rotor blades (or assets/heli.png if provided)."""
    import pygame

    cx, cy = pos
    deg = -math.degrees(angulo_rad)
    png = _cargar_png("heli.png", (38, 38))
    if png is not None:
        rot = pygame.transform.rotate(png, deg)
        surface.blit(rot, rot.get_rect(center=(cx, cy)))
        return

    color_cuerpo = (145, 152, 165) if sin_usos else (95, 210, 255)
    color_cabina = (190, 200, 212) if sin_usos else (215, 245, 255)

    canvas = pygame.Surface((46, 46), pygame.SRCALPHA)
    mid = 23

    # Landing skids
    pygame.draw.line(canvas, color_cuerpo, (mid - 4, mid - 8), (mid + 9, mid - 8), 2)
    pygame.draw.line(canvas, color_cuerpo, (mid - 4, mid + 8), (mid + 9, mid + 8), 2)
    # Tail boom and stabilizer
    pygame.draw.line(canvas, color_cuerpo, (mid - 4, mid), (mid - 16, mid), 3)
    pygame.draw.line(canvas, color_cuerpo, (mid - 16, mid - 5), (mid - 16, mid + 5), 2)
    # Main fuselage & cockpit
    pygame.draw.ellipse(canvas, (26, 48, 68), (mid - 6, mid - 6, 18, 12))
    pygame.draw.ellipse(canvas, color_cuerpo, (mid - 6, mid - 6, 18, 12), 2)
    pygame.draw.ellipse(canvas, color_cabina, (mid + 3, mid - 4, 7, 8))

    rot = pygame.transform.rotate(canvas, deg)
    surface.blit(rot, rot.get_rect(center=(cx, cy)))

    # Animated main rotor blades on top
    spin = (pygame.time.get_ticks() * 0.018) if en_vuelo else 0.78
    radio_aspa = 15 if en_vuelo else 11
    for offset in (0.0, math.pi / 2.0):
        ang = spin + offset
        dx = math.cos(ang) * radio_aspa
        dy = math.sin(ang) * radio_aspa
        pygame.draw.line(
            surface,
            (225, 245, 255) if not sin_usos else (160, 165, 175),
            (int(cx - dx), int(cy - dy)),
            (int(cx + dx), int(cy + dy)),
            2,
        )
    pygame.draw.circle(surface, (255, 255, 255), (cx, cy), 2)