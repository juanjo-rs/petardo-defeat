"""Pygame front-end: dynamic JSON selector, planning inspection, and live defense simulation.

Run from the repository root:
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

PANEL_ANCHO = 380
BARRA_ALTO = 32


def _importar_simulacion():
    from modelos.simulacion import Simulacion

    return Simulacion


def descubrir_escenarios() -> list[Path]:
    """Discovers .json scenario files in the repository root and escenarios/ folder."""
    encontrados: list[Path] = []
    carpetas = [ROOT, ROOT / "escenarios"]
    vistos: set[Path] = set()

    for carpeta in carpetas:
        if carpeta.is_dir():
            for archivo in sorted(carpeta.glob("*.json")):
                resuelto = archivo.resolve()
                if resuelto not in vistos:
                    vistos.add(resuelto)
                    encontrados.append(archivo)
    return encontrados


def abrir_dialogo_archivo() -> Path | None:
    """Opens a native OS file picker to load any .json scenario."""
    try:
        import tkinter as tk
        from tkinter import filedialog

        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        ruta = filedialog.askopenfilename(
            title="Seleccionar escenario JSON",
            initialdir=str(ROOT),
            filetypes=[("Escenarios JSON", "*.json"), ("Todos los archivos", "*.*")],
        )
        root.destroy()
        return Path(ruta) if ruta else None
    except Exception:
        return None


def _envolver_texto(texto: str, font, ancho_max: int) -> list[str]:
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


def pantalla_selector(screen, font, font_titulo, font_chica, mensaje_error: str = "") -> Path | None:
    """Interactive Pygame menu to choose or browse a JSON scenario."""
    import pygame

    clock = pygame.time.Clock()
    escenarios = descubrir_escenarios()
    indice = 0
    error_actual = mensaje_error

    while True:
        ancho, alto = screen.get_size()
        boton_abrir = pygame.Rect(40, alto - 78, 250, 38)
        boton_refrescar = pygame.Rect(306, alto - 78, 190, 38)

        rects_items: list[tuple[pygame.Rect, Path]] = []
        y_inicio = 120
        alto_fila = 42
        max_visibles = 9
        desplazamiento = max(0, indice - max_visibles + 1)
        visibles = escenarios[desplazamiento : desplazamiento + max_visibles]

        for i, ruta in enumerate(visibles):
            rect = pygame.Rect(40, y_inicio + i * (alto_fila + 6), ancho - 80, alto_fila)
            rects_items.append((rect, ruta))

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return None
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return None
                if event.key == pygame.K_UP and escenarios:
                    indice = (indice - 1) % len(escenarios)
                elif event.key == pygame.K_DOWN and escenarios:
                    indice = (indice + 1) % len(escenarios)
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and escenarios:
                    return escenarios[indice]
                elif event.key == pygame.K_o:
                    elegido = abrir_dialogo_archivo()
                    if elegido is not None:
                        return elegido
                elif event.key == pygame.K_F5:
                    escenarios = descubrir_escenarios()
                    indice = 0
                    error_actual = ""
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if boton_abrir.collidepoint(event.pos):
                    elegido = abrir_dialogo_archivo()
                    if elegido is not None:
                        return elegido
                elif boton_refrescar.collidepoint(event.pos):
                    escenarios = descubrir_escenarios()
                    indice = 0
                    error_actual = ""
                else:
                    for rect, ruta in rects_items:
                        if rect.collidepoint(event.pos):
                            return ruta

        screen.fill((22, 26, 34))

        titulo = font_titulo.render("Comandante P. Tardo - Selector de Escenarios", True, (240, 244, 248))
        screen.blit(titulo, (40, 32))
        sub = font_chica.render(
            "Flechas + Enter o clic en un JSON.  [O] Explorar otra carpeta   [F5] Refrescar   [ESC] Salir",
            True,
            (165, 178, 196),
        )
        screen.blit(sub, (40, 74))

        if not escenarios:
            vacio = font.render(
                "No se encontraron archivos .json en el repositorio. Pulsa [O] para buscar uno.",
                True,
                (220, 180, 90),
            )
            screen.blit(vacio, (40, 140))
        else:
            mouse_pos = pygame.mouse.get_pos()
            for i, (rect, ruta) in enumerate(rects_items):
                idx_real = desplazamiento + i
                seleccionado = idx_real == indice or rect.collidepoint(mouse_pos)
                color_bg = (48, 72, 108) if seleccionado else (34, 40, 52)
                color_borde = (110, 175, 255) if idx_real == indice else (62, 72, 90)
                pygame.draw.rect(screen, color_bg, rect, border_radius=6)
                pygame.draw.rect(screen, color_borde, rect, 2, border_radius=6)

                try:
                    etiqueta = str(ruta.relative_to(ROOT))
                except ValueError:
                    etiqueta = str(ruta)

                txt = font.render(f"{idx_real + 1}. {etiqueta}", True, (238, 242, 246))
                screen.blit(txt, (rect.x + 14, rect.y + 10))

        if error_actual:
            caja_err = pygame.Rect(40, alto - 154, ancho - 80, 64)
            pygame.draw.rect(screen, (78, 28, 32), caja_err, border_radius=6)
            pygame.draw.rect(screen, (220, 90, 90), caja_err, 2, border_radius=6)
            lineas = _envolver_texto(f"Error al cargar: {error_actual}", font_chica, caja_err.width - 20)[:3]
            for j, linea in enumerate(lineas):
                img_err = font_chica.render(linea, True, (255, 205, 205))
                screen.blit(img_err, (caja_err.x + 10, caja_err.y + 8 + j * 18))

        pygame.draw.rect(screen, (42, 104, 78), boton_abrir, border_radius=6)
        screen.blit(
            font_chica.render("[O] Abrir otro JSON...", True, (245, 250, 245)),
            (boton_abrir.x + 18, boton_abrir.y + 10),
        )

        pygame.draw.rect(screen, (54, 64, 82), boton_refrescar, border_radius=6)
        screen.blit(
            font_chica.render("[F5] Refrescar lista", True, (235, 240, 248)),
            (boton_refrescar.x + 18, boton_refrescar.y + 10),
        )

        pygame.display.flip()
        clock.tick(30)


def _max_por_modo(modo: str) -> int:
    if modo == "pie":
        return 1
    if modo == "moto":
        return 2
    return 4


def _soldados_disponibles_en(vertice) -> list:
    if vertice is None:
        return []
    return [s for s in getattr(vertice, "soldados_presentes", []) if not getattr(s, "en_transito", False)]


def _helicoptero_disponible_en(sim, origen):
    for h in getattr(sim.grafo_ge, "helicopteros", []):
        if h.esta_disponible() and h.vertice_actual is origen:
            return h
    return None


def _previsualizar_ruta(sim, origen, destino, modo: str):
    if origen is None or destino is None or origen is destino:
        return [], None
    if modo == "helicoptero":
        import math

        dx = destino.coordenadas[0] - origen.coordenadas[0]
        dy = destino.coordenadas[1] - origen.coordenadas[1]
        h = _helicoptero_disponible_en(sim, origen)
        if h is not None and h.velocidad > 0:
            return [], math.hypot(dx, dy) / h.velocidad
        return [], None
    ruta, tiempo = sim.grafo_ge.dijkstra_terrestre(origen, destino, modo)
    return ruta, tiempo


def _dibujar_boton(surface, rect, texto, font_chica, activo=False, habilitado=True, color_base=(44, 54, 72)):
    import pygame

    if not habilitado:
        bg, borde, fg = (34, 38, 46), (52, 58, 68), (110, 118, 130)
    elif activo:
        bg, borde, fg = (56, 108, 162), (120, 195, 255), (245, 250, 255)
    else:
        bg, borde, fg = color_base, (78, 92, 114), (232, 238, 246)
    pygame.draw.rect(surface, bg, rect, border_radius=5)
    pygame.draw.rect(surface, borde, rect, 1, border_radius=5)
    img = font_chica.render(texto, True, fg)
    surface.blit(img, (rect.centerx - img.get_width() // 2, rect.centery - img.get_height() // 2))


def _dibujar_panel_lateral(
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
    aviso_usuario: str,
) -> dict:
    """Draws the right-hand command panel and returns clickable button rects."""
    import pygame

    ancho, alto = screen.get_size()
    x0 = ancho - PANEL_ANCHO
    panel_rect = pygame.Rect(x0, 0, PANEL_ANCHO, alto - BARRA_ALTO)
    pygame.draw.rect(screen, (26, 31, 42), panel_rect)
    pygame.draw.line(screen, (62, 74, 96), (x0, 0), (x0, alto - BARRA_ALTO), 2)

    botones = {}
    y = 12
    pad = 14
    inner_w = PANEL_ANCHO - 2 * pad

    # Section 1: Resources & Convoy status
    disp = sim.presupuesto.disponible if sim.presupuesto else 0
    res = sim.presupuesto.reservado if sim.presupuesto else 0
    cob = sim.grafo_ge.cobertura_total(list(sim.grafo_gm.obtener_aristas()))

    screen.blit(font.render("PANEL TACTICO", True, (240, 244, 250)), (x0 + pad, y))
    y += 24
    screen.blit(
        font_chica.render(f"Presupuesto: ${disp:.0f} (Res: ${res:.0f})", True, (130, 235, 160)),
        (x0 + pad, y),
    )
    y += 18
    screen.blit(
        font_chica.render(
            f"Torres: {len(sim.grafo_ge.torres)}/{sim.grafo_ge.cantidad_k}   "
            f"Cobertura: {cob['porcentaje']:.1f}% ({cob['cantidad_vigilados']}/{cob['total_corredores']})",
            True,
            (205, 185, 255),
        ),
        (x0 + pad, y),
    )
    y += 18
    vivas = sim.convoy.unidades_vivas()
    hp_total = sum(max(0.0, u.resistencia_actual) for u in vivas)
    screen.blit(
        font_chica.render(
            f"Convoy vivo: {len(vivas)} uds (HP {hp_total:.0f})  |  Personal: {sim.grafo_ge.personal_disponible}",
            True,
            (255, 165, 145),
        ),
        (x0 + pad, y),
    )
    y += 22

    # Start combat button during planning phase
    if fase == "PLANIFICACION":
        rect_iniciar = pygame.Rect(x0 + pad, y, inner_w, 34)
        _dibujar_boton(
            screen,
            rect_iniciar,
            "[ENTER] INICIAR COMBATE",
            font_chica,
            activo=False,
            color_base=(40, 128, 82),
        )
        botones["iniciar"] = rect_iniciar
        y += 42

    pygame.draw.line(screen, (52, 62, 80), (x0 + pad, y), (ancho - pad, y), 1)
    y += 8

    # Section 2: Buy soldiers at Base
    screen.blit(font_chica.render("COMPRAR SOLDADOS (aparecen en Base):", True, (190, 204, 224)), (x0 + pad, y))
    y += 20
    btn_w = (inner_w - 12) // 3
    specs_compra = [
        ("infanteria", "[1] Inf $100", 100),
        ("francotirador", "[2] Fra $300", 300),
        ("artillero", "[3] Art $500", 500),
    ]
    for i, (tipo, label, costo) in enumerate(specs_compra):
        r = pygame.Rect(x0 + pad + i * (btn_w + 6), y, btn_w, 30)
        puede = sim.estado == "en_curso" and sim.presupuesto is not None and sim.presupuesto.puede_gastar(costo)
        _dibujar_boton(screen, r, label, font_chica, habilitado=puede)
        botones[f"buy_{tipo}"] = r
    y += 38

    pygame.draw.line(screen, (52, 62, 80), (x0 + pad, y), (ancho - pad, y), 1)
    y += 8

    # Section 3: Transport dispatch
    screen.blit(font_chica.render("DESPACHO DE TROPAS (Izq: Orig | Der: Dest):", True, (190, 204, 224)), (x0 + pad, y))
    y += 20
    modos = [("pie", "[A] Pie (1)"), ("moto", "[S] Moto (1-2)"), ("helicoptero", "[H] Heli (1-4)")]
    for i, (m, label) in enumerate(modos):
        r = pygame.Rect(x0 + pad + i * (btn_w + 6), y, btn_w, 28)
        _dibujar_boton(screen, r, label, font_chica, activo=(modo_transporte == m))
        botones[f"modo_{m}"] = r
    y += 34

    soldados_orig = _soldados_disponibles_en(origen_sel)
    orig_txt = origen_sel.id if origen_sel else "-"
    dest_txt = destino_sel.id if destino_sel else "-"
    eta_txt = f"{tiempo_previo:.1f}s" if tiempo_previo is not None else "sin ruta"
    screen.blit(
        font_chica.render(f"Ruta: {orig_txt} -> {dest_txt}   ETA: {eta_txt}", True, (145, 225, 255)),
        (x0 + pad, y),
    )
    y += 18
    screen.blit(
        font_chica.render(f"Disponibles en {orig_txt}: {len(soldados_orig)} soldado(s)", True, (210, 218, 230)),
        (x0 + pad, y),
    )
    y += 20

    # Quantity - / + and Dispatch button
    r_menos = pygame.Rect(x0 + pad, y, 32, 30)
    r_mas = pygame.Rect(x0 + pad + 96, y, 32, 30)
    r_enviar = pygame.Rect(x0 + pad + 138, y, inner_w - 138, 30)
    _dibujar_boton(screen, r_menos, "-", font_chica)
    _dibujar_boton(screen, r_mas, "+", font_chica)
    cant_img = font_chica.render(f"Cant: {cantidad_enviar}", True, (238, 242, 248))
    screen.blit(cant_img, (x0 + pad + 40, y + 7))

    puede_enviar = (
        sim.estado == "en_curso"
        and origen_sel is not None
        and destino_sel is not None
        and origen_sel is not destino_sel
        and len(soldados_orig) >= cantidad_enviar
        and cantidad_enviar >= 1
    )
    _dibujar_boton(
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
    y += 36

    # Helicopter status summary
    if sim.grafo_ge.helicopteros:
        h_txts = [
            f"{h.id}@{h.vertice_actual.id if h.vertice_actual else '?'}({h.usos_restantes}u,${h.costo:.0f})"
            for h in sim.grafo_ge.helicopteros
        ]
        screen.blit(font_chica.render("Helis: " + " ".join(h_txts)[:42], True, (130, 210, 255)), (x0 + pad, y))
        y += 18
    else:
        screen.blit(font_chica.render("Helis: ninguno configurado en el JSON", True, (135, 145, 162)), (x0 + pad, y))
        y += 18

    if aviso_usuario:
        for linea in _envolver_texto(aviso_usuario, font_chica, inner_w)[:2]:
            screen.blit(font_chica.render(linea, True, (255, 212, 115)), (x0 + pad, y))
            y += 16

    pygame.draw.line(screen, (52, 62, 80), (x0 + pad, y + 2), (ancho - pad, y + 2), 1)
    y += 10

    # Section 4: Selected origin inspector
    if origen_sel is not None:
        info = f"Nodo {origen_sel.id} ({origen_sel.tipo_posicion})"
        if getattr(origen_sel, "torre", None) is not None:
            t = origen_sel.torre
            info += f" | Cupo libre: {t.cupos_libres()}"
        screen.blit(font_chica.render(info[:46], True, (215, 224, 240)), (x0 + pad, y))
        y += 18

    # Section 5: Live algorithmic event log
    screen.blit(font_chica.render("BITACORA DE EVENTOS:", True, (190, 204, 224)), (x0 + pad, y))
    y += 18

    lineas_log: list[str] = []
    for t_ev, msg in sim.historial_eventos[-18:]:
        env = _envolver_texto(f"[{t_ev:5.1f}s] {msg}", font_chica, inner_w)
        lineas_log.extend(env)

    espacio_disponible = (alto - BARRA_ALTO - 8) - y
    max_lineas = max(1, espacio_disponible // 16)
    for linea in lineas_log[-max_lineas:]:
        screen.blit(font_chica.render(linea, True, (196, 208, 222)), (x0 + pad, y))
        y += 16

    return botones


def _dibujar_barra_controles(
    screen,
    font_chica,
    ruta: Path,
    fase: str,
    pausado: bool,
    mult_vel: float,
    mostrar_mst: bool,
    mostrar_radios: bool,
    mostrar_pesos: bool,
):
    import pygame

    ancho, alto = screen.get_size()
    barra = pygame.Rect(0, alto - BARRA_ALTO, ancho, BARRA_ALTO)
    pygame.draw.rect(screen, (16, 20, 28), barra)
    pygame.draw.line(screen, (60, 72, 92), (0, alto - BARRA_ALTO), (ancho, alto - BARRA_ALTO), 1)

    estado_txt = "PLANIFICACION" if fase == "PLANIFICACION" else ("PAUSADO" if pausado else f"{mult_vel:.1f}x")
    capas = f"[T]MST:{'ON' if mostrar_mst else 'off'} [V]Rad:{'ON' if mostrar_radios else 'off'} [G]Pesos:{'ON' if mostrar_pesos else 'off'}"
    texto = (
        f"{ruta.name} ({estado_txt})  |  [ESPACIO] Pausa  [+/-] Vel  {capas}  [R] Reiniciar  [O] JSON  [M/ESC] Menu"
    )
    screen.blit(font_chica.render(texto, True, (205, 214, 226)), (12, alto - 24))


def main(ruta_escenario: str | None = None):
    import pygame
    from vista.mapa import dibujar_sim, obtener_vertice_ge_en_pos

    Simulacion = _importar_simulacion()

    pygame.init()
    screen = pygame.display.set_mode((1280, 720))
    pygame.display.set_caption("Comandante P. Tardo")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("consolas", 18, bold=True)
    font_titulo = pygame.font.SysFont("consolas", 24, bold=True)
    font_chica = pygame.font.SysFont("consolas", 13)

    ruta_actual: Path | None = None
    if ruta_escenario is not None:
        p = Path(ruta_escenario)
        ruta_actual = p if p.is_absolute() else ROOT / p

    mensaje_error = ""
    dt_base = 1.0 / 30.0
    velocidades = [0.5, 1.0, 2.0, 4.0]
    idx_vel = 1

    while True:
        if ruta_actual is None:
            ruta_actual = pantalla_selector(screen, font, font_titulo, font_chica, mensaje_error)
            mensaje_error = ""
            if ruta_actual is None:
                break

        try:
            sim = Simulacion.desde_json(str(ruta_actual))
        except Exception as exc:
            mensaje_error = f"{ruta_actual.name}: {exc}"
            ruta_actual = None
            continue

        pygame.display.set_caption(f"Comandante P. Tardo - {ruta_actual.name}")
        fase = "PLANIFICACION"
        pausado = False
        mostrar_mst = True
        mostrar_radios = True
        mostrar_pesos = False
        origen_sel = sim.grafo_ge.base
        destino_sel = sim.grafo_ge.torres[0] if sim.grafo_ge.torres else None
        modo_transporte = "pie"
        cantidad_enviar = 1
        aviso_usuario = "Inspecciona el MST y torres. Pulsa ENTER para iniciar."
        botones_panel = {}
        en_simulacion = True

        def ejecutar_compra(tipo: str):
            nonlocal aviso_usuario
            if sim.estado != "en_curso":
                return
            soldado = sim.comprar_soldado(tipo)
            if soldado is not None:
                aviso_usuario = f"Comprado {soldado.unidad} en base {sim.grafo_ge.base.id}."
            else:
                aviso_usuario = f"Presupuesto insuficiente para comprar {tipo}."

        def ejecutar_despacho():
            nonlocal aviso_usuario
            if sim.estado != "en_curso":
                return
            if origen_sel is None or destino_sel is None or origen_sel is destino_sel:
                aviso_usuario = "Selecciona un origen y un destino distintos en GE."
                return
            disponibles = _soldados_disponibles_en(origen_sel)
            if len(disponibles) < cantidad_enviar:
                aviso_usuario = f"Solo hay {len(disponibles)} soldado(s) listos en {origen_sel.id}."
                return
            elegidos = disponibles[:cantidad_enviar]
            if modo_transporte == "helicoptero":
                heli = _helicoptero_disponible_en(sim, origen_sel)
                if heli is None:
                    aviso_usuario = f"No hay helicoptero disponible en {origen_sel.id}."
                    return
                _ok, msg = sim.despachar_helicoptero(heli, origen_sel, destino_sel, elegidos)
                aviso_usuario = msg
            else:
                _ok, msg = sim.despachar_terrestre(origen_sel, destino_sel, elegidos, modo_transporte)
                aviso_usuario = msg

        while en_simulacion:
            ancho, alto = screen.get_size()
            area_mapa = (0, 0, ancho - PANEL_ANCHO, alto - BARRA_ALTO)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    return
                if event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_ESCAPE, pygame.K_m):
                        ruta_actual = None
                        en_simulacion = False
                    elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and fase == "PLANIFICACION":
                        fase = "COMBATE"
                        mostrar_mst = False
                        aviso_usuario = "Combate iniciado. Compra y moviliza tus tropas."
                    elif event.key == pygame.K_SPACE and fase == "COMBATE":
                        pausado = not pausado
                    elif event.key == pygame.K_r:
                        en_simulacion = False
                    elif event.key == pygame.K_o:
                        nueva = abrir_dialogo_archivo()
                        if nueva is not None:
                            ruta_actual = nueva
                            en_simulacion = False
                    elif event.key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS, pygame.K_UP):
                        idx_vel = min(len(velocidades) - 1, idx_vel + 1)
                    elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS, pygame.K_DOWN):
                        idx_vel = max(0, idx_vel - 1)
                    elif event.key == pygame.K_t:
                        mostrar_mst = not mostrar_mst
                    elif event.key == pygame.K_v:
                        mostrar_radios = not mostrar_radios
                    elif event.key == pygame.K_g:
                        mostrar_pesos = not mostrar_pesos
                    elif event.key == pygame.K_1:
                        ejecutar_compra("infanteria")
                    elif event.key == pygame.K_2:
                        ejecutar_compra("francotirador")
                    elif event.key == pygame.K_3:
                        ejecutar_compra("artillero")
                    elif event.key == pygame.K_a:
                        modo_transporte = "pie"
                        cantidad_enviar = min(cantidad_enviar, _max_por_modo(modo_transporte))
                    elif event.key == pygame.K_s:
                        modo_transporte = "moto"
                        cantidad_enviar = min(cantidad_enviar, _max_por_modo(modo_transporte))
                    elif event.key == pygame.K_h:
                        modo_transporte = "helicoptero"
                        cantidad_enviar = min(cantidad_enviar, _max_por_modo(modo_transporte))
                    elif event.key == pygame.K_d:
                        ejecutar_despacho()

                elif event.type == pygame.MOUSEBUTTONDOWN:
                    mx, my = event.pos
                    if mx < area_mapa[2] and my < area_mapa[3]:
                        vertice_click = obtener_vertice_ge_en_pos(sim, event.pos, area_mapa)
                        if vertice_click is not None:
                            if event.button == 1:
                                origen_sel = vertice_click
                                aviso_usuario = f"Origen seleccionado: {vertice_click.id}"
                            elif event.button == 3:
                                destino_sel = vertice_click
                                aviso_usuario = f"Destino seleccionado: {vertice_click.id}"
                    elif event.button == 1:
                        for nombre, rect in botones_panel.items():
                            if rect.collidepoint(event.pos):
                                if nombre == "iniciar":
                                    fase = "COMBATE"
                                    mostrar_mst = False
                                    aviso_usuario = "Combate iniciado."
                                elif nombre.startswith("buy_"):
                                    ejecutar_compra(nombre.removeprefix("buy_"))
                                elif nombre.startswith("modo_"):
                                    modo_transporte = nombre.removeprefix("modo_")
                                    cantidad_enviar = min(cantidad_enviar, _max_por_modo(modo_transporte))
                                elif nombre == "cant_menos":
                                    cantidad_enviar = max(1, cantidad_enviar - 1)
                                elif nombre == "cant_mas":
                                    cantidad_enviar = min(_max_por_modo(modo_transporte), cantidad_enviar + 1)
                                elif nombre == "enviar":
                                    ejecutar_despacho()
                                break

            if not en_simulacion:
                break

            if fase == "COMBATE" and not pausado and sim.estado == "en_curso":
                sim.avanzar(dt_base * velocidades[idx_vel])

            ruta_previa, tiempo_previo = _previsualizar_ruta(sim, origen_sel, destino_sel, modo_transporte)

            dibujar_sim(
                screen,
                sim,
                font,
                area=area_mapa,
                font_chica=font_chica,
                mostrar_mst=mostrar_mst,
                mostrar_radios=mostrar_radios,
                mostrar_pesos=mostrar_pesos,
                origen_sel=origen_sel,
                destino_sel=destino_sel,
                ruta_previa=ruta_previa,
                modo_transporte=modo_transporte,
                fase=fase,
            )
            botones_panel = _dibujar_panel_lateral(
                screen,
                sim,
                font,
                font_chica,
                fase,
                origen_sel,
                destino_sel,
                modo_transporte,
                cantidad_enviar,
                tiempo_previo,
                aviso_usuario,
            )
            _dibujar_barra_controles(
                screen,
                font_chica,
                ruta_actual,
                fase,
                pausado,
                velocidades[idx_vel],
                mostrar_mst,
                mostrar_radios,
                mostrar_pesos,
            )
            pygame.display.flip()
            clock.tick(30)

    pygame.quit()


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else None
    main(arg)