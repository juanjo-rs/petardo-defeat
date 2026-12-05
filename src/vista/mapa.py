"""Dibujo estatico/dinamico del escenario sobre una superficie pygame."""

from __future__ import annotations


COLOR_FONDO = (24, 28, 36)
COLOR_GM_ARISTA = (90, 110, 140)
COLOR_GE_ARISTA = (70, 130, 90)
COLOR_VERTICE = (220, 220, 230)
COLOR_ENTRADA = (80, 180, 255)
COLOR_SALIDA = (255, 120, 80)
COLOR_BASE = (255, 210, 70)
COLOR_TORRE = (180, 120, 255)
COLOR_CONVOY = (255, 60, 60)
COLOR_TEXTO = (230, 230, 235)


def _bounds(vertices):
    xs = [v.coordenadas[0] for v in vertices]
    ys = [v.coordenadas[1] for v in vertices]
    return min(xs), max(xs), min(ys), max(ys)


def mundo_a_pantalla(x, y, bounds, area):
    min_x, max_x, min_y, max_y = bounds
    left, top, width, height = area
    margen = 40
    span_x = max(max_x - min_x, 1e-6)
    span_y = max(max_y - min_y, 1e-6)
    sx = left + margen + (x - min_x) / span_x * (width - 2 * margen)
    # y crece hacia abajo en pantalla
    sy = top + height - margen - (y - min_y) / span_y * (height - 2 * margen)
    return int(sx), int(sy)


def _bounds_combinados(sim):
    verts = list(sim.grafo_gm.vertices) + list(sim.grafo_ge.vertices)
    return _bounds(verts)


def dibujar_sim(surface, sim, font):
    import pygame

    surface.fill(COLOR_FONDO)
    w, h = surface.get_size()
    area = (0, 0, w, h - 50)
    bounds = _bounds_combinados(sim)

    for arista in sim.grafo_gm.obtener_aristas():
        p1 = mundo_a_pantalla(*arista.vertice_inicio.coordenadas, bounds, area)
        p2 = mundo_a_pantalla(*arista.vertice_fin.coordenadas, bounds, area)
        pygame.draw.line(surface, COLOR_GM_ARISTA, p1, p2, 3)

    for arista in sim.grafo_ge.obtener_aristas():
        p1 = mundo_a_pantalla(*arista.vertice_inicio.coordenadas, bounds, area)
        p2 = mundo_a_pantalla(*arista.vertice_fin.coordenadas, bounds, area)
        color = (120, 80, 60) if getattr(arista, "es_puente", False) else COLOR_GE_ARISTA
        pygame.draw.line(surface, color, p1, p2, 2)

    for v in sim.grafo_gm.vertices:
        pos = mundo_a_pantalla(*v.coordenadas, bounds, area)
        color = COLOR_VERTICE
        if getattr(v, "es_entrada", False):
            color = COLOR_ENTRADA
        if getattr(v, "es_salida", False):
            color = COLOR_SALIDA
        pygame.draw.circle(surface, color, pos, 8)
        surface.blit(font.render(str(v.id), True, COLOR_TEXTO), (pos[0] + 10, pos[1] - 10))

    for v in sim.grafo_ge.vertices:
        pos = mundo_a_pantalla(*v.coordenadas, bounds, area)
        tipo = getattr(v, "tipo_posicion", "")
        color = COLOR_BASE if tipo == "base" else COLOR_TORRE if "candidato" in tipo else (140, 180, 140)
        pygame.draw.rect(surface, color, (pos[0] - 7, pos[1] - 7, 14, 14), border_radius=3)
        surface.blit(font.render(str(v.id), True, COLOR_TEXTO), (pos[0] + 10, pos[1] + 2))

    coords = None
    if hasattr(sim.convoy, "posicion_actual"):
        coords = sim.convoy.posicion_actual()
    elif sim.convoy.vertice_actual is not None:
        coords = sim.convoy.vertice_actual.coordenadas
    if coords is not None:
        pos = mundo_a_pantalla(coords[0], coords[1], bounds, area)
        pygame.draw.circle(surface, COLOR_CONVOY, pos, 10)

    disponible = sim.presupuesto.disponible if sim.presupuesto is not None else "-"
    hud = (
        f"t={sim.tiempo:.1f}/{sim.tiempo_max}  estado={sim.estado}  "
        f"presupuesto={disponible}  [ESPACIO]=pause  [ESC]=salir"
    )
    surface.blit(font.render(hud, True, COLOR_TEXTO), (12, h - 36))
