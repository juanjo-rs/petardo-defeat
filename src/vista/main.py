"""Pygame front-end: dynamic JSON selector, planning animation, and live defense simulation.

Run from the repository root:
  python -m vista.main
  python -m vista.main escenario_demo.json
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent
ROOT = SRC.parent
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from vista.guia import texto_guia
from vista.mapa import dibujar_sim, obtener_vertice_ge_en_pos
from vista.panel import (
    dibujar_barra_inferior,
    dibujar_barra_superior,
    dibujar_panel_lateral,
    helicoptero_en_vertice,
    soldados_disponibles_en,
)
from vista.planificacion_anim import AnimadorPlanificacion
from vista.tema import BARRA_INF_ALTO, BARRA_SUP_ALTO, PANEL_ANCHO, dibujar_boton, envolver_texto


def _importar_simulacion():
    """Import Simulacion after sys.path is configured."""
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


def abrir_dialogo_archivo() -> tuple[Path | None, str]:
    """Opens a native OS file picker to load any .json scenario from the computer."""
    try:
        import tkinter as tk
        from tkinter import filedialog

        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        ruta = filedialog.askopenfilename(
            title="Seleccionar escenario JSON desde tu computadora",
            initialdir=str(Path.home()),
            filetypes=[("Escenarios JSON", "*.json"), ("Todos los archivos", "*.*")],
        )
        root.destroy()
        return (Path(ruta), "") if ruta else (None, "")
    except Exception as exc:
        return None, f"No se pudo abrir el explorador ({exc}). Arrastra el .json a la ventana."


def pantalla_selector(screen, font, font_titulo, font_chica, mensaje_error: str = "") -> Path | None:
    """Interactive Pygame menu to choose, browse, or drag-and-drop a JSON scenario."""
    import pygame

    clock = pygame.time.Clock()
    escenarios = descubrir_escenarios()
    indice = 0
    error_actual = mensaje_error

    while True:
        ancho, alto = screen.get_size()
        boton_abrir = pygame.Rect(40, alto - 78, 285, 38)
        boton_refrescar = pygame.Rect(340, alto - 78, 195, 38)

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
            if event.type == pygame.DROPFILE:
                archivo_soltado = Path(event.file)
                if archivo_soltado.is_file():
                    return archivo_soltado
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
                    elegido, err_dlg = abrir_dialogo_archivo()
                    if elegido is not None:
                        return elegido
                    if err_dlg:
                        error_actual = err_dlg
                elif event.key == pygame.K_F5:
                    escenarios = descubrir_escenarios()
                    indice = 0
                    error_actual = ""
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if boton_abrir.collidepoint(event.pos):
                    elegido, err_dlg = abrir_dialogo_archivo()
                    if elegido is not None:
                        return elegido
                    if err_dlg:
                        error_actual = err_dlg
                elif boton_refrescar.collidepoint(event.pos):
                    escenarios = descubrir_escenarios()
                    indice = 0
                    error_actual = ""
                else:
                    for rect, ruta in rects_items:
                        if rect.collidepoint(event.pos):
                            return ruta

        screen.fill((22, 26, 34))
        screen.blit(
            font_titulo.render("Comandante P. Tardo - Selector de Escenarios", True, (240, 244, 248)),
            (40, 32),
        )
        screen.blit(
            font_chica.render(
                "Elige un JSON, pulsa [O] para subir desde tu PC, o arrastra un .json a esta ventana   [ESC] Salir",
                True,
                (165, 178, 196),
            ),
            (40, 74),
        )

        if not escenarios:
            screen.blit(
                font.render(
                    "No hay archivos .json en el repo. Pulsa [O] o arrastra un JSON desde tu PC.",
                    True,
                    (220, 180, 90),
                ),
                (40, 140),
            )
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
                screen.blit(
                    font.render(f"{idx_real + 1}. {etiqueta}", True, (238, 242, 246)),
                    (rect.x + 14, rect.y + 10),
                )

        if error_actual:
            caja_err = pygame.Rect(40, alto - 154, ancho - 80, 64)
            pygame.draw.rect(screen, (78, 28, 32), caja_err, border_radius=6)
            pygame.draw.rect(screen, (220, 90, 90), caja_err, 2, border_radius=6)
            lineas = envolver_texto(f"Error al cargar: {error_actual}", font_chica, caja_err.width - 20)[:3]
            for j, linea in enumerate(lineas):
                screen.blit(
                    font_chica.render(linea, True, (255, 205, 205)),
                    (caja_err.x + 10, caja_err.y + 8 + j * 18),
                )

        dibujar_boton(screen, boton_abrir, "[O] Subir JSON desde PC...", font_chica, color_base=(42, 104, 78))
        dibujar_boton(screen, boton_refrescar, "[F5] Refrescar lista", font_chica, color_base=(54, 64, 82))

        pygame.display.flip()
        clock.tick(30)



def pantalla_instrucciones(screen, font, font_titulo, font_chica) -> bool:
    """Short 3-step tutorial before playing; [I] opens it again in-game."""
    import pygame

    clock = pygame.time.Clock()
    ancho, alto = screen.get_size()
    boton_continuar = pygame.Rect(ancho // 2 - 160, alto - 70, 320, 46)

    pasos = [
        (
            "1. OBJETIVO",
            [
                "Eres la defensa. El convoy ROJO avanza por el laberinto (circulos).",
                "Si llega a SALIDA, pierdes. Si lo destruyes o aguantas el tiempo, ganas.",
                "Tus tropas se mueven por la red de CUADRADOS (base, torres, helipuertos).",
            ],
        ),
        (
            "2. PREPARAR DEFENSA (el combate empieza en PAUSA)",
            [
                "Tecla 1 / 2 / 3 = comprar soldados (aparecen en la BASE amarilla).",
                "Clic IZQUIERDO = origen (BASE). Clic DERECHO = destino (TORRE morada).",
                "Pulsa D o el boton ENVIAR para mandarlos. Maximo 3 soldados por torre.",
            ],
        ),
        (
            "3. COMBATIR",
            [
                "ESPACIO = reanudar / pausar el tiempo.",
                "Con tropas en torre, ellas disparan solas al convoy cuando pasa cerca.",
                "I = esta ayuda. R = reiniciar. +/- = velocidad.",
            ],
        ),
    ]

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    return True
                if event.key == pygame.K_ESCAPE:
                    return False
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if boton_continuar.collidepoint(event.pos):
                    return True

        screen.fill((18, 22, 30))
        screen.blit(font_titulo.render("COMO JUGAR (3 pasos)", True, (255, 230, 120)), (48, 36))
        screen.blit(
            font_chica.render(
                "Durante la partida la caja amarilla te dice el siguiente paso.",
                True,
                (180, 190, 210),
            ),
            (50, 78),
        )

        y = 120
        for titulo_paso, lineas in pasos:
            caja = pygame.Rect(48, y, ancho - 96, 120)
            pygame.draw.rect(screen, (32, 40, 54), caja, border_radius=10)
            pygame.draw.rect(screen, (255, 200, 70), caja, 2, border_radius=10)
            screen.blit(font.render(titulo_paso, True, (255, 210, 90)), (caja.x + 20, caja.y + 14))
            yy = caja.y + 48
            for linea in lineas:
                screen.blit(font_chica.render(linea, True, (230, 235, 245)), (caja.x + 20, yy))
                yy += 20
            y += 132

        dibujar_boton(
            screen,
            boton_continuar,
            "ENTENDIDO - EMPEZAR [ENTER]",
            font_chica,
            color_base=(40, 128, 82),
        )
        pygame.display.flip()
        clock.tick(30)


def _max_por_modo(modo: str) -> int:
    """Return max soldiers allowed for foot/moto/helicopter."""
    if modo == "pie":
        return 1
    if modo == "moto":
        return 2
    return 4


def _previsualizar_ruta(sim, origen, destino, modo: str):
    """Preview a planned ground or air route for the UI."""
    if origen is None or destino is None or origen is destino:
        return [], None
    if modo == "helicoptero":
        dx = destino.coordenadas[0] - origen.coordenadas[0]
        dy = destino.coordenadas[1] - origen.coordenadas[1]
        h = helicoptero_en_vertice(sim, origen)
        if h is not None and h.esta_disponible() and h.velocidad > 0:
            return [], math.hypot(dx, dy) / h.velocidad
        return [], None
    return sim.grafo_ge.dijkstra_terrestre(origen, destino, modo)


def main(ruta_escenario: str | None = None):
    """Entry point: scenario selector, planning, and combat loop."""
    import pygame

    Simulacion = _importar_simulacion()

    pygame.init()
    screen = pygame.display.set_mode((1320, 740))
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
        if not pantalla_instrucciones(screen, font, font_titulo, font_chica):
            ruta_actual = None
            continue

        animador = AnimadorPlanificacion(sim)
        fase = "PLANIFICACION"
        pausado = False
        mostrar_mst = True
        mostrar_radios = True
        mostrar_pesos = False
        mostrar_leyenda = False  # coach banner is enough; press L if needed

        origen_sel = sim.grafo_ge.base
        destino_sel = sim.grafo_ge.torres[0] if sim.grafo_ge.torres else None
        modo_transporte = "pie"
        cantidad_enviar = 1

        alerta_texto = ""
        alerta_nivel = "info"
        alerta_ttl = 0.0
        eventos_vistos = len(sim.historial_eventos)
        botones_sup = {}
        botones_panel = {}
        en_simulacion = True

        def lanzar_alerta(texto: str, nivel: str = "info", duracion: float = 4.0):
            """Show a temporary alert banner in the UI."""
            nonlocal alerta_texto, alerta_nivel, alerta_ttl
            alerta_texto = texto
            alerta_nivel = nivel
            alerta_ttl = duracion

        def iniciar_combate():
            """Leave planning phase and start combat paused."""
            nonlocal fase, mostrar_mst, pausado
            animador.completar()
            fase = "COMBATE"
            mostrar_mst = False
            pausado = True  # give the player time to buy/deploy before the convoy moves
            lanzar_alerta(
                "PAUSADO: compra con 1/2/3, envia a torres (clic izq BASE, clic der TORRE, D). Luego ESPACIO.",
                "ok",
                7.0,
            )

        def ejecutar_compra(tipo: str):
            """Buy a soldier through Simulacion and alert the player."""
            if sim.estado != "en_curso":
                return
            soldado = sim.comprar_soldado(tipo)
            if soldado is not None:
                lanzar_alerta(f"Reclutado {soldado.unidad} en {sim.grafo_ge.base.id}.", "ok", 3.0)
            else:
                lanzar_alerta(f"Presupuesto insuficiente para reclutar {tipo}.", "error", 3.5)

        def ejecutar_despacho():
            """Dispatch selected soldiers by ground or helicopter."""
            if sim.estado != "en_curso":
                return
            if origen_sel is None or destino_sel is None or origen_sel is destino_sel:
                lanzar_alerta("Selecciona un origen y un destino distintos en GE.", "error", 3.5)
                return
            disponibles = soldados_disponibles_en(origen_sel)
            if len(disponibles) < cantidad_enviar:
                lanzar_alerta(
                    f"Solo hay {len(disponibles)} soldado(s) disponibles en {origen_sel.id}.",
                    "error",
                    3.5,
                )
                return

            elegidos = disponibles[:cantidad_enviar]
            if modo_transporte == "helicoptero":
                heli = helicoptero_en_vertice(sim, origen_sel)
                if heli is None:
                    lanzar_alerta(f"No hay helicoptero estacionado en {origen_sel.id}.", "error", 3.5)
                    return
                if getattr(heli, "usos_restantes", 0) <= 0:
                    lanzar_alerta(f"Helicoptero {heli.id} sin usos disponibles (0 restantes).", "error", 4.0)
                    return
                if sim.presupuesto is not None and not sim.presupuesto.puede_gastar(heli.costo):
                    lanzar_alerta(
                        f"Sin presupuesto para vuelo de {heli.id} (requiere ${heli.costo:.0f}).",
                        "error",
                        4.0,
                    )
                    return

                ok, msg = sim.despachar_helicoptero(heli, origen_sel, destino_sel, elegidos)
                if not ok:
                    lanzar_alerta(msg, "error", 4.0)
                elif any(k in msg.lower() for k in ("excedent", "redirig", "base", "llena")):
                    lanzar_alerta(msg, "warning", 5.0)
                else:
                    lanzar_alerta(msg, "ok", 3.5)
            else:
                ok, msg = sim.despachar_terrestre(origen_sel, destino_sel, elegidos, modo_transporte)
                lanzar_alerta(msg, "ok" if ok else "error", 3.5)

        while en_simulacion:
            # Measure elapsed wall-clock time once per rendered frame. Simulacion has
            # its own fixed-step accumulator, so drawing frequency no longer defines
            # the logical simulation clock.
            dt_real = clock.tick(60) / 1000.0
            ancho, alto = screen.get_size()
            area_mapa = (0, BARRA_SUP_ALTO, ancho - PANEL_ANCHO, alto - BARRA_SUP_ALTO - BARRA_INF_ALTO)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    return
                if event.type == pygame.DROPFILE:
                    archivo_soltado = Path(event.file)
                    if archivo_soltado.is_file():
                        ruta_actual = archivo_soltado
                        en_simulacion = False
                if event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_ESCAPE, pygame.K_m):
                        ruta_actual = None
                        en_simulacion = False
                    elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and fase == "PLANIFICACION":
                        if animador.activa:
                            animador.completar()
                        else:
                            iniciar_combate()
                    elif event.key == pygame.K_p and fase == "PLANIFICACION":
                        animador.reiniciar()
                    elif event.key == pygame.K_i:
                        pantalla_instrucciones(screen, font, font_titulo, font_chica)
                    elif event.key == pygame.K_SPACE and fase == "COMBATE":
                        pausado = not pausado
                    elif event.key == pygame.K_r:
                        en_simulacion = False
                    elif event.key == pygame.K_o:
                        nueva, err_dlg = abrir_dialogo_archivo()
                        if nueva is not None:
                            ruta_actual = nueva
                            en_simulacion = False
                        elif err_dlg:
                            lanzar_alerta(err_dlg, "error", 4.5)
                    elif event.key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS, pygame.K_UP):
                        idx_vel = min(len(velocidades) - 1, idx_vel + 1)
                        pausado = False
                    elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS, pygame.K_DOWN):
                        idx_vel = max(0, idx_vel - 1)
                    elif event.key == pygame.K_t:
                        mostrar_mst = not mostrar_mst
                    elif event.key == pygame.K_v:
                        mostrar_radios = not mostrar_radios
                    elif event.key == pygame.K_g:
                        mostrar_pesos = not mostrar_pesos
                    elif event.key == pygame.K_l:
                        mostrar_leyenda = not mostrar_leyenda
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
                    if (
                        area_mapa[0] <= mx < area_mapa[0] + area_mapa[2]
                        and area_mapa[1] <= my < area_mapa[1] + area_mapa[3]
                    ):
                        vertice_click = obtener_vertice_ge_en_pos(sim, event.pos, area_mapa)
                        if vertice_click is not None:
                            if event.button == 1:
                                origen_sel = vertice_click
                                lanzar_alerta(f"Origen seleccionado: {vertice_click.id}", "info", 2.2)
                            elif event.button == 3:
                                destino_sel = vertice_click
                                lanzar_alerta(f"Destino seleccionado: {vertice_click.id}", "info", 2.2)
                    elif event.button == 1:
                        for nombre, rect in botones_sup.items():
                            if rect.collidepoint(event.pos):
                                if nombre == "anim_mst":
                                    if animador.activa:
                                        animador.completar()
                                    else:
                                        animador.reiniciar()
                                elif nombre == "pausa":
                                    pausado = not pausado
                                elif nombre.startswith("vel_"):
                                    idx_vel = int(nombre.removeprefix("vel_"))
                                    pausado = False
                                elif nombre == "reiniciar":
                                    en_simulacion = False
                                break

                        for nombre, rect in botones_panel.items():
                            if rect.collidepoint(event.pos):
                                if nombre == "iniciar":
                                    iniciar_combate()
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

            if fase == "PLANIFICACION":
                animador.actualizar(dt_real)
                estado_anim = animador.estado_visual()
                banner_txt = estado_anim["descripcion"]
                banner_lvl = "info"
            else:
                estado_anim = None
                if not pausado and sim.estado == "en_curso":
                    sim.avanzar(dt_real * velocidades[idx_vel])

                if alerta_ttl > 0:
                    alerta_ttl = max(0.0, alerta_ttl - dt_real)
                    if alerta_ttl == 0.0:
                        alerta_texto = ""

                banner_txt = "SIMULACION PAUSADA ([ESPACIO] para continuar)" if pausado else alerta_texto
                banner_lvl = "warning" if pausado else alerta_nivel

            if len(sim.historial_eventos) > eventos_vistos:
                nuevos = sim.historial_eventos[eventos_vistos:]
                eventos_vistos = len(sim.historial_eventos)
                for _t_ev, msg in nuevos:
                    low = msg.lower()
                    if any(k in low for k in ("colaps", "destru", "roto")):
                        lanzar_alerta(f"ALERTA INFRAESTRUCTURA: {msg}", "error", 4.5)
                    elif any(k in low for k in ("reconstru", "habilit")):
                        lanzar_alerta(f"INFRAESTRUCTURA: {msg}", "ok", 4.0)
                    elif any(k in low for k in ("excedent", "redirig", "retorno", "base")):
                        lanzar_alerta(f"TRANSPORTE AEREO: {msg}", "warning", 4.5)

            ruta_previa, tiempo_previo = _previsualizar_ruta(sim, origen_sel, destino_sel, modo_transporte)
            guia = texto_guia(sim, fase, pausado, origen_sel, destino_sel)

            dibujar_sim(
                screen,
                sim,
                font,
                area=area_mapa,
                font_chica=font_chica,
                mostrar_mst=mostrar_mst,
                mostrar_radios=mostrar_radios,
                mostrar_pesos=mostrar_pesos,
                mostrar_leyenda=mostrar_leyenda,
                origen_sel=origen_sel,
                destino_sel=destino_sel,
                ruta_previa=ruta_previa,
                modo_transporte=modo_transporte,
                fase=fase,
                estado_anim=estado_anim,
                alerta_texto=banner_txt,
                alerta_nivel=banner_lvl,
                texto_guia=guia,
                pausado=pausado,
            )
            botones_sup = dibujar_barra_superior(
                screen,
                font_chica,
                ruta_actual,
                fase,
                pausado,
                velocidades,
                idx_vel,
                animador.activa,
            )
            botones_panel = dibujar_panel_lateral(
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
                texto_guia=guia,
            )
            dibujar_barra_inferior(
                screen,
                font_chica,
                mostrar_mst,
                mostrar_radios,
                mostrar_pesos,
                mostrar_leyenda,
            )
            pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else None
    main(arg)