"""Top control bar, right tactical panel (with helicopter edge-case cards), and bottom shortcut bar."""

from __future__ import annotations

from pathlib import Path
from vista.tema import (
    BARRA_INF_ALTO,
    BARRA_SUP_ALTO,
    COLOR_BORDE,
    COLOR_PANEL_BG,
    COLOR_TEXTO,
    COLOR_TEXTO_SUAVE,
    PANEL_ANCHO,
    dibujar_boton,
    envolver_texto,
)


def soldados_disponibles_en(vertice) -> list:
    """Returns stationary soldiers present at a GE vertex."""
    if vertice is None:
        return []
    return [s for s in getattr(vertice, "soldados_presentes", []) if not getattr(s, "en_transito", False)]


def helicoptero_en_vertice(sim, origen):
    """Returns any helicopter parked at origen (even if out of uses, so UI can show clear feedback)."""
    for h in getattr(sim.grafo_ge, "helicopteros", []):
        if not getattr(h, "en_vuelo", False) and getattr(h, "vertice_actual", None) is origen:
            return h
    return None


def dibujar_barra_superior(
    screen,
    font_chica,
    ruta: Path,
    fase: str,
    pausado: bool,
    velocidades: list[float],
    idx_vel: int,
    anim_activa: bool,
) -> dict:
    """Draws top bar with phase badge and clickable Pause / Speed / Replay / Restart buttons."""
    import pygame

    ancho, _alto = screen.get_size()
    barra = pygame.Rect(0, 0, ancho, BARRA_SUP_ALTO)
    pygame.draw.rect(screen, (16, 20, 28), barra)
    pygame.draw.line(screen, COLOR_BORDE, (0, BARRA_SUP_ALTO - 1), (ancho, BARRA_SUP_ALTO - 1), 1)

    botones = {}
    x = 12
    y_btn = 5
    h_btn = BARRA_SUP_ALTO - 10

    # Scenario & phase label
    fase_txt = "PLANIFICACION (MST)" if fase == "PLANIFICACION" else ("PAUSADO" if pausado else "COMBATE EN VIVO")
    col_fase = (242, 206, 78) if fase == "PLANIFICACION" else ((255, 165, 85) if pausado else (110, 232, 155))
    lbl = font_chica.render(f"{ruta.name}  |  {fase_txt}", True, col_fase)
    screen.blit(lbl, (x, 11))
    x += lbl.get_width() + 18

    if fase == "PLANIFICACION":
        r_anim = pygame.Rect(x, y_btn, 165, h_btn)
        txt_anim = "[ENTER] Saltar Anim" if anim_activa else "[P] Repetir Anim MST"
        dibujar_boton(screen, r_anim, txt_anim, font_chica, activo=anim_activa)
        botones["anim_mst"] = r_anim
        x += 173
    else:
        r_pausa = pygame.Rect(x, y_btn, 96, h_btn)
        dibujar_boton(
            screen,
            r_pausa,
            "REANUDAR" if pausado else "PAUSAR",
            font_chica,
            activo=pausado,
            color_base=(76, 62, 34) if pausado else (44, 54, 72),
        )
        botones["pausa"] = r_pausa
        x += 104

        for i, vel in enumerate(velocidades):
            r_v = pygame.Rect(x, y_btn, 46, h_btn)
            dibujar_boton(screen, r_v, f"{vel:g}x", font_chica, activo=(not pausado and i == idx_vel))
            botones[f"vel_{i}"] = r_v
            x += 50
        x += 6

    r_reiniciar = pygame.Rect(ancho - 134, y_btn, 122, h_btn)
    dibujar_boton(screen, r_reiniciar, "[R] Reiniciar", font_chica, color_base=(68, 48, 54))
    botones["reiniciar"] = r_reiniciar

    return botones


def dibujar_panel_lateral(
    screen,
    sim,
    font,
    font_chica,
    fase: str,
    origen_sel,
    destino_sel,
    modo_transporte: str,
    cantidad_enviar: int,
    tiempo_previo,
    texto_guia: str = "",
) -> dict:
    """Draws the right-hand command panel and returns clickable button rects."""
    import pygame

    ancho, alto = screen.get_size()
    x0 = ancho - PANEL_ANCHO
    panel_rect = pygame.Rect(x0, BARRA_SUP_ALTO, PANEL_ANCHO, alto - BARRA_SUP_ALTO - BARRA_INF_ALTO)
    pygame.draw.rect(screen, COLOR_PANEL_BG, panel_rect)
    pygame.draw.line(screen, COLOR_BORDE, (x0, BARRA_SUP_ALTO), (x0, alto - BARRA_INF_ALTO), 2)

    botones = {}
    y = BARRA_SUP_ALTO + 10
    pad = 14
    inner_w = PANEL_ANCHO - 2 * pad

    # 0. Coach box (next action in plain Spanish)
    if texto_guia:
        lineas_g = envolver_texto(texto_guia, font_chica, inner_w - 12)
        alto_g = 22 + 15 * len(lineas_g)
        caja = pygame.Rect(x0 + pad, y, inner_w, alto_g)
        pygame.draw.rect(screen, (255, 220, 80), caja, border_radius=6)
        pygame.draw.rect(screen, (60, 45, 0), caja, 2, border_radius=6)
        screen.blit(font_chica.render("SIGUIENTE PASO", True, (40, 30, 0)), (caja.x + 8, caja.y + 4))
        yy = caja.y + 20
        for linea in lineas_g:
            screen.blit(font_chica.render(linea, True, (25, 20, 0)), (caja.x + 8, yy))
            yy += 15
        y += alto_g + 8

    # 1. Tactical KPIs
    resumen_p = sim.presupuesto.resumen() if sim.presupuesto else {"disponible": 0, "reservado": 0, "gastado": 0}
    disp = resumen_p["disponible"]
    res = resumen_p["reservado"]
    gast = resumen_p["gastado"]
    cob = sim.grafo_ge.cobertura_total(list(sim.grafo_gm.obtener_aristas()))
    puentes_rotos = sum(
        1 for a in sim.grafo_ge.obtener_aristas() if getattr(a, "es_puente", False) and not getattr(a, "habilitado", True)
    )

    screen.blit(font.render("PANEL TACTICO", True, COLOR_TEXTO), (x0 + pad, y))
    y += 22
    screen.blit(
        font_chica.render(f"Presupuesto: ${disp:.0f}  (Res: ${res:.0f} | Gast: ${gast:.0f})", True, (130, 235, 160)),
        (x0 + pad, y),
    )
    y += 17
    screen.blit(
        font_chica.render(
            f"Torres: {len(sim.grafo_ge.torres)}/{sim.grafo_ge.cantidad_k}   "
            f"Cobertura: {cob['porcentaje']:.1f}% ({cob['cantidad_vigilados']}/{cob['total_corredores']})",
            True,
            (205, 185, 255),
        ),
        (x0 + pad, y),
    )
    y += 17
    vivas = sim.convoy.unidades_vivas()
    hp_total = sum(max(0.0, u.resistencia_actual) for u in vivas)
    screen.blit(
        font_chica.render(
            f"Convoy: {len(vivas)} uds (HP {hp_total:.0f}) | Reloj: {sim.tiempo:.1f}/{sim.tiempo_max:.0f}s",
            True,
            (255, 165, 145),
        ),
        (x0 + pad, y),
    )
    y += 17
    col_pers = (245, 195, 110) if puentes_rotos > 0 else COLOR_TEXTO_SUAVE
    screen.blit(
        font_chica.render(
            f"Personal puentes: {sim.grafo_ge.personal_disponible} disp. | Puentes caidos: {puentes_rotos}",
            True,
            col_pers,
        ),
        (x0 + pad, y),
    )
    y += 21

    if fase == "PLANIFICACION":
        rect_iniciar = pygame.Rect(x0 + pad, y, inner_w, 32)
        dibujar_boton(
            screen,
            rect_iniciar,
            "[ENTER] INICIAR COMBATE",
            font_chica,
            color_base=(40, 128, 82),
        )
        botones["iniciar"] = rect_iniciar
        y += 38

    pygame.draw.line(screen, (52, 62, 80), (x0 + pad, y), (ancho - pad, y), 1)
    y += 7

    # 2. Soldier recruitment
    screen.blit(font_chica.render("COMPRAR SOLDADOS (en Base):", True, (190, 204, 224)), (x0 + pad, y))
    y += 18
    btn_w = (inner_w - 12) // 3
    specs_compra = [
        ("infanteria", "[1] Inf $100", 100),
        ("francotirador", "[2] Fra $300", 300),
        ("artillero", "[3] Art $500", 500),
    ]
    for i, (tipo, label, costo) in enumerate(specs_compra):
        r = pygame.Rect(x0 + pad + i * (btn_w + 6), y, btn_w, 28)
        puede = sim.estado == "en_curso" and sim.presupuesto is not None and sim.presupuesto.puede_gastar(costo)
        dibujar_boton(screen, r, label, font_chica, habilitado=puede)
        botones[f"buy_{tipo}"] = r
    y += 34

    pygame.draw.line(screen, (52, 62, 80), (x0 + pad, y), (ancho - pad, y), 1)
    y += 7

    # 3. Troop dispatch
    screen.blit(font_chica.render("DESPACHO (Clic Izq: Orig | Der: Dest):", True, (190, 204, 224)), (x0 + pad, y))
    y += 18
    modos = [("pie", "[A] Pie (1)"), ("moto", "[S] Moto (1-2)"), ("helicoptero", "[H] Heli (1-4)")]
    for i, (m, label) in enumerate(modos):
        r = pygame.Rect(x0 + pad + i * (btn_w + 6), y, btn_w, 26)
        dibujar_boton(screen, r, label, font_chica, activo=(modo_transporte == m))
        botones[f"modo_{m}"] = r
    y += 31

    soldados_orig = soldados_disponibles_en(origen_sel)
    orig_txt = origen_sel.id if origen_sel else "-"
    dest_txt = destino_sel.id if destino_sel else "-"
    eta_txt = f"{tiempo_previo:.1f}s" if tiempo_previo is not None else "sin ruta"
    screen.blit(
        font_chica.render(f"Ruta: {orig_txt} -> {dest_txt}   ETA: {eta_txt}", True, (145, 225, 255)),
        (x0 + pad, y),
    )
    y += 16
    screen.blit(
        font_chica.render(f"Tropas listas en {orig_txt}: {len(soldados_orig)}", True, (210, 218, 230)),
        (x0 + pad, y),
    )
    y += 18

    r_menos = pygame.Rect(x0 + pad, y, 30, 28)
    r_mas = pygame.Rect(x0 + pad + 94, y, 30, 28)
    r_enviar = pygame.Rect(x0 + pad + 132, y, inner_w - 132, 28)
    dibujar_boton(screen, r_menos, "-", font_chica)
    dibujar_boton(screen, r_mas, "+", font_chica)
    screen.blit(font_chica.render(f"Cant: {cantidad_enviar}", True, COLOR_TEXTO), (x0 + pad + 38, y + 6))

    puede_enviar = (
        sim.estado == "en_curso"
        and origen_sel is not None
        and destino_sel is not None
        and origen_sel is not destino_sel
        and len(soldados_orig) >= cantidad_enviar
        and cantidad_enviar >= 1
    )
    dibujar_boton(
        screen,
        r_enviar,
        "[D] ENVIAR ORDEN",
        font_chica,
        habilitado=puede_enviar,
        color_base=(46, 112, 138),
    )
    botones["cant_menos"] = r_menos
    botones["cant_mas"] = r_mas
    botones["enviar"] = r_enviar
    y += 34

    # 4. Helicopter fleet cards (explicitly exposing uses, cost, flight status, and edge cases)
    pygame.draw.line(screen, (52, 62, 80), (x0 + pad, y), (ancho - pad, y), 1)
    y += 6
    screen.blit(font_chica.render("FLOTA AEREA (HELICOPTEROS):", True, (135, 215, 255)), (x0 + pad, y))
    y += 18

    helis = getattr(sim.grafo_ge, "helicopteros", [])
    if not helis:
        screen.blit(font_chica.render("Sin helicopteros en este escenario.", True, COLOR_TEXTO_SUAVE), (x0 + pad, y))
        y += 18
    else:
        for h in helis:
            card_h = 34
            card = pygame.Rect(x0 + pad, y, inner_w, card_h)
            sin_usos = getattr(h, "usos_restantes", 0) <= 0
            sin_plata = disp < getattr(h, "costo", 0)
            en_vuelo = getattr(h, "en_vuelo", False)

            bg_card = (34, 34, 42) if sin_usos else ((34, 54, 72) if en_vuelo else (32, 40, 54))
            borde_card = (165, 70, 70) if sin_usos else ((95, 200, 255) if en_vuelo else (62, 76, 98))
            pygame.draw.rect(screen, bg_card, card, border_radius=4)
            pygame.draw.rect(screen, borde_card, card, 1, border_radius=4)

            ubic = h.vertice_actual.id if getattr(h, "vertice_actual", None) else "?"
            if en_vuelo and getattr(h, "destino_actual", None) is not None:
                dest_h = h.destino_actual.id
                if h.destino_actual is sim.grafo_ge.base and len(getattr(h, "soldados_abordo", [])) > 0:
                    estado_h = f"RETORNANDO->{dest_h} ({len(h.soldados_abordo)}u)"
                else:
                    estado_h = f"Vuelo->{dest_h} ({len(getattr(h, 'soldados_abordo', []))}u)"
            elif sin_usos:
                estado_h = f"@{ubic} [SIN USOS]"
            else:
                estado_h = f"Listo @{ubic}"

            col_l1 = (235, 115, 115) if sin_usos else ((120, 225, 255) if en_vuelo else COLOR_TEXTO)
            screen.blit(font_chica.render(f"{h.id}: {estado_h}", True, col_l1), (card.x + 8, card.y + 3))

            usos_max = getattr(h, "usos_maximos", h.usos_restantes)
            col_l2 = (240, 120, 120) if (sin_usos or sin_plata) else COLOR_TEXTO_SUAVE
            tag_plata = " (SIN SALDO)" if (sin_plata and not sin_usos) else ""
            screen.blit(
                font_chica.render(
                    f"Usos: {h.usos_restantes}/{usos_max} | Costo: ${h.costo:.0f}{tag_plata}",
                    True,
                    col_l2,
                ),
                (card.x + 8, card.y + 18),
            )
            y += card_h + 4

    pygame.draw.line(screen, (52, 62, 80), (x0 + pad, y + 2), (ancho - pad, y + 2), 1)
    y += 8

    # 5. Live color-coded event log
    screen.blit(font_chica.render("BITACORA DE EVENTOS:", True, (190, 204, 224)), (x0 + pad, y))
    y += 17

    entradas_coloreadas: list[tuple[str, tuple[int, int, int]]] = []
    for t_ev, msg in sim.historial_eventos[-20:]:
        low = msg.lower()
        if any(k in low for k in ("colaps", "destru", "roto", "sin usos", "insuficiente", "detenid")):
            col = (255, 135, 135)
        elif any(k in low for k in ("reconstru", "habilit", "eliminacion", "resistencia")):
            col = (130, 235, 165)
        elif any(k in low for k in ("heli", "excedent", "redirig", "recalcul", "desv")):
            col = (135, 215, 255)
        else:
            col = (196, 208, 222)
        for linea in envolver_texto(f"[{t_ev:5.1f}s] {msg}", font_chica, inner_w):
            entradas_coloreadas.append((linea, col))

    espacio_disponible = (alto - BARRA_INF_ALTO - 6) - y
    max_lineas = max(1, espacio_disponible // 15)
    for linea, col in entradas_coloreadas[-max_lineas:]:
        screen.blit(font_chica.render(linea, True, col), (x0 + pad, y))
        y += 15

    return botones


def dibujar_barra_inferior(
    screen,
    font_chica,
    mostrar_mst: bool,
    mostrar_radios: bool,
    mostrar_pesos: bool,
    mostrar_leyenda: bool,
):
    """Draws bottom shortcut bar."""
    import pygame

    ancho, alto = screen.get_size()
    barra = pygame.Rect(0, alto - BARRA_INF_ALTO, ancho, BARRA_INF_ALTO)
    pygame.draw.rect(screen, (16, 20, 28), barra)
    pygame.draw.line(screen, COLOR_BORDE, (0, alto - BARRA_INF_ALTO), (ancho, alto - BARRA_INF_ALTO), 1)

    texto = (
        f"[1/2/3] Comprar   [IZQ/DER] Origen/Destino   [D] Enviar   "
        f"[ESPACIO] Pausa   [I] Ayuda   [R] Reiniciar   "
        f"[L] Leyenda:{'ON' if mostrar_leyenda else 'off'}"
    )
    screen.blit(font_chica.render(texto, True, (205, 214, 226)), (12, alto - 23))