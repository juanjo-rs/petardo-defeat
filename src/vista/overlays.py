"""Map overlays: visual legend, hover tooltips, top alert banner, and game-over modal."""

from __future__ import annotations

import math
from vista.iconos import dibujar_icono_heli, dibujar_icono_moto, dibujar_icono_pie
from vista.tema import (
    COLOR_BASE,
    COLOR_CANDIDATO_OFF,
    COLOR_ENTRADA,
    COLOR_GE_MST,
    COLOR_GM_RUTA_CONVOY,
    COLOR_GM_VIGILADA,
    COLOR_HELI,
    COLOR_HELIPUERTO,
    COLOR_PUENTE_OK,
    COLOR_SALIDA,
    COLOR_SOLDADO_MOTO,
    COLOR_SOLDADO_PIE,
    COLOR_TEXTO,
    COLOR_TEXTO_SUAVE,
    COLOR_TORRE_ACTIVA,
    distancia_punto_segmento,
    envolver_texto,
    mundo_a_pantalla,
)


def dibujar_leyenda(surface, area, font_chica):
    """Draws a compact legend in the bottom-left corner of the map area."""
    import pygame

    ancho_caja = 284
    alto_caja = 236
    x0 = area[0] + 12
    y0 = area[1] + area[3] - alto_caja - 12

    panel = pygame.Surface((ancho_caja, alto_caja), pygame.SRCALPHA)
    panel.fill((16, 20, 28, 215))
    surface.blit(panel, (x0, y0))
    pygame.draw.rect(surface, (68, 82, 108), (x0, y0, ancho_caja, alto_caja), 1, border_radius=6)

    surface.blit(font_chica.render("LEYENDA TACTICA", True, (235, 240, 248)), (x0 + 10, y0 + 7))

    items = [
        ("rect", COLOR_BASE, "Base (GE)"),
        ("rect", COLOR_TORRE_ACTIVA, "Torre activa + Rv"),
        ("rect", COLOR_CANDIDATO_OFF, "Candidato inactivo"),
        ("rect", COLOR_HELIPUERTO, "Helipuerto / Transito"),
        ("line", COLOR_GE_MST, "Arbol Minimo (T_E)"),
        ("line", COLOR_PUENTE_OK, "Puente OK / Roto"),
        ("circle", COLOR_ENTRADA, "Entrada E / Salida S (GM)"),
        ("line", COLOR_GM_VIGILADA, "Corredor vigilado"),
        ("line", COLOR_GM_RUTA_CONVOY, "Ruta actual del convoy"),
        ("pie", COLOR_SOLDADO_PIE, "Soldado a pie (1 ud)"),
        ("moto", COLOR_SOLDADO_MOTO, "Motocicleta (1-2 uds)"),
        ("heli", COLOR_HELI, "Helicoptero (hasta 4 uds)"),
    ]

    y = y0 + 28
    for tipo, color, texto in items:
        es_icono_unidad = tipo in ("pie", "moto", "heli")
        cx = x0 + 22
        cy = y + (8 if es_icono_unidad else 6)

        if tipo == "rect":
            pygame.draw.rect(surface, color, (cx - 5, cy - 5, 10, 10), border_radius=2)
        elif tipo == "circle":
            pygame.draw.circle(surface, color, (cx - 3, cy), 5)
            pygame.draw.circle(surface, COLOR_SALIDA, (cx + 6, cy), 4)
        elif tipo == "line":
            pygame.draw.line(surface, color, (cx - 8, cy), (cx + 10, cy), 3)
        elif tipo == "pie":
            dibujar_icono_pie(surface, (cx, cy))
        elif tipo == "moto":
            dibujar_icono_moto(surface, (cx, cy), angulo_rad=0.0)
        elif tipo == "heli":
            dibujar_icono_heli(surface, (cx, cy), angulo_rad=0.0, en_vuelo=False)

        surface.blit(font_chica.render(texto, True, COLOR_TEXTO_SUAVE), (x0 + 44, y + (1 if es_icono_unidad else 0)))
        y += 20 if es_icono_unidad else 15


def inspeccionar_elemento_en_cursor(sim, pos_mouse, bounds, area) -> list[str]:
    """Returns descriptive lines for a floating tooltip when hovering over vertices, bridges, or corridors."""
    mx, my = pos_mouse
    if not (area[0] <= mx <= area[0] + area[2] and area[1] <= my <= area[1] + area[3]):
        return []

    # 1. Check GE vertices first
    for v in sim.grafo_ge.vertices:
        px, py = mundo_a_pantalla(*v.coordenadas, bounds, area)
        if math.hypot(mx - px, my - py) <= 16:
            lineas = [f"[GE] {v.id} ({v.tipo_posicion})"]
            lineas.append(f"Coord: ({v.coordenadas[0]:.1f}, {v.coordenadas[1]:.1f}) | Altura z={v.altura}")
            if getattr(v, "radio_vigilancia", 0) > 0:
                lineas.append(f"Radio vigilancia Rv: {v.radio_vigilancia:.1f}")
            if getattr(v, "torre", None) is not None:
                t = v.torre
                cap = len(t.soldados) + t.reservas + t.cupos_libres()
                lineas.append(f"TORRE ACTIVA | Ocupacion: {len(t.soldados)}/{cap} (Res: {t.reservas})")
                if t.soldados:
                    nombres = ", ".join(s.unidad[:3].upper() for s in t.soldados)
                    lineas.append(f"Guarnicion: {nombres}")
                else:
                    lineas.append("Guarnicion: vacia (clic der para enviar tropas)")
            elif "candidato" in getattr(v, "tipo_posicion", ""):
                lineas.append("Candidato no seleccionado (limite K o menor S(p))")
            presentes = [s for s in getattr(v, "soldados_presentes", []) if not getattr(s, "en_transito", False)]
            if presentes and getattr(v, "torre", None) is None:
                lineas.append(f"Soldados esperando: {len(presentes)}")
            return lineas

    # 2. Check GM vertices
    for v in sim.grafo_gm.vertices:
        px, py = mundo_a_pantalla(*v.coordenadas, bounds, area)
        if math.hypot(mx - px, my - py) <= 14:
            rol = "Entrada" if getattr(v, "es_entrada", False) else ("Salida" if getattr(v, "es_salida", False) else "Interseccion")
            return [
                f"[GM] {v.id} ({rol})",
                f"Coord: ({v.coordenadas[0]:.1f}, {v.coordenadas[1]:.1f})",
            ]

    # 3. Check GE bridges / edges
    for a in sim.grafo_ge.obtener_aristas():
        p1 = mundo_a_pantalla(*a.vertice_inicio.coordenadas, bounds, area)
        p2 = mundo_a_pantalla(*a.vertice_fin.coordenadas, bounds, area)
        if distancia_punto_segmento(mx, my, p1[0], p1[1], p2[0], p2[1]) <= 10:
            if getattr(a, "es_puente", False):
                estado = "HABILITADO" if a.habilitado else ("RECONSTRUYENDO" if getattr(a, "en_reconstruccion", False) else "ROTO")
                lineas = [
                    f"[Puente GE] {a.id} ({a.vertice_inicio.id} - {a.vertice_fin.id})",
                    f"Estado: {estado} | Resistencia: {a.resistencia_actual}/{a.resistencia_max}",
                    f"Tiempo pie: {a.tiempo_pie:.1f}s | moto: {a.tiempo_moto:.1f}s",
                ]
                if getattr(a, "en_reconstruccion", False):
                    lineas.append(f"Reconstruccion restante: {a.tiempo_restante_reconstruccion:.1f}s")
                return lineas
            return [
                f"[Camino GE] {a.id} ({a.vertice_inicio.id} - {a.vertice_fin.id})",
                f"Tiempo pie: {a.tiempo_pie:.1f}s | moto: {a.tiempo_moto:.1f}s",
            ]

    # 4. Check GM corridors
    for a in sim.grafo_gm.obtener_aristas():
        p1 = mundo_a_pantalla(*a.vertice_inicio.coordenadas, bounds, area)
        p2 = mundo_a_pantalla(*a.vertice_fin.coordenadas, bounds, area)
        if distancia_punto_segmento(mx, my, p1[0], p1[1], p2[0], p2[1]) <= 10:
            t_base = getattr(a, "tiempo_base", 0.0)
            peligro = getattr(a, "peligro", 0.0)
            alpha = getattr(sim, "alpha", 0.0)
            w_din = t_base + alpha * peligro
            return [
                f"[Corredor GM] {a.id} ({a.vertice_inicio.id} - {a.vertice_fin.id})",
                f"Long: {a.longitud:.1f} | Vel: {a.velocidad:.1f} | t(e)={t_base:.1f}s",
                f"Peligro P(e)={peligro:.1f} | Peso W(e)={w_din:.1f}s",
            ]

    return []


def dibujar_tooltip(surface, pos_mouse, lineas: list[str], area, font_chica):
    """Renders a floating tooltip box clamped inside the map viewport."""
    import pygame

    if not lineas:
        return
    pad = 8
    ancho = max(font_chica.size(l)[0] for l in lineas) + pad * 2
    alto = len(lineas) * 16 + pad * 2

    x = pos_mouse[0] + 14
    y = pos_mouse[1] + 14
    if x + ancho > area[0] + area[2] - 8:
        x = pos_mouse[0] - ancho - 10
    if y + alto > area[1] + area[3] - 8:
        y = pos_mouse[1] - alto - 10

    caja = pygame.Surface((ancho, alto), pygame.SRCALPHA)
    caja.fill((14, 18, 26, 238))
    surface.blit(caja, (x, y))
    pygame.draw.rect(surface, (110, 165, 235), (x, y, ancho, alto), 1, border_radius=5)

    for i, linea in enumerate(lineas):
        col = COLOR_TEXTO if i == 0 else COLOR_TEXTO_SUAVE
        surface.blit(font_chica.render(linea, True, col), (x + pad, y + pad + i * 16))


def dibujar_banner_alerta(surface, area, font_chica, mensaje: str, nivel: str = "info"):
    """Draws a prominent top alert/status banner inside the map area."""
    import pygame

    if not mensaje:
        return
    estilos = {
        "info": ((32, 48, 74), (95, 145, 215), (235, 242, 252)),
        "ok": ((28, 76, 54), (82, 205, 138), (232, 252, 240)),
        "warning": ((88, 62, 24), (242, 182, 68), (255, 242, 208)),
        "error": ((96, 30, 34), (238, 86, 86), (255, 222, 222)),
    }
    bg, borde, fg = estilos.get(nivel, estilos["info"])
    ancho_max = area[2] - 24
    lineas = envolver_texto(mensaje, font_chica, ancho_max - 24)[:2]
    alto = 12 + len(lineas) * 16
    rect = pygame.Rect(area[0] + 12, area[1] + 10, ancho_max, alto)

    pygame.draw.rect(surface, bg, rect, border_radius=6)
    pygame.draw.rect(surface, borde, rect, 2, border_radius=6)
    for i, linea in enumerate(lineas):
        surface.blit(font_chica.render(linea, True, fg), (rect.x + 12, rect.y + 6 + i * 16))


def dibujar_modal_fin(surface, sim, area, font, font_chica):
    """Draws the end-of-simulation victory/defeat summary card."""
    import pygame

    if sim.estado == "en_curso":
        return

    titulos = {
        "victoria_eliminacion": ("VICTORIA POR ELIMINACION", (48, 152, 94)),
        "victoria_resistencia": ("VICTORIA POR RESISTENCIA", (52, 128, 178)),
        "derrota": ("DERROTA: EL CONVOY LLEGO A LA SALIDA", (188, 52, 56)),
    }
    titulo_fin, col_fin = titulos.get(sim.estado, (sim.estado.upper(), (90, 90, 110)))
    vivas = sim.convoy.unidades_vivas()
    eliminadas = len(sim.convoy.unidades) - len(vivas)
    disp = sim.presupuesto.disponible if sim.presupuesto else 0

    caja = pygame.Rect(area[0] + area[2] // 2 - 250, area[1] + area[3] // 2 - 75, 500, 150)
    pygame.draw.rect(surface, (16, 20, 28), caja, border_radius=10)
    pygame.draw.rect(surface, col_fin, caja, 3, border_radius=10)

    t_img = font.render(titulo_fin, True, COLOR_TEXTO)
    r1 = font_chica.render(
        f"Tiempo: {sim.tiempo:.1f}s / {sim.tiempo_max:.0f}s  |  Enemigos abatidos: {eliminadas}/{len(sim.convoy.unidades)}",
        True,
        COLOR_TEXTO,
    )
    r2 = font_chica.render(
        f"Presupuesto restante: ${disp:.0f}  |  Torres activas: {len(sim.grafo_ge.torres)}",
        True,
        COLOR_TEXTO_SUAVE,
    )
    r3 = font_chica.render("Pulsa [R] para reiniciar escenario o [M] para volver al menu", True, (150, 215, 255))

    surface.blit(t_img, (caja.centerx - t_img.get_width() // 2, caja.y + 18))
    surface.blit(r1, (caja.centerx - r1.get_width() // 2, caja.y + 56))
    surface.blit(r2, (caja.centerx - r2.get_width() // 2, caja.y + 80))
    surface.blit(r3, (caja.centerx - r3.get_width() // 2, caja.y + 112))