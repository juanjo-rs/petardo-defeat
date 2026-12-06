"""Interactive dual-graph renderer (GM + GE) for Pygame."""

from __future__ import annotations

import math
from vista.iconos import dibujar_icono_heli, dibujar_icono_moto, dibujar_icono_pie
from vista.overlays import (
    dibujar_banner_alerta,
    dibujar_leyenda,
    dibujar_modal_fin,
    dibujar_tooltip,
    inspeccionar_elemento_en_cursor,
)
from vista.planificacion_anim import extraer_aristas_mst_ordenadas
from vista.tema import (
    COLOR_BASE,
    COLOR_CANDIDATO_OFF,
    COLOR_CONVOY,
    COLOR_ENTRADA,
    COLOR_FONDO,
    COLOR_GE_ARISTA,
    COLOR_GE_MST,
    COLOR_GM_ARISTA,
    COLOR_GM_RUTA_CONVOY,
    COLOR_GM_VIGILADA,
    COLOR_HELI,
    COLOR_HELIPUERTO,
    COLOR_INTERMEDIO_GE,
    COLOR_PREVIA_RUTA,
    COLOR_PUENTE_DANADO,
    COLOR_PUENTE_OK,
    COLOR_PUENTE_ROTO,
    COLOR_SALIDA,
    COLOR_SOLDADO_MOTO,
    COLOR_SOLDADO_PIE,
    COLOR_TEXTO,
    COLOR_TEXTO_SUAVE,
    COLOR_TORRE_ACTIVA,
    COLOR_VERTICE_GM,
    bounds_combinados,
    calcular_offsets_etiquetas,
    dibujar_linea_punteada,
    escala_mundo,
    mundo_a_pantalla,
)

ALCANCE_BASE_UNIDAD = {"infanteria": 5.0, "francotirador": 20.0, "artillero": 15.0}


def _extraer_aristas_ruta_convoy(convoy) -> set[tuple]:
    """Extracts vertex-id pairs on the convoy's current planned path and active edge."""
    pares: set[tuple] = set()
    arista_actual = getattr(convoy, "arista_actual", None)
    if arista_actual is not None:
        pares.add(tuple(sorted((str(arista_actual.vertice_inicio.id), str(arista_actual.vertice_fin.id)))))
    ruta = getattr(convoy, "ruta_actual", None) or []
    if len(ruta) >= 2 and hasattr(ruta[0], "id") and hasattr(ruta[0], "coordenadas"):
        for i in range(len(ruta) - 1):
            pares.add(tuple(sorted((str(ruta[i].id), str(ruta[i + 1].id)))))
    else:
        for item in ruta:
            if hasattr(item, "vertice_inicio") and hasattr(item, "vertice_fin"):
                pares.add(tuple(sorted((str(item.vertice_inicio.id), str(item.vertice_fin.id)))))
            elif isinstance(item, tuple) and len(item) >= 2 and hasattr(item[0], "id") and hasattr(item[1], "id"):
                pares.add(tuple(sorted((str(item[0].id), str(item[1].id)))))
    return pares


def obtener_vertice_ge_en_pos(sim, pos_mouse, area, radio_hit: int = 18):
    """Returns the closest GE vertex within radio_hit pixels of pos_mouse, or None."""
    bounds = bounds_combinados(sim)
    mx, my = pos_mouse
    mejor = None
    mejor_dist = radio_hit + 1.0
    for v in sim.grafo_ge.vertices:
        px, py = mundo_a_pantalla(*v.coordenadas, bounds, area)
        d = math.hypot(mx - px, my - py)
        if d <= radio_hit and d < mejor_dist:
            mejor = v
            mejor_dist = d
    return mejor


def _dibujar_desplazamientos(surface, sim, bounds, area, font_chica):
    """Draws soldiers moving on foot or by motorcycle along GE edges with distinct icons."""
    for desp in getattr(sim.grafo_ge, "desplazamientos", []):
        if getattr(desp, "estado", "") not in ("en_curso", "detenido"):
            continue
        angulo = 0.0
        if desp.en_tramo and desp.indice_tramo < len(desp.ruta):
            u, v, arista = desp.ruta[desp.indice_tramo]
            duracion = arista.tiempo_pie if desp.medio == "pie" else arista.tiempo_moto
            if duracion and duracion > 0:
                progreso = max(0.0, min(1.0, 1.0 - desp.tiempo_restante_tramo / duracion))
            else:
                progreso = 0.5
            x = u.coordenadas[0] + (v.coordenadas[0] - u.coordenadas[0]) * progreso
            y = u.coordenadas[1] + (v.coordenadas[1] - u.coordenadas[1]) * progreso
            p_u = mundo_a_pantalla(*u.coordenadas, bounds, area)
            p_v = mundo_a_pantalla(*v.coordenadas, bounds, area)
            angulo = math.atan2(p_v[1] - p_u[1], p_v[0] - p_u[0])
        else:
            x, y = desp.vertice_actual.coordenadas

        pos = mundo_a_pantalla(x, y, bounds, area)
        detenido = desp.estado == "detenido"
        if desp.medio == "moto":
            dibujar_icono_moto(surface, pos, angulo_rad=angulo, detenido=detenido)
            prefijo = "MOTO"
            col_tag = COLOR_SOLDADO_MOTO
        else:
            dibujar_icono_pie(surface, pos, detenido=detenido)
            prefijo = "PIE"
            col_tag = COLOR_SOLDADO_PIE

        tag = f"{prefijo} x{len(desp.soldados)}! DET" if detenido else f"{prefijo} x{len(desp.soldados)}"
        surface.blit(font_chica.render(tag, True, col_tag), (pos[0] + 13, pos[1] - 11))


def _dibujar_helicopteros(surface, sim, bounds, area, font_chica):
    """Draws helicopters with animated rotors, flight paths, surplus redirections, and return tags."""
    for h in getattr(sim.grafo_ge, "helicopteros", []):
        if h.en_vuelo and h.vertice_actual is not None and h.destino_actual is not None:
            x1, y1 = h.vertice_actual.coordenadas
            x2, y2 = h.destino_actual.coordenadas
            dist = math.hypot(x2 - x1, y2 - y1)
            duracion = dist / h.velocidad if h.velocidad > 0 else 0.0
            progreso = max(0.0, min(1.0, 1.0 - h.tiempo_restante_tramo / duracion)) if duracion > 0 else 1.0
            x = x1 + (x2 - x1) * progreso
            y = y1 + (y2 - y1) * progreso

            p1 = mundo_a_pantalla(x1, y1, bounds, area)
            p2 = mundo_a_pantalla(x2, y2, bounds, area)
            angulo = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
            dibujar_linea_punteada(surface, COLOR_HELI, p1, p2, grosor=2, paso=8)

            # Visualize surplus redirection or return-to-base if destination cannot hold all passengers
            abordo = len(getattr(h, "soldados_abordo", []))
            dest_torre = getattr(h.destino_actual, "torre", None)
            if dest_torre is not None and abordo > dest_torre.cupos_libres():
                otras = [
                    tv
                    for tv in sim.grafo_ge.torres
                    if tv is not h.destino_actual and getattr(tv, "torre", None) and tv.torre.cupos_libres() > 0
                ]
                if otras:
                    otras.sort(
                        key=lambda tv: (
                            math.hypot(tv.coordenadas[0] - x2, tv.coordenadas[1] - y2),
                            str(tv.id),
                        )
                    )
                    p3 = mundo_a_pantalla(*otras[0].coordenadas, bounds, area)
                    dibujar_linea_punteada(surface, (255, 195, 85), p2, p3, grosor=2, paso=6)
                elif getattr(sim.grafo_ge, "base", None) is not None:
                    p_base = mundo_a_pantalla(*sim.grafo_ge.base.coordenadas, bounds, area)
                    dibujar_linea_punteada(surface, COLOR_PUENTE_ROTO, p2, p_base, grosor=2, paso=6)

            pos = mundo_a_pantalla(x, y, bounds, area)
            dibujar_icono_heli(surface, pos, angulo_rad=angulo, en_vuelo=True, sin_usos=False)

            es_retorno = h.destino_actual is sim.grafo_ge.base and abordo > 0
            etiqueta = f"HELI {h.id} RETORNO ({abordo})" if es_retorno else f"HELI {h.id} ({abordo})"
            col_lbl = (255, 190, 95) if es_retorno else COLOR_HELI
            surface.blit(font_chica.render(etiqueta, True, col_lbl), (pos[0] + 16, pos[1] - 10))

        elif h.vertice_actual is not None:
            pos = mundo_a_pantalla(*h.vertice_actual.coordenadas, bounds, area)
            sin_usos = getattr(h, "usos_restantes", 0) <= 0
            dibujar_icono_heli(surface, (pos[0] - 16, pos[1] - 20), angulo_rad=0.0, en_vuelo=False, sin_usos=sin_usos)
            col_b = (150, 155, 165) if sin_usos else COLOR_HELI
            txt_b = f"[{h.id}:0u]" if sin_usos else f"[{h.id}:{h.usos_restantes}u]"
            surface.blit(font_chica.render(txt_b, True, col_b), (pos[0] + 2, pos[1] - 28))


def _dibujar_trazadores_ataque(surface, sim, bounds, area, coords_convoy):
    """Draws subtle firing lines from active towers whose stationed soldiers reach the convoy."""
    import pygame

    if coords_convoy is None or len(sim.convoy.unidades_vivas()) == 0:
        return
    cx, cy = coords_convoy
    p_convoy = mundo_a_pantalla(cx, cy, bounds, area)
    beta = getattr(sim, "beta", 0.0)
    pulso = int((sim.tiempo * 8) % 2) == 0

    for tv in sim.grafo_ge.torres:
        torre = getattr(tv, "torre", None)
        if torre is None or not torre.soldados:
            continue
        tx, ty = tv.coordenadas
        dist = math.hypot(cx - tx, cy - ty)
        altura = getattr(tv, "altura", 0.0)
        alcanza = False
        color_disparo = (120, 245, 165)
        for s in torre.soldados:
            r_base = getattr(s, "alcance_base", ALCANCE_BASE_UNIDAD.get(getattr(s, "unidad", ""), 5.0))
            r_ef = r_base * (1.0 + beta * altura)
            if dist <= r_ef + 1e-9:
                alcanza = True
                if getattr(s, "unidad", "") == "artillero":
                    color_disparo = (255, 185, 75)
                elif getattr(s, "unidad", "") == "francotirador":
                    color_disparo = (110, 225, 255)
        if alcanza:
            p_torre = mundo_a_pantalla(tx, ty, bounds, area)
            if pulso:
                pygame.draw.line(surface, color_disparo, p_torre, p_convoy, 2)
            else:
                dibujar_linea_punteada(surface, color_disparo, p_torre, p_convoy, grosor=1, paso=12)


def dibujar_sim(
    surface,
    sim,
    font,
    area=None,
    font_chica=None,
    mostrar_mst: bool = False,
    mostrar_radios: bool = True,
    mostrar_pesos: bool = False,
    mostrar_leyenda: bool = True,
    origen_sel=None,
    destino_sel=None,
    ruta_previa=None,
    modo_transporte: str = "pie",
    fase: str = "COMBATE",
    estado_anim: dict | None = None,
    alerta_texto: str = "",
    alerta_nivel: str = "info",
):
    """Draws the complete dual-graph simulation, overlays, tooltips, and banners."""
    import pygame

    if font_chica is None:
        font_chica = font
    w, h = surface.get_size()
    if area is None:
        area = (0, 0, w, h - 40)

    map_rect = pygame.Rect(*area)
    pygame.draw.rect(surface, COLOR_FONDO, map_rect)

    bounds = bounds_combinados(sim)
    scale = escala_mundo(bounds, area)
    offsets = calcular_offsets_etiquetas(sim, bounds, area)

    en_anim = bool(estado_anim and estado_anim.get("en_animacion"))
    torres_a_dibujar = estado_anim["torres_visibles"] if en_anim else sim.grafo_ge.torres
    escalas_radio = estado_anim.get("escala_radio", {}) if en_anim else {}

    # 1. Surveillance radii (Rv) around active towers
    if mostrar_radios:
        overlay = pygame.Surface((area[2], area[3]), pygame.SRCALPHA)
        for tv in torres_a_dibujar:
            radio_mundo = getattr(tv, "radio_vigilancia", getattr(tv, "radio", 0.0))
            if radio_mundo and radio_mundo > 0:
                factor = escalas_radio.get(tv.id, 1.0)
                px, py = mundo_a_pantalla(*tv.coordenadas, bounds, area)
                r_px = max(6, int(radio_mundo * scale * factor))
                cx, cy = px - area[0], py - area[1]
                pygame.draw.circle(overlay, (165, 110, 255, 36), (cx, cy), r_px)
                pygame.draw.circle(overlay, (185, 135, 255, 125), (cx, cy), r_px, 1)
        surface.blit(overlay, (area[0], area[1]))

    # 2. Lower graph GM corridors
    aristas_convoy = _extraer_aristas_ruta_convoy(sim.convoy) if not en_anim else set()
    if en_anim:
        corredores_vigilados = estado_anim.get("corredores_vigilados", set())
    else:
        corredores_vigilados = set(
            sim.grafo_ge.cobertura_total(list(sim.grafo_gm.obtener_aristas())).get("corredores_vigilados", [])
        )

    for arista in sim.grafo_gm.obtener_aristas():
        p1 = mundo_a_pantalla(*arista.vertice_inicio.coordenadas, bounds, area)
        p2 = mundo_a_pantalla(*arista.vertice_fin.coordenadas, bounds, area)
        par = tuple(sorted((str(arista.vertice_inicio.id), str(arista.vertice_fin.id))))
        if par in aristas_convoy:
            color, grosor = COLOR_GM_RUTA_CONVOY, 5
        elif arista.id in corredores_vigilados:
            color, grosor = COLOR_GM_VIGILADA, 4
        else:
            color, grosor = COLOR_GM_ARISTA, 3
        pygame.draw.line(surface, color, p1, p2, grosor)

        if mostrar_pesos:
            mx, my = (p1[0] + p2[0]) // 2, (p1[1] + p2[1]) // 2
            peligro = getattr(arista, "peligro", 0.0)
            t_base = getattr(arista, "tiempo_base", 0.0)
            w_din = t_base + getattr(sim, "alpha", 0.0) * peligro
            lbl = font_chica.render(f"W:{w_din:.1f} (P:{peligro:.0f})", True, (225, 232, 245))
            surface.blit(lbl, (mx - lbl.get_width() // 2, my - 15))

    # 3. Upper graph GE edges, MST (T_E), and dynamic bridges
    if en_anim:
        pares_mst = estado_anim.get("pares_mst", set())
    elif mostrar_mst:
        pares_mst = {tuple(sorted(p)) for p in extraer_aristas_mst_ordenadas(sim.grafo_ge)}
    else:
        pares_mst = set()

    for arista in sim.grafo_ge.obtener_aristas():
        p1 = mundo_a_pantalla(*arista.vertice_inicio.coordenadas, bounds, area)
        p2 = mundo_a_pantalla(*arista.vertice_fin.coordenadas, bounds, area)
        par = tuple(sorted((str(arista.vertice_inicio.id), str(arista.vertice_fin.id))))
        es_puente = getattr(arista, "es_puente", False)
        habilitado = getattr(arista, "habilitado", True)

        if not habilitado:
            dibujar_linea_punteada(surface, COLOR_PUENTE_ROTO, p1, p2, grosor=3, paso=8)
        else:
            if es_puente:
                desgastado = arista.resistencia_actual < arista.resistencia_max
                color = COLOR_PUENTE_DANADO if desgastado else COLOR_PUENTE_OK
                grosor = 4
            else:
                color, grosor = COLOR_GE_ARISTA, 2
            pygame.draw.line(surface, color, p1, p2, grosor)

        if par in pares_mst:
            pygame.draw.line(surface, COLOR_GE_MST, p1, p2, 3)

        if es_puente:
            mx, my = (p1[0] + p2[0]) // 2, (p1[1] + p2[1]) // 2
            if not habilitado:
                # Draw red X marker over collapsed bridge
                pygame.draw.line(surface, COLOR_PUENTE_ROTO, (mx - 6, my - 6), (mx + 6, my + 6), 2)
                pygame.draw.line(surface, COLOR_PUENTE_ROTO, (mx - 6, my + 6), (mx + 6, my - 6), 2)
                if getattr(arista, "en_reconstruccion", False):
                    txt = f"REC {arista.tiempo_restante_reconstruccion:.0f}s"
                    col_txt = (255, 200, 110)
                else:
                    txt = "PUENTE ROTO"
                    col_txt = COLOR_PUENTE_ROTO
            else:
                txt = f"Puente {arista.resistencia_actual}/{arista.resistencia_max}"
                col_txt = (150, 240, 180) if arista.resistencia_actual == arista.resistencia_max else COLOR_PUENTE_DANADO
            img = font_chica.render(txt, True, col_txt)
            surface.blit(img, (mx - img.get_width() // 2, my + 6))

    # 4. Planned dispatch route preview
    if not en_anim and origen_sel is not None and destino_sel is not None and origen_sel is not destino_sel:
        if modo_transporte == "helicoptero":
            p1 = mundo_a_pantalla(*origen_sel.coordenadas, bounds, area)
            p2 = mundo_a_pantalla(*destino_sel.coordenadas, bounds, area)
            dibujar_linea_punteada(surface, COLOR_PREVIA_RUTA, p1, p2, grosor=3, paso=10)
        elif ruta_previa:
            for tramo in ruta_previa:
                u, v = tramo[0], tramo[1]
                p1 = mundo_a_pantalla(*u.coordenadas, bounds, area)
                p2 = mundo_a_pantalla(*v.coordenadas, bounds, area)
                pygame.draw.line(surface, COLOR_PREVIA_RUTA, p1, p2, 3)

    # 5. Lower graph GM vertices
    for v in sim.grafo_gm.vertices:
        pos = mundo_a_pantalla(*v.coordenadas, bounds, area)
        color = COLOR_VERTICE_GM
        if getattr(v, "es_entrada", False):
            color = COLOR_ENTRADA
        if getattr(v, "es_salida", False):
            color = COLOR_SALIDA
        pygame.draw.circle(surface, color, pos, 7)
        pygame.draw.circle(surface, (20, 24, 32), pos, 7, 1)
        ox, oy = offsets.get(f"gm:{v.id}", (10, -12))
        surface.blit(font_chica.render(str(v.id), True, COLOR_TEXTO_SUAVE), (pos[0] + ox, pos[1] + oy))

    # 6. Upper graph GE vertices
    ids_torres_visibles = {tv.id: i + 1 for i, tv in enumerate(torres_a_dibujar)}
    for v in sim.grafo_ge.vertices:
        pos = mundo_a_pantalla(*v.coordenadas, bounds, area)
        tipo = getattr(v, "tipo_posicion", "")
        orden_torre = ids_torres_visibles.get(v.id)
        es_torre_activa = orden_torre is not None and getattr(v, "torre", None) is not None

        if tipo == "base":
            color, tam = COLOR_BASE, 9
        elif es_torre_activa:
            color, tam = COLOR_TORRE_ACTIVA, 9
        elif "helipuerto" in tipo:
            color, tam = COLOR_HELIPUERTO, 7
        elif "candidato" in tipo:
            color, tam = COLOR_CANDIDATO_OFF, 6
        else:
            color, tam = COLOR_INTERMEDIO_GE, 6

        rect = pygame.Rect(pos[0] - tam, pos[1] - tam, tam * 2, tam * 2)
        pygame.draw.rect(surface, color, rect, border_radius=3)
        pygame.draw.rect(surface, (15, 18, 24), rect, 1, border_radius=3)

        if not en_anim:
            if v is origen_sel:
                pygame.draw.circle(surface, COLOR_PREVIA_RUTA, pos, tam + 6, 2)
            if v is destino_sel:
                pygame.draw.circle(surface, COLOR_SOLDADO_PIE, pos, tam + 9, 2)

        etiqueta = str(v.id)
        if es_torre_activa:
            t = v.torre
            cap = len(t.soldados) + t.reservas + t.cupos_libres()
            extra = f"+{t.reservas}r" if t.reservas > 0 else ""
            etiqueta = f"#{orden_torre} {v.id} [{len(t.soldados)}{extra}/{cap}]"
        elif tipo == "base":
            n_base = len([s for s in getattr(v, "soldados_presentes", []) if not getattr(s, "en_transito", False)])
            etiqueta += f" ({n_base})"
        else:
            n_pres = len([s for s in getattr(v, "soldados_presentes", []) if not getattr(s, "en_transito", False)])
            if n_pres > 0:
                etiqueta += f" ({n_pres})"

        ox, oy = offsets.get(f"ge:{v.id}", (12, -8))
        surface.blit(font_chica.render(etiqueta, True, COLOR_TEXTO), (pos[0] + ox, pos[1] + oy))

    # 7. Moving troops, helicopters, attack tracers, and enemy convoy
    _dibujar_desplazamientos(surface, sim, bounds, area, font_chica)
    _dibujar_helicopteros(surface, sim, bounds, area, font_chica)

    coords = None
    if hasattr(sim.convoy, "posicion_actual"):
        coords = sim.convoy.posicion_actual()
    elif sim.convoy.vertice_actual is not None:
        coords = sim.convoy.vertice_actual.coordenadas

    if fase == "COMBATE" and sim.estado == "en_curso":
        _dibujar_trazadores_ataque(surface, sim, bounds, area, coords)

    vivas = sim.convoy.unidades_vivas()
    if coords is not None and len(vivas) > 0:
        pos = mundo_a_pantalla(coords[0], coords[1], bounds, area)
        pygame.draw.circle(surface, COLOR_CONVOY, pos, 11)
        pygame.draw.circle(surface, (255, 220, 220), pos, 11, 2)

        hp_actual = sum(max(0.0, u.resistencia_actual) for u in vivas)
        hp_max = sum(u.resistencia_max for u in sim.convoy.unidades) or 1.0
        ratio = max(0.0, min(1.0, hp_actual / hp_max))
        bar_w = 44
        bx, by = pos[0] - bar_w // 2, pos[1] - 22
        pygame.draw.rect(surface, (40, 20, 20), (bx, by, bar_w, 6))
        pygame.draw.rect(surface, (255, 85, 85), (bx, by, int(bar_w * ratio), 6))
        surface.blit(font_chica.render(f"x{len(vivas)}", True, (255, 220, 220)), (pos[0] + 13, pos[1] - 8))

    # 8. Legend, top alert banner, hover tooltip, and game-over modal
    if mostrar_leyenda:
        dibujar_leyenda(surface, area, font_chica)

    dibujar_banner_alerta(surface, area, font_chica, alerta_texto, alerta_nivel)

    mouse_pos = pygame.mouse.get_pos()
    tip_lineas = inspeccionar_elemento_en_cursor(sim, mouse_pos, bounds, area)
    dibujar_tooltip(surface, mouse_pos, tip_lineas, area, font_chica)

    dibujar_modal_fin(surface, sim, area, font, font_chica)