"""Shared visual theme, colors, geometry helpers, and reusable UI widgets."""

from __future__ import annotations

import math

PANEL_ANCHO = 395
BARRA_SUP_ALTO = 38
BARRA_INF_ALTO = 32

# Palette
COLOR_FONDO = (20, 24, 32)
COLOR_PANEL_BG = (26, 31, 42)
COLOR_BORDE = (62, 74, 96)

COLOR_GM_ARISTA = (110, 145, 200)
COLOR_GM_VIGILADA = (60, 210, 230)
COLOR_GM_RUTA_CONVOY = (255, 160, 40)

COLOR_GE_ARISTA = (90, 170, 110)
COLOR_GE_MST = (255, 220, 70)
COLOR_PUENTE_OK = (70, 220, 130)
COLOR_PUENTE_DANADO = (255, 190, 60)
COLOR_PUENTE_ROTO = (255, 70, 70)
COLOR_PREVIA_RUTA = (80, 240, 255)

COLOR_VERTICE_GM = (230, 235, 245)
COLOR_ENTRADA = (50, 170, 255)
COLOR_SALIDA = (255, 90, 55)

COLOR_BASE = (255, 215, 60)
COLOR_TORRE_ACTIVA = (190, 120, 255)
COLOR_CANDIDATO_OFF = (110, 115, 130)
COLOR_HELIPUERTO = (70, 220, 255)
COLOR_INTERMEDIO_GE = (140, 200, 150)

COLOR_CONVOY = (255, 45, 45)
COLOR_CHIP_GM = (40, 70, 120)
COLOR_CHIP_GE = (35, 90, 55)
COLOR_SOLDADO_PIE = (95, 235, 135)
COLOR_SOLDADO_MOTO = (255, 175, 65)
COLOR_HELI = (105, 215, 255)

COLOR_TEXTO = (234, 238, 244)
COLOR_TEXTO_SUAVE = (165, 178, 196)


def envolver_texto(texto: str, font, ancho_max: int) -> list[str]:
    """Wraps a string into lines that fit within ancho_max pixels."""
    palabras = texto.split()
    lineas: list[str] = []
    actual = ""
    for palabra in palabras:
        prueba = f"{actual} {palabra}".strip()
        if font.size(prueba)[0] <= ancho_max:
            actual = prueba
        else:
            if actual:
                lineas.append(actual)
            actual = palabra
    if actual:
        lineas.append(actual)
    return lineas


def dibujar_boton(
    surface,
    rect,
    texto: str,
    font_chica,
    activo: bool = False,
    habilitado: bool = True,
    color_base=(44, 54, 72),
):
    """Draws a rounded interactive button."""
    import pygame

    if not habilitado:
        bg, borde, fg = (34, 38, 46), (52, 58, 68), (105, 114, 126)
    elif activo:
        bg, borde, fg = (56, 112, 168), (125, 200, 255), (248, 252, 255)
    else:
        bg, borde, fg = color_base, (78, 92, 114), (234, 240, 248)
    pygame.draw.rect(surface, bg, rect, border_radius=5)
    pygame.draw.rect(surface, borde, rect, 1, border_radius=5)
    img = font_chica.render(texto, True, fg)
    surface.blit(img, (rect.centerx - img.get_width() // 2, rect.centery - img.get_height() // 2))


def bounds_combinados(sim) -> tuple[float, float, float, float]:
    """Computes combined world bounding box across GM and GE vertices."""
    verts = list(sim.grafo_gm.vertices) + list(sim.grafo_ge.vertices)
    xs = [v.coordenadas[0] for v in verts]
    ys = [v.coordenadas[1] for v in verts]
    return min(xs), max(xs), min(ys), max(ys)


def calcular_transformacion(bounds, area, margen: int = 56):
    """Computes aspect-preserving scale and screen offsets for world coordinates."""
    min_x, max_x, min_y, max_y = bounds
    left, top, width, height = area
    span_x = max(max_x - min_x, 1e-6)
    span_y = max(max_y - min_y, 1e-6)
    usable_w = max(width - 2 * margen, 1)
    usable_h = max(height - 2 * margen, 1)
    scale = min(usable_w / span_x, usable_h / span_y)
    pad_x = left + (width - span_x * scale) / 2.0
    pad_y = top + (height - span_y * scale) / 2.0
    return min_x, min_y, max_y, scale, pad_x, pad_y


def mundo_a_pantalla(x: float, y: float, bounds, area) -> tuple[int, int]:
    """Converts world (x, y) coordinates to screen pixel coordinates."""
    min_x, _min_y, max_y, scale, pad_x, pad_y = calcular_transformacion(bounds, area)
    sx = pad_x + (x - min_x) * scale
    sy = pad_y + (max_y - y) * scale
    return int(sx), int(sy)


def escala_mundo(bounds, area) -> float:
    """Returns pixels-per-world-unit scale factor."""
    return calcular_transformacion(bounds, area)[3]


def offset_perpendicular(p1, p2, pixeles: float = 5.0) -> tuple[tuple[int, int], tuple[int, int]]:
    """Shifts a segment sideways so overlapping GM/GE edges stay readable."""
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    dist = math.hypot(dx, dy) or 1.0
    ox = -dy / dist * pixeles
    oy = dx / dist * pixeles
    return (int(p1[0] + ox), int(p1[1] + oy)), (int(p2[0] + ox), int(p2[1] + oy))


def dibujar_etiqueta(surface, texto: str, pos, font, color_fg, color_bg=(12, 16, 24), pad: int = 3):
    """Draws a high-contrast label chip next to a map marker."""
    import pygame

    img = font.render(texto, True, color_fg)
    rect = pygame.Rect(pos[0], pos[1], img.get_width() + pad * 2, img.get_height() + pad * 2)
    fondo = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
    fondo.fill((*color_bg, 200))
    surface.blit(fondo, rect.topleft)
    pygame.draw.rect(surface, (80, 95, 120), rect, 1, border_radius=3)
    surface.blit(img, (rect.x + pad, rect.y + pad))
    return rect


def dibujar_linea_punteada(surface, color, p1, p2, grosor: int = 2, paso: int = 10):
    """Draws a dashed line segment between two screen points."""
    import pygame

    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    dist = math.hypot(dx, dy)
    if dist < 1:
        return
    segmentos = max(1, int(dist // paso))
    for i in range(0, segmentos, 2):
        t0 = i / segmentos
        t1 = min(1.0, (i + 1) / segmentos)
        a = (int(p1[0] + dx * t0), int(p1[1] + dy * t0))
        b = (int(p1[0] + dx * t1), int(p1[1] + dy * t1))
        pygame.draw.line(surface, color, a, b, grosor)


def distancia_punto_segmento(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
    """Computes shortest Euclidean distance in pixels from (px, py) to segment (x1,y1)-(x2,y2)."""
    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy
    if l2 == 0:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
    proj_x = x1 + t * dx
    proj_y = y1 + t * dy
    return math.hypot(px - proj_x, py - proj_y)


def calcular_offsets_etiquetas(sim, bounds, area) -> dict[str, tuple[int, int]]:
    """Computes non-overlapping label offsets for GE and GM vertices that sit close together."""
    pos_ge = {v.id: mundo_a_pantalla(*v.coordenadas, bounds, area) for v in sim.grafo_ge.vertices}
    pos_gm = {v.id: mundo_a_pantalla(*v.coordenadas, bounds, area) for v in sim.grafo_gm.vertices}

    offsets: dict[str, tuple[int, int]] = {}
    for gid, (gx, gy) in pos_ge.items():
        cerca_gm = any(math.hypot(gx - mx, gy - my) < 42 for mx, my in pos_gm.values())
        offsets[f"ge:{gid}"] = (12, -22) if cerca_gm else (12, -8)

    for mid, (mx, my) in pos_gm.items():
        cerca_ge = any(math.hypot(mx - gx, my - gy) < 42 for gx, gy in pos_ge.values())
        offsets[f"gm:{mid}"] = (10, 10) if cerca_ge else (10, -12)

    return offsets