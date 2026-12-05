"""Interactive dual-graph renderer (GM + GE) for Pygame."""

from __future__ import annotations

import math

COLOR_FONDO = (20, 24, 32)
COLOR_GM_ARISTA = (82, 102, 134)
COLOR_GM_VIGILADA = (72, 154, 178)
COLOR_GM_RUTA_CONVOY = (255, 145, 55)
COLOR_GE_ARISTA = (66, 120, 88)
COLOR_GE_MST = (242, 206, 78)
COLOR_PUENTE_OK = (188, 128, 72)
COLOR_PUENTE_ROTO = (225, 72, 72)
COLOR_PREVIA_RUTA = (80, 225, 255)

COLOR_VERTICE_GM = (210, 216, 228)
COLOR_ENTRADA = (72, 178, 255)
COLOR_SALIDA = (255, 112, 76)
COLOR_BASE = (255, 210, 70)
COLOR_TORRE_ACTIVA = (176, 116, 255)
COLOR_CANDIDATO_OFF = (92, 98, 112)
COLOR_INTERMEDIO_GE = (126, 172, 138)

COLOR_CONVOY = (255, 58, 58)
COLOR_SOLDADO_PIE = (95, 235, 135)
COLOR_SOLDADO_MOTO = (255, 225, 85)
COLOR_HELI = (105, 210, 255)
COLOR_TEXTO = (232, 236, 242)
COLOR_TEXTO_SUAVE = (165, 178, 196)


def _bounds(vertices):
    xs = [v.coordenadas[0] for v in vertices]
    ys = [v.coordenadas[1] for v in vertices]
    return min(xs), max(xs), min(ys), max(ys)


def _bounds_combinados(sim):
    verts = list(sim.grafo_gm.vertices) + list(sim.grafo_ge.vertices)
    return _bounds(verts)


def _calcular_transformacion(bounds, area, margen: int = 48):
    """Computes a uniform aspect-preserving scale and offsets for world-to-screen mapping."""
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


def mundo_a_pantalla(x, y, bounds, area):
    """Converts world coordinates to screen pixels while keeping aspect ratio intact."""
    min_x, _min_y, max_y, scale, pad_x, pad_y = _calcular_transformacion(bounds, area)
    sx = pad_x + (x - min_x) * scale
    sy = pad_y + (max_y - y) * scale
    return int(sx), int(sy)


def _escala_mundo(bounds, area) -> float:
    return _calcular_transformacion(bounds, area)[3]


def _dibujar_linea_punteada(surface, color, p1, p2, grosor=2, paso=10):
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


def _extraer_pares_mst(grafo_ge) -> set[tuple]:
    """Extracts undirected vertex-id pairs belonging to the computed MST (T_E)."""
    pares: set[tuple] = set()
    arbol = getattr(grafo_ge, "arbol_minimo", None)
    if not isinstance(arbol, dict):
        return pares

    for clave, valor in arbol.items():
        id_u = getattr(clave, "id", clave)
        if hasattr(valor, "id"):
            id_v = valor.id
            if id_u != id_v:
                pares.add(tuple(sorted((str(id_u), str(id_v)))))
        elif isinstance(valor, (list, tuple, set)):
            for item in valor:
                if hasattr(item, "vertice_inicio") and hasattr(item, "vertice_fin"):
                    a, b = str(item.vertice_inicio.id), str(item.vertice_fin.id)
                    pares.add(tuple(sorted((a, b))))
                elif isinstance(item, tuple) and len(item) >= 1 and hasattr(item[0], "id"):
                    pares.add(tuple(sorted((str(id_u), str(item[0].id)))))
                elif hasattr(item, "id"):
                    pares.add(tuple(sorted((str(id_u), str(item.id)))))
    return pares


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
    bounds = _bounds_combinados(sim)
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
    import pygame

    for desp in getattr(sim.grafo_ge, "desplazamientos", []):
        if getattr(desp, "estado", "") not in ("en_curso", "detenido"):
            continue
        if desp.en_tramo and desp.indice_tramo < len(desp.ruta):
            u, v, arista = desp.ruta[desp.indice_tramo]
            duracion = arista.tiempo_pie if desp.medio == "pie" else arista.tiempo_moto
            if duracion and duracion > 0:
                progreso = max(0.0, min(1.0, 1.0 - desp.tiempo_restante_tramo / duracion))
            else:
                progreso = 0.5
            x = u.coordenadas[0] + (v.coordenadas[0] - u.coordenadas[0]) * progreso
            y = u.coordenadas[1] + (v.coordenadas[1] - u.coordenadas[1]) * progreso
        else:
            x, y = desp.vertice_actual.coordenadas

        pos = mundo_a_pantalla(x, y, bounds, area)
        color = COLOR_SOLDADO_PIE if desp.medio == "pie" else COLOR_SOLDADO_MOTO
        if desp.medio == "moto":
            pts = [(pos[0], pos[1] - 8), (pos[0] + 8, pos[1]), (pos[0], pos[1] + 8), (pos[0] - 8, pos[1])]
            pygame.draw.polygon(surface, color, pts)
            if desp.estado == "detenido":
                pygame.draw.polygon(surface, COLOR_PUENTE_ROTO, pts, 2)
        else:
            pygame.draw.circle(surface, color, pos, 6)
            if desp.estado == "detenido":
                pygame.draw.circle(surface, COLOR_PUENTE_ROTO, pos, 8, 2)

        tag = f"{len(desp.soldados)}!" if desp.estado == "detenido" else str(len(desp.soldados))
        surface.blit(font_chica.render(tag, True, COLOR_TEXTO), (pos[0] + 7, pos[1] - 12))


def _dibujar_helicopteros(surface, sim, bounds, area, font_chica):
    import pygame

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
            _dibujar_linea_punteada(surface, COLOR_HELI, p1, p2, grosor=2, paso=8)
            pos = mundo_a_pantalla(x, y, bounds, area)
            pygame.draw.circle(surface, COLOR_HELI, pos, 9, 2)
            pygame.draw.line(surface, COLOR_HELI, (pos[0] - 7, pos[1] - 7), (pos[0] + 7, pos[1] + 7), 2)
            pygame.draw.line(surface, COLOR_HELI, (pos[0] - 7, pos[1] + 7), (pos[0] + 7, pos[1] - 7), 2)
            lbl = font_chica.render(f"{h.id}({len(h.soldados_abordo)})", True, COLOR_HELI)
            surface.blit(lbl, (pos[0] + 10, pos[1] - 10))
        elif h.vertice_actual is not None:
            pos = mundo_a_pantalla(*h.vertice_actual.coordenadas, bounds, area)
            badge = font_chica.render(f"[{h.id}:{h.usos_restantes}]", True, COLOR_HELI)
            surface.blit(badge, (pos[0] - 18, pos[1] - 26))


def dibujar_sim(
    surface,
    sim,
    font,
    area=None,
    font_chica=None,
    mostrar_mst: bool = False,
    mostrar_radios: bool = True,
    mostrar_pesos: bool = False,
    origen_sel=None,
    destino_sel=None,
    ruta_previa=None,
    modo_transporte: str = "pie",
    fase: str = "COMBATE",
):
    """Draws the complete dual-graph simulation inside the given map area."""
    import pygame

    if font_chica is None:
        font_chica = font

    w, h = surface.get_size()
    if area is None:
        area = (0, 0, w, h - 40)

    map_rect = pygame.Rect(*area)
    pygame.draw.rect(surface, COLOR_FONDO, map_rect)

    bounds = _bounds_combinados(sim)
    scale = _escala_mundo(bounds, area)

    # 1. Surveillance radii (Rv) around selected towers
    if mostrar_radios:
        overlay = pygame.Surface((area[2], area[3]), pygame.SRCALPHA)
        for tv in sim.grafo_ge.torres:
            radio_mundo = getattr(tv, "radio_vigilancia", getattr(tv, "radio", 0.0))
            if radio_mundo and radio_mundo > 0:
                px, py = mundo_a_pantalla(*tv.coordenadas, bounds, area)
                r_px = max(6, int(radio_mundo * scale))
                cx, cy = px - area[0], py - area[1]
                pygame.draw.circle(overlay, (165, 110, 255, 36), (cx, cy), r_px)
                pygame.draw.circle(overlay, (185, 135, 255, 115), (cx, cy), r_px, 1)
        surface.blit(overlay, (area[0], area[1]))

    # 2. Lower graph GM corridors
    aristas_convoy = _extraer_aristas_ruta_convoy(sim.convoy)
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
            lbl = font_chica.render(f"t:{t_base:.0f} P:{peligro:.0f}", True, (215, 224, 240))
            surface.blit(lbl, (mx - lbl.get_width() // 2, my - 14))

    # 3. Upper graph GE edges, MST (T_E), and dynamic bridges
    pares_mst = _extraer_pares_mst(sim.grafo_ge) if mostrar_mst else set()
    for arista in sim.grafo_ge.obtener_aristas():
        p1 = mundo_a_pantalla(*arista.vertice_inicio.coordenadas, bounds, area)
        p2 = mundo_a_pantalla(*arista.vertice_fin.coordenadas, bounds, area)
        par = tuple(sorted((str(arista.vertice_inicio.id), str(arista.vertice_fin.id))))
        es_puente = getattr(arista, "es_puente", False)
        habilitado = getattr(arista, "habilitado", True)

        if not habilitado:
            _dibujar_linea_punteada(surface, COLOR_PUENTE_ROTO, p1, p2, grosor=3, paso=8)
        else:
            color = COLOR_PUENTE_OK if es_puente else COLOR_GE_ARISTA
            grosor = 3 if es_puente else 2
            pygame.draw.line(surface, color, p1, p2, grosor)

        if par in pares_mst:
            pygame.draw.line(surface, COLOR_GE_MST, p1, p2, 3)

        if es_puente:
            mx, my = (p1[0] + p2[0]) // 2, (p1[1] + p2[1]) // 2
            if not habilitado:
                if getattr(arista, "en_reconstruccion", False):
                    txt = f"REC {arista.tiempo_restante_reconstruccion:.0f}s"
                else:
                    txt = "ROTO"
                col_txt = COLOR_PUENTE_ROTO
            else:
                txt = f"P:{arista.resistencia_actual}/{arista.resistencia_max}"
                col_txt = (245, 200, 140)
            img = font_chica.render(txt, True, col_txt)
            surface.blit(img, (mx - img.get_width() // 2, my + 4))

    # 4. Planned dispatch route preview
    if origen_sel is not None and destino_sel is not None and origen_sel is not destino_sel:
        if modo_transporte == "helicoptero":
            p1 = mundo_a_pantalla(*origen_sel.coordenadas, bounds, area)
            p2 = mundo_a_pantalla(*destino_sel.coordenadas, bounds, area)
            _dibujar_linea_punteada(surface, COLOR_PREVIA_RUTA, p1, p2, grosor=3, paso=10)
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
        surface.blit(font_chica.render(str(v.id), True, COLOR_TEXTO_SUAVE), (pos[0] + 9, pos[1] - 12))

    # 6. Upper graph GE vertices
    for v in sim.grafo_ge.vertices:
        pos = mundo_a_pantalla(*v.coordenadas, bounds, area)
        tipo = getattr(v, "tipo_posicion", "")
        es_torre_activa = getattr(v, "torre", None) is not None

        if tipo == "base":
            color, tam = COLOR_BASE, 9
        elif es_torre_activa:
            color, tam = COLOR_TORRE_ACTIVA, 9
        elif "candidato" in tipo:
            color, tam = COLOR_CANDIDATO_OFF, 6
        else:
            color, tam = COLOR_INTERMEDIO_GE, 6

        rect = pygame.Rect(pos[0] - tam, pos[1] - tam, tam * 2, tam * 2)
        pygame.draw.rect(surface, color, rect, border_radius=3)
        pygame.draw.rect(surface, (15, 18, 24), rect, 1, border_radius=3)

        if v is origen_sel:
            pygame.draw.circle(surface, COLOR_PREVIA_RUTA, pos, tam + 6, 2)
        if v is destino_sel:
            pygame.draw.circle(surface, COLOR_SOLDADO_PIE, pos, tam + 9, 2)

        etiqueta = str(v.id)
        if es_torre_activa:
            t = v.torre
            cap = len(t.soldados) + t.reservas + t.cupos_libres()
            extra = f"+{t.reservas}r" if t.reservas > 0 else ""
            etiqueta += f" [{len(t.soldados)}{extra}/{cap}]"
        elif tipo == "base":
            n_base = len(getattr(v, "soldados_presentes", []))
            etiqueta += f" ({n_base})"
        elif len(getattr(v, "soldados_presentes", [])) > 0:
            etiqueta += f" ({len(v.soldados_presentes)})"

        surface.blit(font_chica.render(etiqueta, True, COLOR_TEXTO), (pos[0] + tam + 5, pos[1] + 1))

    # 7. Moving troops, helicopters, and enemy convoy
    _dibujar_desplazamientos(surface, sim, bounds, area, font_chica)
    _dibujar_helicopteros(surface, sim, bounds, area, font_chica)

    coords = None
    if hasattr(sim.convoy, "posicion_actual"):
        coords = sim.convoy.posicion_actual()
    elif sim.convoy.vertice_actual is not None:
        coords = sim.convoy.vertice_actual.coordenadas

    vivas = sim.convoy.unidades_vivas()
    if coords is not None and len(vivas) > 0:
        pos = mundo_a_pantalla(coords[0], coords[1], bounds, area)
        pygame.draw.circle(surface, COLOR_CONVOY, pos, 11)
        pygame.draw.circle(surface, (255, 220, 220), pos, 11, 2)

        # Mini HP bar above convoy
        # Mini HP bar above convoy
        hp_actual = sum(max(0.0, u.resistencia_actual) for u in vivas)
        hp_max = sum(u.resistencia_max for u in sim.convoy.unidades) or 1.0
        ratio = max(0.0, min(1.0, hp_actual / hp_max))
        bar_w = 42
        bx, by = pos[0] - bar_w // 2, pos[1] - 22
        pygame.draw.rect(surface, (40, 20, 20), (bx, by, bar_w, 6))
        pygame.draw.rect(surface, (255, 85, 85), (bx, by, int(bar_w * ratio), 6))
        surface.blit(font_chica.render(f"x{len(vivas)}", True, (255, 220, 220)), (pos[0] + 13, pos[1] - 8))

    # 8. Subtle phase badge & legend on top-left of map
    badge_txt = (
        "FASE: PLANIFICACION (Inspeccion MST y Torres)  |  [ENTER] Iniciar combate"
        if fase == "PLANIFICACION"
        else f"COMBATE  |  t={sim.tiempo:.1f}s / {sim.tiempo_max:.0f}s  |  Clic izq: Origen  Clic der: Destino"
    )
    badge_color = (52, 74, 114) if fase == "PLANIFICACION" else (30, 38, 52)
    badge_rect = pygame.Rect(area[0] + 10, area[1] + 10, min(area[2] - 20, 690), 26)
    pygame.draw.rect(surface, badge_color, badge_rect, border_radius=5)
    pygame.draw.rect(surface, (90, 120, 160), badge_rect, 1, border_radius=5)
    surface.blit(font_chica.render(badge_txt, True, COLOR_TEXTO), (badge_rect.x + 10, badge_rect.y + 5))

    # 9. End-of-game overlay banner
    if sim.estado != "en_curso":
        titulos = {
            "victoria_eliminacion": ("VICTORIA POR ELIMINACION", (48, 138, 86)),
            "victoria_resistencia": ("VICTORIA POR RESISTENCIA", (52, 120, 164)),
            "derrota": ("DERROTA: EL CONVOY LLEGO A LA SALIDA", (175, 48, 52)),
        }
        titulo_fin, col_fin = titulos.get(sim.estado, (sim.estado.upper(), (90, 90, 110)))
        caja = pygame.Rect(area[0] + area[2] // 2 - 230, area[1] + area[3] // 2 - 55, 460, 110)
        pygame.draw.rect(surface, (18, 22, 30), caja, border_radius=10)
        pygame.draw.rect(surface, col_fin, caja, 3, border_radius=10)
        t_img = font.render(titulo_fin, True, COLOR_TEXTO)
        s_img = font_chica.render(
            f"Tiempo: {sim.tiempo:.1f}s  |  Enemigos vivos: {len(vivas)}  |  [R] Reiniciar  [M] Menu",
            True,
            COLOR_TEXTO_SUAVE,
        )
        surface.blit(t_img, (caja.centerx - t_img.get_width() // 2, caja.y + 24))
        surface.blit(s_img, (caja.centerx - s_img.get_width() // 2, caja.y + 64))