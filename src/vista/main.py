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
    """Muestra las reglas y controles antes de jugar; I permite abrirla de nuevo."""
    import pygame

    clock = pygame.time.Clock()
    ancho, alto = screen.get_size()
    boton_continuar = pygame.Rect(ancho // 2 - 150, alto - 66, 300, 42)

    secciones = [
        (
            pygame.Rect(38, 112, 600, 205),
            "OBJETIVO Y PREPARACION",
            [
                "Defiende el convoy y evita que sea destruido antes de llegar a la salida.",
                "Durante la planificacion revisa los grafos, las rutas y los puntos estrategicos.",
                "Al iniciar el combate podras reclutar tropas y desplegarlas por el mapa GE.",
                "Administra el presupuesto: comprar tropas y usar helicopteros tiene un costo.",
            ],
        ),
        (
            pygame.Rect(662, 112, 620, 205),
            "SELECCION Y DESPLIEGUE",
            [
                "1. Clic IZQUIERDO sobre el vertice de origen (donde estan tus tropas).",
                "2. Clic DERECHO sobre el vertice de destino (por ejemplo, una torre).",
                "3. Elige el transporte y la cantidad; pulsa D o el boton ENVIAR.",
                "Puedes enviar tropas desde la base o desde otra ubicacion con soldados.",
                "Cada torre admite como maximo 3 soldados.",
            ],
        ),
        (
            pygame.Rect(38, 337, 600, 250),
            "CONTROLES DE JUEGO",
            [
                "1 / 2 / 3   Comprar infanteria / francotirador / artillero.",
                "A / S / H   Transporte a pie / moto / helicoptero.",
                "D           Enviar las tropas seleccionadas.",
                "ESPACIO     Pausar o reanudar el combate.",
                "+ / -       Aumentar o disminuir la velocidad.",
                "T / V       Mostrar u ocultar MST / radios de alcance.",
                "G / L       Mostrar u ocultar pesos / leyenda.",
                "I           Volver a consultar estas instrucciones.",
            ],
        ),
        (
            pygame.Rect(662, 337, 620, 250),
            "RECOMENDACIONES",
            [
                "Comprueba el origen: solo puedes enviar soldados disponibles alli.",
                "Si una torre ya tiene 3 soldados, selecciona otra torre como destino.",
                "El transporte terrestre necesita una ruta habilitada en el grafo GE.",
                "El helicoptero requiere uno disponible en el origen y usos restantes.",
                "Observa los puentes: pueden colapsar y necesitar reconstruccion.",
                "ENTER completa la animacion de planificacion; ENTER otra vez inicia combate.",
                "R reinicia el escenario; M o ESC vuelve al selector; O carga otro JSON.",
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

        screen.fill((20, 25, 34))
        titulo = font_titulo.render("COMANDANTE P. TARDO - INSTRUCCIONES", True, (240, 244, 250))
        screen.blit(titulo, (38, 28))
        subtitulo = font_chica.render(
            "Lee esta guia antes de jugar. Puedes abrirla de nuevo pulsando [I] durante la partida.",
            True,
            (170, 185, 204),
        )
        screen.blit(subtitulo, (40, 72))

        for rect, encabezado, lineas in secciones:
            pygame.draw.rect(screen, (32, 40, 54), rect, border_radius=10)
            pygame.draw.rect(screen, (76, 104, 140), rect, 2, border_radius=10)
            screen.blit(font.render(encabezado, True, (130, 190, 245)), (rect.x + 18, rect.y + 14))
            y = rect.y + 48
            for linea in lineas:
                for fragmento in envolver_texto(linea, font_chica, rect.width - 36):
                    screen.blit(font_chica.render(fragmento, True, (225, 231, 240)), (rect.x + 18, y))
                    y += 21
                y += 3

        color = (42, 112, 83)
        pygame.draw.rect(screen, color, boton_continuar, border_radius=8)
        pygame.draw.rect(screen, (110, 205, 160), boton_continuar, 2, border_radius=8)
        texto = font.render("ENTENDIDO, COMENZAR", True, (250, 250, 250))
        screen.blit(texto, texto.get_rect(center=boton_continuar.center))
        pygame.display.flip()
        clock.tick(30)

def _max_por_modo(modo: str) -> int:
    if modo == "pie":
        return 1
    if modo == "moto":
        return 2
    return 4


def _previsualizar_ruta(sim, origen, destino, modo: str):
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
        mostrar_leyenda = True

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
            nonlocal alerta_texto, alerta_nivel, alerta_ttl
            alerta_texto = texto
            alerta_nivel = nivel
            alerta_ttl = duracion

        def iniciar_combate():
            nonlocal fase, mostrar_mst
            animador.completar()
            fase = "COMBATE"
            mostrar_mst = False
            lanzar_alerta(
                "Combate iniciado. Compra tropas [1/2/3] y envialas con [D] (clic izq origen, clic der destino).",
                "ok",
                5.0,
            )

        def ejecutar_compra(tipo: str):
            if sim.estado != "en_curso":
                return
            soldado = sim.comprar_soldado(tipo)
            if soldado is not None:
                lanzar_alerta(f"Reclutado {soldado.unidad} en {sim.grafo_ge.base.id}.", "ok", 3.0)
            else:
                lanzar_alerta(f"Presupuesto insuficiente para reclutar {tipo}.", "error", 3.5)

        def ejecutar_despacho():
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