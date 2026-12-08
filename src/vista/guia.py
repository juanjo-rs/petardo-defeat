"""Plain-language coach messages so the player always knows the next action."""

from __future__ import annotations

from vista.panel import soldados_disponibles_en


def soldados_en_torres(sim) -> int:
    """Count soldiers currently garrisoned in selected towers."""
    total = 0
    for v in getattr(sim.grafo_ge, "torres", []):
        torre = getattr(v, "torre", None)
        if torre is not None:
            total += len(getattr(torre, "soldados", []))
    return total


def texto_guia(sim, fase: str, pausado: bool, origen_sel, destino_sel) -> str:
    """One short line that tells the player what to do right now."""
    if fase == "PLANIFICACION":
        return (
            "PLAN: circulos azules/rojos = laberinto del enemigo; "
            "cuadrados = tu red. Pulsa ENTER para empezar el combate."
        )

    if sim.estado != "en_curso":
        nombres = {
            "victoria_eliminacion": "GANASTE: destruiste todo el convoy.",
            "victoria_resistencia": "GANASTE: aguantaste el tiempo.",
            "derrota": "PERDISTE: el convoy llego a la SALIDA.",
        }
        return nombres.get(sim.estado, sim.estado) + "  Pulsa R para reiniciar."

    en_base = len(soldados_disponibles_en(sim.grafo_ge.base))
    en_torres = soldados_en_torres(sim)

    if en_torres == 0 and en_base == 0:
        return "PASO 1/3  Compra tropas: tecla 1 (barato), 2 o 3. Aparecen en la BASE amarilla."

    if en_torres == 0:
        if origen_sel is None or destino_sel is None or origen_sel is destino_sel:
            return (
                "PASO 2/3  Clic IZQUIERDO en la BASE, clic DERECHO en una TORRE morada, "
                "luego pulsa D (o ENVIAR)."
            )
        return "PASO 2/3  Origen y destino listos. Pulsa D para mandar soldados a la torre."

    if pausado:
        return (
            "PASO 3/3  Ya hay tropas en torre. Pulsa ESPACIO para reanudar: "
            "el convoy se mueve y tus torres disparan."
        )

    return (
        "EN COMBATE  El punto rojo es el convoy. Manten tropas en torres. "
        "Si llega a SALIDA pierdes. [ESPACIO]=pausa  [I]=ayuda"
    )


def dibujar_caja_guia(surface, area_mapa, font, font_chica, texto: str):
    """Draws a large coach banner under the layer chips."""
    import pygame

    from vista.tema import envolver_texto

    x = area_mapa[0] + 12
    y = area_mapa[1] + 62
    max_w = max(280, area_mapa[2] - 24)
    lineas = envolver_texto(texto, font_chica, max_w - 24)
    alto = 28 + 16 * len(lineas)
    caja = pygame.Rect(x, y, max_w, alto)
    fondo = pygame.Surface((caja.w, caja.h), pygame.SRCALPHA)
    fondo.fill((255, 220, 80, 230))
    surface.blit(fondo, caja.topleft)
    pygame.draw.rect(surface, (40, 30, 0), caja, 2, border_radius=6)
    surface.blit(font.render("QUE HACER AHORA", True, (30, 24, 0)), (x + 12, y + 4))
    yy = y + 24
    for linea in lineas:
        surface.blit(font_chica.render(linea, True, (20, 16, 0)), (x + 12, yy))
        yy += 16
