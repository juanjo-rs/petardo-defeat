import math


class Convoy:
    """Enemy convoy navigating GrafoGM with dynamic risk-aware Dijkstra routing."""

    def __init__(self, grafo_inferior, unidades_iniciales: list):
        """Place the convoy at the maze entry with its initial units."""
        self.grafo = grafo_inferior
        self.unidades = unidades_iniciales
        self.vertice_actual = self.grafo.vertice_entrada
        self.vertice_anterior = None
        self.ruta_actual = []
        self.arista_actual = None
        self.tiempo_restante_arista = 0.0
        self.tiempo_transcurrido = 0.0

    def unidades_vivas(self) -> list:
        """Return all enemy units that are still alive."""
        return [u for u in self.unidades if u.viva]

    def llego_a_salida(self) -> bool:
        """Return True if the convoy has reached the exit vertex."""
        return self.vertice_actual == self.grafo.vertice_salida

    def recalcular_pesos(self, torres_activas: list, alpha: float):
        """Update dynamic edge weights w(e) = t(e) + alpha * P(e) for all corridors."""
        for arista in self.grafo.obtener_aristas():
            tiempo_e = arista.tiempo_recorrido
            peligro_promedio = self._calcular_peligro_corredor(arista, torres_activas)
            daño_potencial = peligro_promedio * tiempo_e
            arista.peso_dinamico = tiempo_e + (alpha * daño_potencial)

    def tomar_decision_interseccion(self, torres_activas: list = None, alpha: float = 0.0):
        """Choose the next corridor at the current vertex using Dijkstra."""
        if self.vertice_actual is None or self.vertice_actual == self.grafo.vertice_salida:
            return

        if torres_activas is not None:
            self.recalcular_pesos(torres_activas, alpha)

        rutas_posibles = self.grafo.dijkstra_rutas(
            self.vertice_actual, self.grafo.vertice_salida, evitar_vecino=self.vertice_anterior
        )
        if not rutas_posibles:
            rutas_posibles = self.grafo.dijkstra_rutas(self.vertice_actual, self.grafo.vertice_salida)
        if not rutas_posibles:
            return

        self.ruta_actual = rutas_posibles[0]
        self._avanzar_primer_corredor()

    def _avanzar_primer_corredor(self):
        """Commit movement onto the first edge of the chosen path."""
        if len(self.ruta_actual) > 1:
            siguiente_vertice = self.ruta_actual[1]
            self.arista_actual = self.grafo.obtener_arista(self.vertice_actual, siguiente_vertice)
            self.tiempo_restante_arista = self.arista_actual.tiempo_recorrido
            self.vertice_anterior = self.vertice_actual
            self.vertice_actual = None

    def completar_tramo(self):
        """Finish traversing the current edge and land on the destination vertex."""
        if self.arista_actual is None or len(self.ruta_actual) < 2:
            return
        llegada = self.ruta_actual[1]
        self.vertice_actual = llegada
        self.arista_actual = None
        self.tiempo_restante_arista = 0.0

    def posicion_actual(self):
        """Return the convoy's current (x, y) coordinates."""
        if self.vertice_actual is not None:
            return self.vertice_actual.coordenadas
        if self.arista_actual is not None and self.vertice_anterior is not None and len(self.ruta_actual) > 1:
            tiempo_total = self.arista_actual.tiempo_recorrido
            progreso = 1.0 if tiempo_total <= 0 else 1.0 - (self.tiempo_restante_arista / tiempo_total)
            progreso = max(0.0, min(1.0, progreso))
            x0, y0 = self.vertice_anterior.coordenadas
            x1, y1 = self.ruta_actual[1].coordenadas
            return (x0 + (x1 - x0) * progreso, y0 + (y1 - y0) * progreso)
        return None

    def avanzar_tiempo(self, dt: float, torres_activas: list = None, alpha: float = 0.0) -> bool:
        """Advances the convoy's logical clock by `dt` seconds. Returns True if it reached the exit."""
        if dt <= 0 or self.llego_a_salida() or not self.unidades_vivas():
            return self.llego_a_salida()

        self.tiempo_transcurrido += dt
        restante = dt

        while restante > 0 and not self.llego_a_salida() and self.unidades_vivas():
            if self.arista_actual is None:
                if self.vertice_actual is None:
                    break
                self.tomar_decision_interseccion(torres_activas, alpha)
                if self.arista_actual is None:
                    break

            if restante < self.tiempo_restante_arista:
                self.tiempo_restante_arista -= restante
                restante = 0.0
            else:
                restante -= self.tiempo_restante_arista
                self.completar_tramo()

        return self.llego_a_salida()

    def aplicar_ataques_torres(
        self,
        torres_activas: list,
        dt: float = 1.0,
        tiempo_actual: float = None,
        presupuesto=None,
        tiempo_inicio: float = None,
        posicion=None,
    ) -> dict:
        """Apply damage for an interval at a representative convoy position.

        `posicion` is supplied by Simulacion as the midpoint of a short logical interval.
        `tiempo_inicio` prevents a soldier who arrived during this interval from receiving
        damage retroactively; it may attack from the following combat update.
        Existing direct callers can omit both optional arguments.
        """
        resultado = {"dano_total": 0.0, "eliminadas": [], "recompensa_total": 0}
        if dt <= 0:
            return resultado
        if tiempo_actual is None:
            tiempo_actual = self.tiempo_transcurrido

        pos = posicion if posicion is not None else self.posicion_actual()
        if pos is None:
            return resultado

        for item in torres_activas:
            torre, coords = self._extraer_torre_y_coords(item)
            if torre is None or coords is None:
                continue
            dist = math.hypot(pos[0] - coords[0], pos[1] - coords[1])
            for soldado in torre.soldados:
                if not soldado.puede_atacar(tiempo_actual):
                    continue
                # Arrival during the current interval is not retroactively attack-capable.
                # Equality with tiempo_inicio is allowed: that soldier arrived at the
                # preceding update boundary and this is the next combat update.
                llegada = getattr(soldado, "tiempo_llegada", None)
                if (
                    tiempo_inicio is not None
                    and llegada is not None
                    and llegada > tiempo_inicio + 1e-10
                ):
                    continue
                vivas = self.unidades_vivas()
                if not vivas:
                    break
                en_alcance = dist <= torre.alcance_efectivo(soldado)
                disparos = self._resolver_disparos_discretos(soldado, dt, en_alcance)
                if disparos <= 0 or not en_alcance:
                    continue

                for _ in range(disparos):
                    vivas = self.unidades_vivas()
                    if not vivas:
                        break
                    if soldado.unidad == "artillero":
                        # Splash capped at 2 nearest (by remaining HP) so mass convoys
                        # are not wiped by a single artilleryman shot.
                        objetivos = sorted(
                            vivas, key=lambda u: (u.resistencia_actual, u.id)
                        )[:2]
                    else:
                        objetivos = [min(vivas, key=lambda u: (u.resistencia_actual, u.id))]

                    dano = soldado.daño
                    if dano <= 0:
                        continue
                    for objetivo in objetivos:
                        murio = objetivo.recibir_dano(dano)
                        resultado["dano_total"] += dano
                        if murio:
                            resultado["eliminadas"].append(objetivo)
                            resultado["recompensa_total"] += objetivo.recompensa

        if presupuesto is not None and resultado["recompensa_total"] > 0:
            presupuesto.ingresar(resultado["recompensa_total"])

        return resultado

    def _resolver_disparos_discretos(self, soldado, dt: float, en_alcance: bool) -> int:
        """Advance a soldier's reload clock and return how many shots fall in `dt`.

        Frequency means shots per second: each shot deals full `daño` once, not a
        continuous daño*frecuencia*dt smear. Cooldown still ticks out of range.
        """
        if dt <= 0:
            return 0
        frecuencia = getattr(soldado, "frecuencia", 0.0) or 0.0
        cooldown = float(getattr(soldado, "cooldown_restante", 0.0) or 0.0)
        if frecuencia <= 0:
            soldado.cooldown_restante = max(0.0, cooldown - dt)
            return 0

        periodo = 1.0 / frecuencia
        if not en_alcance:
            soldado.cooldown_restante = max(0.0, cooldown - dt)
            return 0

        t = 0.0
        disparos = 0
        while t < dt - 1e-12:
            if cooldown > 1e-12:
                espera = min(cooldown, dt - t)
                cooldown -= espera
                t += espera
                continue
            disparos += 1
            cooldown = periodo
            if periodo <= 1e-12:
                break
        soldado.cooldown_restante = cooldown
        return disparos

    def _extraer_torre_y_coords(self, item):
        """Extract tower object and coordinates from a tower vertex."""
        if isinstance(item, tuple) and len(item) == 2:
            primero, segundo = item
            if hasattr(segundo, "soldados") and hasattr(segundo, "alcance_efectivo"):
                coords = primero.coordenadas if hasattr(primero, "coordenadas") else primero
                return segundo, coords
            if hasattr(primero, "soldados") and hasattr(primero, "alcance_efectivo"):
                coords = segundo.coordenadas if hasattr(segundo, "coordenadas") else segundo
                return primero, coords
        if hasattr(item, "torre") and hasattr(item, "coordenadas"):
            return item.torre, item.coordenadas
        if hasattr(item, "soldados") and hasattr(item, "alcance_efectivo"):
            return item, getattr(item, "coordenadas", None)
        return None, None

    def _puntos_muestreo_arista(self, arista) -> list:
        """Sample points along an edge for danger/combat checks."""
        if hasattr(arista, "puntos_muestreo"):
            return list(arista.puntos_muestreo())
        inicio = arista.vertice_inicio.coordenadas
        fin = arista.vertice_fin.coordenadas
        if hasattr(arista, "_calcular_punto_medio"):
            medio = arista._calcular_punto_medio()
        else:
            medio = ((inicio[0] + fin[0]) / 2.0, (inicio[1] + fin[1]) / 2.0)
        return [inicio, medio, fin]

    def _calcular_peligro_corredor(self, arista, torres_activas: list) -> float:
        """Compute average tower DPS across sampled points along an edge."""
        if not torres_activas:
            return 0.0
        puntos = self._puntos_muestreo_arista(arista)
        if not puntos:
            return 0.0

        peligro_total = 0.0
        for px, py in puntos:
            peligro_punto = 0.0
            for item in torres_activas:
                torre, coords = self._extraer_torre_y_coords(item)
                if torre is None or coords is None:
                    continue
                dist = math.hypot(px - coords[0], py - coords[1])
                for soldado in torre.soldados:
                    if dist <= torre.alcance_efectivo(soldado):
                        peligro_punto += soldado.daño * soldado.frecuencia
            peligro_total += peligro_punto

        return peligro_total / len(puntos)
