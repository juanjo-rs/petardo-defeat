import json
import math
from validador_escenario import validar_escenario


class Simulacion:
    """Core simulation coordinator linking GE, GM, convoy, budget, and event history."""

    # Fixed logical quantum: external frame/update sizes cannot change simulation results.
    PASO_LOGICO_MAXIMO = 0.01
    EPSILON_TIEMPO = 1e-10

    def __init__(self, grafo_ge, grafo_gm, convoy, alpha=0.0, presupuesto=None):
        """Wire GE, GM, convoy, budget, and the event log."""
        self.tiempo = 0.0
        self.tiempo_max = 300.0
        self.estado = "en_curso"
        self.grafo_ge = grafo_ge
        self.grafo_gm = grafo_gm
        self.convoy = convoy
        self.alpha = alpha
        self.presupuesto = presupuesto
        # Unified chronological log of (logical_time, message) for UI explanation
        self.historial_eventos: list[tuple[float, str]] = []
        self._indice_eventos_ge = 0
        self._acumulador_dt = 0.0
        self._ultima_arista_convoy_registrada = None
        self._sincronizar_eventos_ge()

    def _agregar_log(self, mensaje: str, tiempo: float | None = None):
        """Append a timed message to the unified event history."""
        t = self.tiempo if tiempo is None else tiempo
        self.historial_eventos.append((t, str(mensaje)))

    def _sincronizar_eventos_ge(self):
        """Pulls any newly appended events from GrafoGE into the unified log."""
        registro = getattr(self.grafo_ge, "registro_eventos", None)
        if not registro:
            return
        while self._indice_eventos_ge < len(registro):
            item = registro[self._indice_eventos_ge]
            if isinstance(item, tuple) and len(item) == 2:
                self.historial_eventos.append((float(item[0]), str(item[1])))
            else:
                self.historial_eventos.append((self.tiempo, str(item)))
            self._indice_eventos_ge += 1

    def comprar_soldado(self, tipo_unidad: str):
        """Purchases a soldier, charges the budget as spent, and registers it in GrafoGE."""
        if self.presupuesto is None:
            return None
        soldado = self.presupuesto.comprar_soldado(tipo_unidad, grafo_ge=self.grafo_ge)
        if soldado is not None and hasattr(self.grafo_ge, "_registrar_evento"):
            self.grafo_ge._registrar_evento(
                f"Soldado {soldado.unidad} comprado por ${soldado.costo} en base {self.grafo_ge.base.id}",
                self.tiempo,
            )
            self._sincronizar_eventos_ge()
        return soldado

    def despachar_terrestre(self, origen, destino, soldados: list, medio: str):
        """Requests a ground movement (foot or moto) and records feedback in the log."""
        ok, ruta, tiempo_total = self.grafo_ge.solicitar_desplazamiento(
            origen, destino, soldados, medio
        )
        self._sincronizar_eventos_ge()
        if ok:
            return True, f"Enviados {len(soldados)} en {medio}: {origen.id} -> {destino.id} ({tiempo_total:.1f}s)"
        return False, f"No se pudo enviar en {medio} de {origen.id} a {destino.id} (ruta, cupo o tropas invalidas)"

    def despachar_helicoptero(self, helicoptero, origen, destino, soldados: list):
        """Requests a helicopter transport and records feedback in the log."""
        ok, duracion = self.grafo_ge.solicitar_vuelo(
            helicoptero, origen, destino, soldados, presupuesto=self.presupuesto
        )
        self._sincronizar_eventos_ge()
        if ok:
            return True, f"Helicoptero {helicoptero.id} hacia {destino.id} ({duracion:.1f}s)"
        return False, f"Vuelo rechazado para {helicoptero.id} (ubicacion, usos, presupuesto o tropas)"

    def avanzar(self, dt):
        """Advance the simulation using fixed logical steps and exact subsystem events.

        `dt` is accumulated, then consumed in steps no larger than PASO_LOGICO_MAXIMO.
        Steps are additionally split at convoy-edge, soldier-leg, flight, bridge-repair,
        and simulation-deadline events. This makes the result independent of the caller's
        frame/update frequency while preserving chronological event ordering.
        """
        if self.estado != "en_curso":
            return []
        if not isinstance(dt, (int, float)) or isinstance(dt, bool) or not math.isfinite(dt) or dt <= 0:
            return []

        epsilon = self.EPSILON_TIEMPO
        tiempo_pendiente_hasta_limite = max(
            0.0, self.tiempo_max - self.tiempo - self._acumulador_dt
        )
        self._acumulador_dt += min(float(dt), tiempo_pendiente_hasta_limite)

        eventos = []
        while self.estado == "en_curso":
            restante_limite = self.tiempo_max - self.tiempo
            if restante_limite <= epsilon:
                self.tiempo = self.tiempo_max
                self.estado = "victoria_resistencia"
                eventos.append("victoria por resistencia")
                self._agregar_log("VICTORIA: defensa exitosa hasta el limite de tiempo", self.tiempo)
                self._acumulador_dt = 0.0
                break

            # Decide the next convoy corridor at the current intersection, before choosing
            # the step size. It is a zero-time decision and is logged at the current time.
            self._preparar_decision_convoy()
            if self.convoy.llego_a_salida() and self.convoy.unidades_vivas():
                self.estado = "derrota"
                eventos.append("derrota: el convoy llego a la salida")
                self._agregar_log("DERROTA: el convoy alcanzo la salida del laberinto", self.tiempo)
                self._acumulador_dt = 0.0
                break
            paso_objetivo = self._calcular_paso_logico(restante_limite)
            if self._acumulador_dt + epsilon < paso_objetivo:
                break

            paso = min(paso_objetivo, self._acumulador_dt, restante_limite)
            if paso <= epsilon:
                break
            self._acumulador_dt = round(max(0.0, self._acumulador_dt - paso), 12)
            eventos.extend(self._avanzar_paso(paso))

            if self.estado != "en_curso":
                self._acumulador_dt = 0.0
                break

        return eventos

    def _preparar_decision_convoy(self):
        """Force a zero-time corridor decision at the current intersection."""
        convoy = self.convoy
        # Floating-point subtraction can leave a corridor with a residual such as
        # 2e-13 seconds. Complete that zero-time boundary instead of waiting for more dt.
        if (
            convoy.arista_actual is not None
            and convoy.tiempo_restante_arista <= self.EPSILON_TIEMPO
        ):
            convoy.tiempo_restante_arista = 0.0
            convoy.completar_tramo()
            self._ultima_arista_convoy_registrada = None

        if (
            convoy.arista_actual is None
            and convoy.vertice_actual is not None
            and convoy.vertice_actual != self.grafo_gm.vertice_salida
            and convoy.unidades_vivas()
        ):
            convoy.tomar_decision_interseccion(self.grafo_ge.torres, self.alpha)

    def _calcular_paso_logico(self, restante_limite: float) -> float:
        """Return the next fixed/event boundary, without advancing any clock."""
        epsilon = self.EPSILON_TIEMPO
        candidatos = [self.PASO_LOGICO_MAXIMO, restante_limite]

        # End an interval exactly when an active bridge repair completes.
        for puente in self.grafo_ge.puentes_en_reconstruccion:
            restante = getattr(puente, "tiempo_restante_reconstruccion", None)
            if isinstance(restante, (int, float)) and restante > epsilon:
                candidatos.append(restante)

        # End an interval at the next ground-movement leg boundary. This is particularly
        # important when a soldier arrives at a tower: it may attack only on a later update.
        restante_desplazamiento = self.grafo_ge.tiempo_hasta_siguiente_evento_desplazamiento()
        if restante_desplazamiento is not None and restante_desplazamiento > epsilon:
            candidatos.append(restante_desplazamiento)

        # Flight arrivals use the same logical timeline and are event boundaries too.
        for helicoptero in self.grafo_ge.helicopteros:
            if helicoptero.en_vuelo:
                restante = helicoptero.tiempo_restante_tramo
                if isinstance(restante, (int, float)) and restante > epsilon:
                    candidatos.append(restante)

        # A convoy is sampled at most once per short corridor segment. Splitting also at
        # corridor completion ensures the midpoint used for combat belongs to one edge.
        restante_convoy = getattr(self.convoy, "tiempo_restante_arista", 0.0)
        if getattr(self.convoy, "arista_actual", None) is not None and restante_convoy > epsilon:
            candidatos.append(restante_convoy)
            cambio_alcance = self._tiempo_hasta_cambio_alcance_convoy()
            if cambio_alcance is not None and cambio_alcance > epsilon:
                candidatos.append(cambio_alcance)

        return min(candidatos)

    def _tiempo_hasta_cambio_alcance_convoy(self):
        """Find the next exact crossing of a tower/soldier range boundary.

        The convoy moves linearly along one GM corridor. Intersections with each active
        soldier's circular effective range are solved as a quadratic, so combat intervals
        are split at entry/exit times instead of charging an entire long interval from its
        final position.
        """
        convoy = self.convoy
        arista = convoy.arista_actual
        if arista is None or len(getattr(convoy, "ruta_actual", [])) < 2:
            return None

        tiempo_total = arista.tiempo_recorrido
        if tiempo_total <= self.EPSILON_TIEMPO:
            return None
        progreso = 1.0 - (convoy.tiempo_restante_arista / tiempo_total)
        progreso = min(1.0, max(0.0, progreso))

        origen = convoy.vertice_anterior or arista.vertice_inicio
        destino = convoy.ruta_actual[1]
        x0, y0 = origen.coordenadas
        dx = destino.coordenadas[0] - x0
        dy = destino.coordenadas[1] - y0
        a = dx * dx + dy * dy
        if a <= self.EPSILON_TIEMPO:
            return None

        siguientes = []
        for vertice_torre in self.grafo_ge.torres:
            torre = getattr(vertice_torre, "torre", None)
            if torre is None:
                continue
            cx, cy = vertice_torre.coordenadas
            ax = x0 - cx
            ay = y0 - cy
            b = 2.0 * (ax * dx + ay * dy)
            for soldado in torre.soldados:
                radio = torre.alcance_efectivo(soldado)
                c = ax * ax + ay * ay - radio * radio
                discriminante = b * b - 4.0 * a * c
                if discriminante < -1e-10:
                    continue
                raiz = math.sqrt(max(0.0, discriminante))
                for fraccion in ((-b - raiz) / (2.0 * a), (-b + raiz) / (2.0 * a)):
                    if progreso + 1e-9 < fraccion <= 1.0 + 1e-9:
                        delta = (fraccion - progreso) * tiempo_total
                        if delta > self.EPSILON_TIEMPO:
                            siguientes.append(delta)
        return min(siguientes) if siguientes else None

    def _avanzar_paso(self, dt: float) -> list:
        """Advance every subsystem over one chronological interval."""
        eventos = []
        tiempo_inicio = self.tiempo
        tiempo_fin = round(min(self.tiempo_max, tiempo_inicio + dt), 12)
        dt_real = round(tiempo_fin - tiempo_inicio, 12)
        if dt_real <= self.EPSILON_TIEMPO:
            return eventos

        arista_convoy = getattr(self.convoy, "arista_actual", None)
        if arista_convoy is not None and arista_convoy is not self._ultima_arista_convoy_registrada:
            peligro = getattr(arista_convoy, "peligro", 0.0)
            tiempo_base = getattr(arista_convoy, "tiempo_base", arista_convoy.tiempo_recorrido)
            peso = getattr(arista_convoy, "peso_dinamico", tiempo_base + self.alpha * peligro)
            mensaje = (
                f"Convoy entro a {arista_convoy.id} "
                f"({arista_convoy.vertice_inicio.id}-{arista_convoy.vertice_fin.id}) "
                f"[W={peso:.1f}, P={peligro:.1f}]"
            )
            self._agregar_log(mensaje, tiempo_inicio)
            eventos.append(mensaje)
            self._ultima_arista_convoy_registrada = arista_convoy
        elif arista_convoy is None:
            self._ultima_arista_convoy_registrada = None

        vivas_antes = len(self.convoy.unidades_vivas())

        # Only bridges already under reconstruction at the beginning of this interval
        # consume reconstruction time. A bridge that collapses during this interval starts
        # its timer at the end of its crossing, not retroactively at the interval's start.
        puentes_reparandose_al_inicio = tuple(self.grafo_ge.puentes_en_reconstruccion)

        # Soldiers move first. The GE clock reaches tiempo_fin before completed repairs are
        # logged/retried, so reconstruction events receive their actual logical timestamp.
        eventos_desp = self.grafo_ge.avanzar_desplazamientos(dt_real)
        eventos.extend(str(e) for e in eventos_desp)

        eventos_puentes = self.grafo_ge.actualizar_puentes(
            dt_real, puentes_a_actualizar=puentes_reparandose_al_inicio
        )
        for arista in eventos_puentes:
            eventos.append("puente reconstruido: " + str(arista.id))
            self._agregar_log(f"Puente {arista.id} reconstruido y habilitado", tiempo_fin)

        eventos_vuelos = self.grafo_ge.avanzar_vuelos(dt_real)
        eventos.extend(str(e) for e in eventos_vuelos)
        self._sincronizar_eventos_ge()

        # Estimate exposure at the midpoint of this short, single-corridor interval. Since
        # the logical step is capped and split at corridor boundaries, the sampling error is
        # bounded by half a logical step and cannot depend on the caller's `dt`.
        posicion_inicio = self.convoy.posicion_actual()
        torres = self.grafo_ge.torres
        self.convoy.avanzar_tiempo(dt_real, torres, self.alpha)
        posicion_fin = self.convoy.posicion_actual()
        posicion_muestreo = self._punto_medio(posicion_inicio, posicion_fin)

        resultado_ataques = self.convoy.aplicar_ataques_torres(
            torres,
            dt_real,
            tiempo_actual=tiempo_fin,
            tiempo_inicio=tiempo_inicio,
            posicion=posicion_muestreo,
        )
        vivas_despues = len(self.convoy.unidades_vivas())
        if vivas_despues < vivas_antes:
            bajas = vivas_antes - vivas_despues
            self._agregar_log(f"Torres destruyeron {bajas} unidad(es) enemiga(s)", tiempo_fin)

        recompensa = resultado_ataques.get("recompensa_total", 0)
        if recompensa > 0 and self.presupuesto is not None:
            self.presupuesto.ingresar(recompensa)
            eventos.append(f"recompensa acreditada: +{recompensa}")
            self._agregar_log(f"Recompensa acreditada: +${recompensa}", tiempo_fin)

        self.tiempo = tiempo_fin

        # Required temporal tie order: attacks/elimination, then live convoy at exit,
        # and only then the resistance deadline.
        if len(self.convoy.unidades_vivas()) == 0:
            self.estado = "victoria_eliminacion"
            eventos.append("victoria por eliminacion")
            self._agregar_log("VICTORIA: todas las maquinas enemigas fueron eliminadas", tiempo_fin)
            return eventos

        if self.convoy.llego_a_salida() and self.convoy.unidades_vivas():
            self.estado = "derrota"
            eventos.append("derrota: el convoy llego a la salida")
            self._agregar_log("DERROTA: el convoy alcanzo la salida del laberinto", tiempo_fin)
            return eventos

        if self.tiempo >= self.tiempo_max - self.EPSILON_TIEMPO:
            self.tiempo = self.tiempo_max
            self.estado = "victoria_resistencia"
            eventos.append("victoria por resistencia")
            self._agregar_log("VICTORIA: defensa exitosa hasta el limite de tiempo", self.tiempo)

        return eventos

    @staticmethod
    def _punto_medio(inicio, fin):
        """Return the midpoint between two coordinate pairs."""
        if inicio is None:
            return fin
        if fin is None:
            return inicio
        return ((inicio[0] + fin[0]) / 2.0, (inicio[1] + fin[1]) / 2.0)

    @staticmethod
    def cargar_json(ruta):
        """Load and parse a scenario JSON file."""
        with open(ruta, "r", encoding="utf-8") as archivo:
            datos = json.load(archivo)
        return datos

    @staticmethod
    def construir_gm(datos_gm):
        """Build GrafoGM from the gm section of the scenario dict."""
        from modelos.gm.verticeGM import VerticeGM
        from modelos.gm.aristaGM import AristaGM
        from modelos.gm.grafoGM import GrafoGM

        gm = GrafoGM(dirigido=False)
        vertices = {}

        for v in datos_gm["vertices"]:
            vertice = VerticeGM(
                v["id"],
                (v["x"], v["y"]),
                v["es_entrada"],
                v["es_salida"],
            )
            vertices[v["id"]] = vertice
            gm.agregarVertice(vertice)

        for a in datos_gm["aristas"]:
            arista = AristaGM(
                a["id"],
                vertices[a["inicio"]],
                vertices[a["fin"]],
                True,
                a["longitud"],
                a["velocidad"],
            )
            gm.agregarArista(arista)

        entrada = vertices[datos_gm["entrada"]]
        salida = vertices[datos_gm["salida"]]
        if not gm.validar_entrada_salida(entrada, salida):
            raise ValueError("No existe camino habilitado entre entrada y salida en GM")
        return gm

    @staticmethod
    def construir_convoy(grafo_gm, datos_convoy):
        """Instantiate the convoy from unit counts in JSON."""
        from modelos.gm.unidadGM import UnidadEnemiga
        from modelos.gm.convoyGM import Convoy

        unidades = []
        contador = 1

        for _ in range(datos_convoy.get("tanque", 0)):
            unidades.append(UnidadEnemiga("t" + str(contador), "tanque"))
            contador += 1

        for _ in range(datos_convoy.get("camion", 0)):
            unidades.append(UnidadEnemiga("c" + str(contador), "camion"))
            contador += 1

        for _ in range(datos_convoy.get("soldado_robot", 0)):
            unidades.append(UnidadEnemiga("r" + str(contador), "soldado_robot"))
            contador += 1

        return Convoy(grafo_gm, unidades)

    @staticmethod
    def construir_ge(datos_ge, k_torres, d0, beta):
        """Build GrafoGE from the ge section of the scenario dict."""
        from modelos.ge.verticeGE import VerticeGE
        from modelos.ge.grafoGE import GrafoGE
        from modelos.ge.aristaGE import AristaGE

        vertices = {}
        for v in datos_ge["vertices"]:
            vertice = VerticeGE(
                v["id"],
                (v["x"], v["y"]),
                v["tipo"],
                v.get("radio_vigilancia", 0.0),
                v.get("altura", 0.0),
            )
            vertices[v["id"]] = vertice

        base = vertices[datos_ge["base"]]
        ge = GrafoGE(
            base,
            cantidad_k=k_torres,
            personal_disponible=datos_ge["personal_disponible"],
            d0=d0,
            beta=beta,
        )

        for v in vertices.values():
            ge.agregarVertice(v)

        for a in datos_ge["aristas"]:
            arista = AristaGE(
                vertices[a["inicio"]],
                vertices[a["fin"]],
                a.get("habilitado", True),
                a["id"],
                a.get("tiempo_pie"),
                a.get("tiempo_moto"),
                a.get("tiempo_reconstruccion", 0),
                a.get("resistencia_max", 1),
                a.get("resistencia_actual", 1),
                a.get("personas_reconstruccion", 1),
                a.get("es_puente", False),
            )
            ge.agregarArista(arista)

        return ge

    @staticmethod
    def _registrar_helicopteros(ge, datos):
        """Registers optional helicopters defined at top-level or inside datos['ge']."""
        lista_helis = datos.get("helicopteros")
        if lista_helis is None:
            lista_helis = datos.get("ge", {}).get("helicopteros", [])
        if not lista_helis:
            return

        from modelos.ge.helicoptero import Helicoptero

        por_id = {v.id: v for v in ge.vertices}
        for h in lista_helis:
            vertice_inicial = por_id.get(h.get("vertice_inicial")) if h.get("vertice_inicial") else None
            heli = Helicoptero(
                h["id"],
                float(h["velocidad"]),
                float(h.get("costo", 0.0)),
                int(h.get("usos_maximos", 1)),
                vertice_actual=vertice_inicial,
            )
            ge.registrar_helicoptero(heli)

    @staticmethod
    def desde_json(ruta):
        """Validate JSON, build graphs/convoy/budget, run planning, return Simulacion."""
        datos = Simulacion.cargar_json(ruta)
        errores = validar_escenario(datos)
        if errores:
            raise ValueError("Escenario invalido: " + "; ".join(errores))

        gm = Simulacion.construir_gm(datos["gm"])
        ge = Simulacion.construir_ge(
            datos["ge"],
            datos["k_torres"],
            datos["d0"],
            datos["beta"],
        )

        # Build MST from base, compute tree travel times, and select defensive towers up to K
        ge.prim(ge.base)
        ge._calcular_tiempos()
        ge._determinar_torres(list(gm.obtener_aristas()))
        Simulacion._registrar_helicopteros(ge, datos)

        convoy = Simulacion.construir_convoy(gm, datos["convoy"])
        from modelos.presupuesto import Presupuesto

        presupuesto = Presupuesto(datos.get("presupuesto_inicial", 0))
        sim = Simulacion(
            ge,
            gm,
            convoy,
            alpha=datos.get("alpha", 0.0),
            presupuesto=presupuesto,
        )
        sim.tiempo_max = datos.get("tiempo_max", 300.0)

        cob = ge.cobertura_total(list(gm.obtener_aristas()))
        torres_ids = ", ".join(str(t.id) for t in ge.torres) or "ninguna"
        sim._agregar_log(
            f"Planificacion lista: torres=[{torres_ids}], cobertura={cob['porcentaje']:.1f}%",
            0.0,
        )
        return sim